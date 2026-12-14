"""Review a Python source change and propose an explicit test shortlist without execution."""
import argparse
from collections import deque,defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
from importlayers import report, unique, MODULE

T=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}")

def shape(x,k):
    if type(x) is not dict or set(x)!=set(k.split()):raise ValueError("expected keys: "+k)
def load(raw):return json.loads(raw,object_pairs_hook=unique)
def plan(spec,old_root,new_root):
    p=load(spec);shape(p,"before after review_tests")
    if old_root.is_symlink() or new_root.is_symlink():raise ValueError("use trusted non-symlink roots")
    a=report(p["before"],old_root);b=report(p["after"],new_root)
    left,right=a["sources"],b["sources"]
    names=set(left)|set(right)
    mapped=p["review_tests"]
    if type(mapped) is not dict or set(mapped)-names:raise ValueError("test owners must refer to declared modules")
    for x in mapped.values():
        if (type(x) is not list or not 1<=len(x)<=50 or
            any(type(t) is not str or not T.fullmatch(t) for t in x) or len(set(x))!=len(x)):
            raise ValueError("test IDs must be unique simple labels")
    reverse=defaultdict(set)
    for src in (left,right):
        for n,v in src.items():
            for child in v["depends_on"]:reverse[child].add(n)
    changes={}
    for n in names:
        if n not in left:changes[n]=["added"]
        elif n not in right:changes[n]=["removed"]
        else:
            flags=[]
            if left[n]["path"]!=right[n]["path"]:flags.append("module_path")
            if left[n]["sha256"]!=right[n]["sha256"]:flags.append("file_bytes")
            if left[n]["depends_on"]!=right[n]["depends_on"]:flags.append("certain_imports")
            if flags:changes[n]=flags
    by_change=defaultdict(list)
    for n in sorted(changes):
        q=deque([n]);visited={n}
        while q:
            cur=q.popleft()
            for parent in sorted(reverse[cur]-visited):
                visited.add(parent);q.append(parent)
        for m in visited:by_change[m].append(n)
    tests=defaultdict(list);unmapped=[]; impact=[]
    for marked,drivers in sorted(by_change.items()):
        expected=mapped.get(marked,[])
        if marked in right and not expected:unmapped.append(marked)
        for t in expected:tests[t].append(marked)
        impact.append(dict(module=marked,drivers=drivers,present_after=marked in right,
                           direct_change=changes.get(marked,[]),tests=sorted(expected)))
    before_cycles={tuple(c) for c in a["cyclic_components"]}
    after_cycles={tuple(c) for c in b["cyclic_components"]}
    regressions=sorted(after_cycles-before_cycles)
    return dict(schema="deepthan0ssnap.change-scope.v1",review_ready=not regressions and not unmapped,
      plan_sha256=sha256(spec).hexdigest(),changed_modules=sorted(changes),impact=impact,
      new_static_cycles=regressions,existing_static_cycles=sorted(after_cycles&before_cycles),
      unmapped_present_modules=unmapped,tests=dict(sorted(tests.items())),
      before_source_sha256={k:v["sha256"] for k,v in sorted(left.items())},
      after_source_sha256={k:v["sha256"] for k,v in sorted(right.items())})

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("before",type=Path);p.add_argument("after",type=Path)
    args=p.parse_args()
    try:
        with args.plan.open("rb") as f: data=f.read(262145)
        if len(data)>262144:raise ValueError("plan exceeds 256 KiB")
        r=plan(data,args.before,args.after)
    except (OSError,ValueError,TypeError,RecursionError) as e:p.exit(2,"ChangeScope: "+str(e)+"\n")
    print(json.dumps(r,indent=2,sort_keys=True));return int(not r["review_ready"])
if __name__=="__main__":raise SystemExit(main())
