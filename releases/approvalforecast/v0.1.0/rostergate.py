"""RosterGate: local data-only team schedule and approval queue."""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re

IDENT = re.compile(r'[a-z][a-z0-9_-]{0,39}')
TSTAMP = re.compile(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ')
CAP = 1_048_576


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def fields(d,n):
    require(isinstance(d,dict) and set(d)==set(n.split()),'Expected fields: '+n)
    return d


def ident(s):
    require(isinstance(s,str) and IDENT.fullmatch(s),'Invalid identifier')
    return s


def seq(x,cap):
    require(isinstance(x,list) and len(x)<=cap,'Unexpected array length')
    return x


def number(n,lo,hi):
    require(type(n) is int and lo<=n<=hi,'Integer out of range')
    return n


def timestamp(s):
    require(isinstance(s,str) and TSTAMP.fullmatch(s),'Use UTC timestamp with seconds and Z')
    return datetime.fromisoformat(s[:-1]+'+00:00')


def format_time(t):
    return t.isoformat(timespec='seconds').replace('+00:00','Z')


def ids(x, cap):
    a=[ident(s) for s in seq(x,cap)]
    require(len(set(a))==len(a),'Repeated identifier')
    return a


def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()


def teams_and_tasks(plan):
    fields(plan,'teams tasks')
    teams={}
    for t in seq(plan['teams'],100):
        fields(t,'id operators reviewers')
        i=ident(t['id'])
        ops,review=ids(t['operators'],100),ids(t['reviewers'],100)
        require(i not in teams and ops and review and not set(ops)&set(review),'Duplicate team or non-independent reviewer roster')
        teams[i]=(ops,review)
    tasks={}
    for task in seq(plan['tasks'],100):
        fields(task,'id team operator label start every_minutes count dependencies')
        i,t,o=(ident(task[k]) for k in ('id','team','operator'))
        require(i not in tasks and t in teams and o in teams[t][0],'Invalid or repeated task/assignment')
        label=task['label']
        require(isinstance(label,str) and 1<=len(label)<=120 and all(c.isprintable() for c in label),'Invalid display label')
        a=timestamp(task['start'])
        each=number(task['every_minutes'],1,525600)
        count=number(task['count'],1,100)
        deps=ids(task['dependencies'],20)
        safe_hash=digest({'task':task,'reviewers':sorted(teams[t][1])})
        tasks[i]=(task,a,each,count,deps,safe_hash)
    require(sum(t[3] for t in tasks.values())<=5000,'Too many occurrences')
    for i,(_,a,each,count,deps,_) in tasks.items():
        for dep in deps:
            require(dep in tasks and dep!=i,'Unknown or self dependency')
            _,p,period,n,*_=tasks[dep]
            require(n>=count and all(p+timedelta(minutes=period*j)<=a+timedelta(minutes=each*j) for j in (0,count-1)), 'Prerequisite occurrence must be scheduled no later than dependent')
    done=set()
    def visit(i,chain):
        if i in done:return
        require(i not in chain,'Dependency cycle')
        for p in tasks[i][4]:visit(p,chain|{i})
        done.add(i)
    for i in tasks:visit(i,set())
    return teams,tasks


def ledger(plan, state, instant):
    teams,tasks=teams_and_tasks(plan)
    fields(state,'approvals completions')
    approvals={}
    for r in seq(state['approvals'],5000):
        fields(r,'task occurrence reviewer granted expires fingerprint')
        key=(ident(r['task']),number(r['occurrence'],1,100)); i,j=key
        require(i in tasks and j<=tasks[i][3] and key not in approvals,'Unknown or duplicate approval occurrence')
        task,a,period,_,_,fp=tasks[i]
        reviewer=ident(r['reviewer'])
        require(reviewer in teams[task['team']][1] and reviewer!=task['operator'],'Unauthorized reviewer')
        grant,expires=timestamp(r['granted']),timestamp(r['expires'])
        require(grant<expires,'Approval expiry must follow grant')
        fingerprint=r['fingerprint']
        require(isinstance(fingerprint,str) and re.fullmatch(r'[0-9a-f]{64}',fingerprint),'Invalid fingerprint')
        approvals[key]=(grant,expires,reviewer,fingerprint)
    completed={}
    for r in seq(state['completions'],5000):
        fields(r,'task occurrence operator completed_at fingerprint')
        key=(ident(r['task']),number(r['occurrence'],1,100));i,j=key
        require(i in tasks and j<=tasks[i][3] and key not in completed,'Unknown or duplicate completion occurrence')
        task,a,period,_,_,fp=tasks[i]
        t=timestamp(r['completed_at'])
        auth=approvals.get(key)
        require(r['operator']==task['operator'] and r['fingerprint']==fp and auth and auth[3]==fp and auth[0]<=t<auth[1]
                and a+timedelta(minutes=(j-1)*period)<=t<=instant,'Completion lacks valid scoped approval or timing')
        completed[key]=t
    for (i,j),t in completed.items():
        require(all((d,j) in completed and completed[d,j]<=t for d in tasks[i][4]),'Completion precedes prerequisite completion')
    rows=[]
    for i,(task,a,period,count,deps,fp) in sorted(tasks.items()):
        for j in range(1,count+1):
            key=(i,j); due=a+timedelta(minutes=(j-1)*period)
            missing=[f'{d}/{j}' for d in deps if (d,j) not in completed]
            auth=approvals.get(key)
            if key in completed:status='completed'
            elif due>instant:status='scheduled'
            elif not auth:status='needs_approval'
            elif auth[3]!=fp:status='stale_approval'
            elif not auth[0]<=instant<auth[1]:status='inactive_approval'
            elif missing:status='awaiting_dependencies'
            else:status='ready'
            rows.append(dict(task=i, occurrence=j, label=task['label'],team=task['team'],operator=task['operator'],
                             due=format_time(due),fingerprint=fp,missing_dependencies=missing,status=status))
    return dict(as_of=format_time(instant), plan_sha256=digest(plan), entries=sorted(rows,key=lambda x:(x['due'],x['task'],x['occurrence'])))


def load(path):
    with path.open('rb') as f: data=f.read(CAP+1)
    require(len(data)<=CAP,'Input exceeds 1 MiB')
    def unique(x):
        d={}
        for k,v in x:
            require(k not in d,'Duplicate JSON key')
            d[k]=v
        return d
    return json.loads(data,object_pairs_hook=unique)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('plan',type=Path);p.add_argument('state',type=Path);p.add_argument('--as-of',required=True)
    args=p.parse_args()
    try: print(json.dumps(ledger(load(args.plan),load(args.state),timestamp(args.as_of)),allow_nan=False,indent=2))
    except (OSError,ValueError,TypeError,OverflowError,RecursionError) as e: p.exit(2,'RosterGate: '+str(e)+'\n')


if __name__=='__main__':
    main()
