# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json
import sys


def solve(data):
    if type(data)!=dict or 'charge_rates' not in data:
        return previous_tradeoff(data)
    if len(data)!=1:
        raise ValueError()
    doc=data['charge_rates']
    if type(doc)!=dict or set(doc)!=set('options bounds mandatory cap drops groups fees limit target costs failures domains extra required units demand ceilings allowance rates budget'.split()):
        raise ValueError()
    doc=dict(doc)
    for k in ['bounds','fees','groups','costs','domains','extra','required','units','demand','ceilings','rates']:
        if type(doc[k])!=dict or any(str(int(i))!=i for i in doc[k]):
            raise ValueError()
        doc[k]={int(i):v for i,v in doc[k].items()}
    opts=doc['options']
    if (type(opts)!=list or not 1<=len(opts)<=64 or type(doc['mandatory'])!=list
        or len(doc['bounds'])>64 or len(doc['fees'])>10):
        raise ValueError()
    for o in opts:
        if (type(o)!=dict or set(o)!=set('peak routes dropped covered'.split())
            or type(o['peak'])!=int or o['peak']<0 or type(o['routes'])!=list
            or len(o['routes'])!=len(opts[0]['routes']) or type(o['dropped'])!=list
            or type(o['covered'])!=list or any(type(i)!=int for i in o['covered'])
            or o['covered']!=[i for i,v in enumerate(o['routes']) if v is not None]):
            raise ValueError()
    return expansion_rates(**doc)

def expansion_rates(options,bounds,mandatory,cap,drops,groups,fees,limit,target,costs,failures,domains,extra,required,units,demand,ceilings,allowance,rates,budget):
    """Exact planning under joint live count and capacity requirements."""
    from itertools import combinations
    if type(allowance)!=int or allowance<0:
        raise ValueError()
    if type(budget)!=int or budget<0 or type(rates)!=dict or type(ceilings)!=dict or rates.keys()!=ceilings.keys():
        raise ValueError()
    for d,r in rates.items():
        if (type(d)!=int or type(r)!=list or len(r)!=2 or
            any(type(v)!=int or v<0 for v in r)):
            raise ValueError()
    result=throughput(options,bounds,mandatory,cap,drops,groups,fees,limit,target,costs,failures,domains,extra,required,units,demand)
    supply={g:dict(zip([domains[g],*extra[g]],units[g])) for g in units}
    services={g:{domains[g],*extra[g]} for g in extra}
    deps=set().union(*services.values())
    if (type(ceilings)!=dict or set(ceilings)!=deps or
        any(type(d)!=int or type(c)!=int or c<0 for d,c in ceilings.items())):
        raise ValueError()
    keys=sorted(g for g in costs if costs[g] is not None)
    bits={g:1<<j for j,g in enumerate(keys)}
    size=1<<len(keys)
    witness=[None]*size
    for outage in combinations(sorted(deps),min(failures,len(deps))):
        lost=0
        for g in keys:
            live=services[g].difference(outage)
            if len(live)<required[g] or sum(supply[g][d] for d in live)<demand[g]:
                lost |= bits[g]
        subset=lost
        while True:
            witness[subset]=list(outage)
            if not subset:
                break
            subset=(subset-1)&lost
    choices=[]
    for mask in range(size):
        chosen=[g for g in keys if bits[g]&mask]
        additions={d:sum(supply[g].get(d,0) for g in chosen)-ceilings[d] for d in sorted(deps)}
        needed=[[d,v] for d,v in additions.items() if v>0]
        choices.append((sum(v for d,v in needed),sum(costs[g] for g in chosen),chosen,mask,needed))
    charges=sorted((sum(rates[d][0]+v*rates[d][1] for d,v in needed),price,chosen,mask,needed)
                   for _,price,chosen,mask,needed in choices)
    choices.sort()
    for p in result['plans']:
        breaches=[sum(bits.get(g,0) for g in s) for s in p['minimal_breaches']]
        def scan(rows,metric):
            frontier=[]
            for amount,price,chosen,mask,needed in rows:
                if frontier and (price>frontier[-1]['effort'] or
                    (price==frontier[-1]['effort'] and amount>frontier[-1][metric])):
                    continue
                if all(witness[m&mask] is None for m in breaches):
                    if not frontier or price<frontier[-1]['effort']:
                        frontier.append({metric:amount,"effort":price,"solutions":[]})
                    frontier[-1]['solutions'].append(dict(actions=chosen,additions=needed))
            return frontier
        offers=scan(charges,'charge')
        p['offers']=offers
        p['funded_index']=next((i for i in reversed(range(len(offers)))
                                if offers[i]['charge']<=budget),None)
        frontier=scan(choices,'additional_units')
        p['headroom']=frontier[0] if frontier else None
        p['tradeoffs']=frontier
        p['affordable_index']=next((i for i in reversed(range(len(frontier)))
                                    if frontier[i]['additional_units']<=allowance),None)
    return result

def previous_tradeoff(data):
    if type(data)!=dict or 'charge_tradeoff' not in data:
        return previous_headroom(data)
    if len(data)!=1:
        raise ValueError()
    doc=data['charge_tradeoff']
    if type(doc)!=dict or set(doc)!=set('options bounds mandatory cap drops groups fees limit target costs failures domains extra required units demand ceilings allowance'.split()):
        raise ValueError()
    doc=dict(doc)
    for k in ['bounds','fees','groups','costs','domains','extra','required','units','demand','ceilings']:
        if type(doc[k])!=dict or any(str(int(i))!=i for i in doc[k]):
            raise ValueError()
        doc[k]={int(i):v for i,v in doc[k].items()}
    opts=doc['options']
    if (type(opts)!=list or not 1<=len(opts)<=64 or type(doc['mandatory'])!=list
        or len(doc['bounds'])>64 or len(doc['fees'])>10):
        raise ValueError()
    for o in opts:
        if (type(o)!=dict or set(o)!=set('peak routes dropped covered'.split())
            or type(o['peak'])!=int or o['peak']<0 or type(o['routes'])!=list
            or len(o['routes'])!=len(opts[0]['routes']) or type(o['dropped'])!=list
            or type(o['covered'])!=list or any(type(i)!=int for i in o['covered'])
            or o['covered']!=[i for i,v in enumerate(o['routes']) if v is not None]):
            raise ValueError()
    return tradeoff(**doc)

def tradeoff(options,bounds,mandatory,cap,drops,groups,fees,limit,target,costs,failures,domains,extra,required,units,demand,ceilings,allowance):
    """Exact planning under joint live count and capacity requirements."""
    from itertools import combinations
    if type(allowance)!=int or allowance<0:
        raise ValueError()
    result=throughput(options,bounds,mandatory,cap,drops,groups,fees,limit,target,costs,failures,domains,extra,required,units,demand)
    supply={g:dict(zip([domains[g],*extra[g]],units[g])) for g in units}
    services={g:{domains[g],*extra[g]} for g in extra}
    deps=set().union(*services.values())
    if (type(ceilings)!=dict or set(ceilings)!=deps or
        any(type(d)!=int or type(c)!=int or c<0 for d,c in ceilings.items())):
        raise ValueError()
    keys=sorted(g for g in costs if costs[g] is not None)
    bits={g:1<<j for j,g in enumerate(keys)}
    size=1<<len(keys)
    witness=[None]*size
    for outage in combinations(sorted(deps),min(failures,len(deps))):
        lost=0
        for g in keys:
            live=services[g].difference(outage)
            if len(live)<required[g] or sum(supply[g][d] for d in live)<demand[g]:
                lost |= bits[g]
        subset=lost
        while True:
            witness[subset]=list(outage)
            if not subset:
                break
            subset=(subset-1)&lost
    choices=[]
    for mask in range(size):
        chosen=[g for g in keys if bits[g]&mask]
        additions={d:sum(supply[g].get(d,0) for g in chosen)-ceilings[d] for d in sorted(deps)}
        needed=[[d,v] for d,v in additions.items() if v>0]
        choices.append((sum(v for d,v in needed),sum(costs[g] for g in chosen),chosen,mask,needed))
    choices.sort()
    for p in result['plans']:
        breaches=[sum(bits.get(g,0) for g in s) for s in p['minimal_breaches']]
        frontier=[]
        for amount,price,chosen,mask,needed in choices:
            if frontier and (price>frontier[-1]['effort'] or
                (price==frontier[-1]['effort'] and amount>frontier[-1]['additional_units'])):
                continue
            if all(witness[m&mask] is None for m in breaches):
                if not frontier or price<frontier[-1]['effort']:
                    frontier.append(dict(additional_units=amount,effort=price,solutions=[]))
                frontier[-1]['solutions'].append(dict(actions=chosen,additions=needed))
        p['headroom']=frontier[0] if frontier else None
        p['tradeoffs']=frontier
        p['affordable_index']=next((i for i in reversed(range(len(frontier)))
                                    if frontier[i]['additional_units']<=allowance),None)
    return result

def previous_headroom(data):
    if type(data)!=dict or 'charge_headroom' not in data:
        return previous_throughput(data)
    if len(data)!=1:
        raise ValueError()
    doc=data['charge_headroom']
    if type(doc)!=dict or set(doc)!=set('options bounds mandatory cap drops groups fees limit target costs failures domains extra required units demand ceilings'.split()):
        raise ValueError()
    doc=dict(doc)
    for k in ['bounds','fees','groups','costs','domains','extra','required','units','demand','ceilings']:
        if type(doc[k])!=dict or any(str(int(i))!=i for i in doc[k]):
            raise ValueError()
        doc[k]={int(i):v for i,v in doc[k].items()}
    opts=doc['options']
    if (type(opts)!=list or not 1<=len(opts)<=64 or type(doc['mandatory'])!=list
        or len(doc['bounds'])>64 or len(doc['fees'])>10):
        raise ValueError()
    for o in opts:
        if (type(o)!=dict or set(o)!=set('peak routes dropped covered'.split())
            or type(o['peak'])!=int or o['peak']<0 or type(o['routes'])!=list
            or len(o['routes'])!=len(opts[0]['routes']) or type(o['dropped'])!=list
            or type(o['covered'])!=list or any(type(i)!=int for i in o['covered'])
            or o['covered']!=[i for i,v in enumerate(o['routes']) if v is not None]):
            raise ValueError()
    return headroom(**doc)

def headroom(options,bounds,mandatory,cap,drops,groups,fees,limit,target,costs,failures,domains,extra,required,units,demand,ceilings):
    """Exact planning under joint live count and capacity requirements."""
    from itertools import combinations
    result=throughput(options,bounds,mandatory,cap,drops,groups,fees,limit,target,costs,failures,domains,extra,required,units,demand)
    supply={g:dict(zip([domains[g],*extra[g]],units[g])) for g in units}
    services={g:{domains[g],*extra[g]} for g in extra}
    deps=set().union(*services.values())
    if (type(ceilings)!=dict or set(ceilings)!=deps or
        any(type(d)!=int or type(c)!=int or c<0 for d,c in ceilings.items())):
        raise ValueError()
    keys=sorted(g for g in costs if costs[g] is not None)
    bits={g:1<<j for j,g in enumerate(keys)}
    size=1<<len(keys)
    witness=[None]*size
    for outage in combinations(sorted(deps),min(failures,len(deps))):
        lost=0
        for g in keys:
            live=services[g].difference(outage)
            if len(live)<required[g] or sum(supply[g][d] for d in live)<demand[g]:
                lost |= bits[g]
        subset=lost
        while True:
            witness[subset]=list(outage)
            if not subset:
                break
            subset=(subset-1)&lost
    choices=[]
    for mask in range(size):
        chosen=[g for g in keys if bits[g]&mask]
        additions={d:sum(supply[g].get(d,0) for g in chosen)-ceilings[d] for d in sorted(deps)}
        needed=[[d,v] for d,v in additions.items() if v>0]
        choices.append((sum(v for d,v in needed),sum(costs[g] for g in chosen),chosen,mask,needed))
    choices.sort()
    for p in result['plans']:
        breaches=[sum(bits.get(g,0) for g in s) for s in p['minimal_breaches']]
        p['headroom']=None
        if p['throughput_obstruction'] is not None:
            continue
        for amount,price,chosen,mask,needed in choices:
            best=p['headroom']
            if best is not None and (amount,price)!=(best['additional_units'],best['effort']):
                break
            if all(witness[m&mask] is None for m in breaches):
                if best is None:
                    best=p['headroom']=dict(additional_units=amount,effort=price,solutions=[])
                best['solutions'].append(dict(actions=chosen,additions=needed))
    return result

def previous_throughput(data):
    if type(data)!=dict or 'charge_throughput' not in data:
        return previous_fallback(data)
    if len(data)!=1:
        raise ValueError()
    doc=data['charge_throughput']
    if type(doc)!=dict or set(doc)!=set('options bounds mandatory cap drops groups fees limit target costs failures domains extra required units demand'.split()):
        raise ValueError()
    doc=dict(doc)
    for k in ['bounds','fees','groups','costs','domains','extra','required','units','demand']:
        if type(doc[k])!=dict or any(str(int(i))!=i for i in doc[k]):
            raise ValueError()
        doc[k]={int(i):v for i,v in doc[k].items()}
    opts=doc['options']
    if (type(opts)!=list or not 1<=len(opts)<=64 or type(doc['mandatory'])!=list
        or len(doc['bounds'])>64 or len(doc['fees'])>10):
        raise ValueError()
    for o in opts:
        if (type(o)!=dict or set(o)!=set('peak routes dropped covered'.split())
            or type(o['peak'])!=int or o['peak']<0 or type(o['routes'])!=list
            or len(o['routes'])!=len(opts[0]['routes']) or type(o['dropped'])!=list
            or type(o['covered'])!=list or any(type(i)!=int for i in o['covered'])
            or o['covered']!=[i for i,v in enumerate(o['routes']) if v is not None]):
            raise ValueError()
    return throughput(**doc)

def throughput(options,bounds,mandatory,cap,drops,groups,fees,limit,target,costs,failures,domains,extra,required,units,demand):
    """Exact planning under joint live count and capacity requirements."""
    from itertools import combinations
    result=fallback(options,bounds,mandatory,cap,drops,groups,fees,limit,target,costs,failures,domains,extra,required)
    if type(units)!=dict or type(demand)!=dict or units.keys()!=required.keys() or demand.keys()!=required.keys():
        raise ValueError()
    for g,values in units.items():
        if (type(g)!=int or type(values)!=list or len(values)!=1+len(extra[g])
            or any(type(v)!=int or v<1 for v in values)
            or type(demand[g])!=int or demand[g]<1):
            raise ValueError()
    supply={g:dict(zip([domains[g],*extra[g]],units[g])) for g in units}
    services={g:{domains[g],*extra[g]} for g in extra}
    deps=set().union(*services.values())
    keys=sorted(g for g in costs if costs[g] is not None)
    bits={g:1<<j for j,g in enumerate(keys)}
    size=1<<len(keys)
    witness=[None]*size
    for outage in combinations(sorted(deps),min(failures,len(deps))):
        lost=0
        for g in keys:
            live=services[g].difference(outage)
            if len(live)<required[g] or sum(supply[g][d] for d in live)<demand[g]:
                lost |= bits[g]
        subset=lost
        while True:
            witness[subset]=list(outage)
            if not subset:
                break
            subset=(subset-1)&lost
    choices=[]
    for mask in range(size):
        chosen=[g for g in keys if bits[g]&mask]
        choices.append((sum(costs[g] for g in chosen),chosen,mask))
    choices.sort()
    for p in result['plans']:
        breaches=[(sum(bits.get(g,0) for g in s),s) for s in p['minimal_breaches']]
        p['throughput_effort']=None
        p['throughput_sets']=[]
        p['throughput_obstruction']=next((dict(breach=s,outages=witness[m]) for m,s in breaches
                                       if witness[m] is not None),None)
        if p['throughput_obstruction'] is not None:
            continue
        for price,chosen,mask in choices:
            if p['throughput_effort'] is not None and price>p['throughput_effort']:
                break
            if all(witness[m&mask] is None for m,s in breaches):
                p['throughput_effort']=price
                p['throughput_sets'].append(chosen)
    return result

def previous_fallback(data):
    if type(data)!=dict or 'charge_fallback' not in data:
        return previous_cascade(data)
    if len(data)!=1:
        raise ValueError()
    doc=data['charge_fallback']
    if type(doc)!=dict or set(doc)!=set('options bounds mandatory cap drops groups fees limit target costs failures domains extra required'.split()):
        raise ValueError()
    doc=dict(doc)
    for k in ['bounds','fees','groups','costs','domains','extra','required']:
        if type(doc[k])!=dict or any(str(int(i))!=i for i in doc[k]):
            raise ValueError()
        doc[k]={int(i):v for i,v in doc[k].items()}
    opts=doc['options']
    if (type(opts)!=list or not 1<=len(opts)<=64 or type(doc['mandatory'])!=list
        or len(doc['bounds'])>64 or len(doc['fees'])>10):
        raise ValueError()
    for o in opts:
        if (type(o)!=dict or set(o)!=set('peak routes dropped covered'.split())
            or type(o['peak'])!=int or o['peak']<0 or type(o['routes'])!=list
            or len(o['routes'])!=len(opts[0]['routes']) or type(o['dropped'])!=list
            or type(o['covered'])!=list or any(type(i)!=int for i in o['covered'])
            or o['covered']!=[i for i,v in enumerate(o['routes']) if v is not None]):
            raise ValueError()
    return fallback(**doc)

def fallback(options,bounds,mandatory,cap,drops,groups,fees,limit,target,costs,failures,domains,extra,required):
    """Exact planning under minimum live service requirements."""
    from itertools import combinations
    if type(required)!=dict or type(extra)!=dict or required.keys()!=extra.keys():
        raise ValueError()
    for g,k in required.items():
        if type(g)!=int or type(k)!=int or type(extra[g])!=list or not 1<=k<=1+len(extra[g]):
            raise ValueError()
    result=cascade(options,bounds,mandatory,cap,drops,groups,fees,limit,target,costs,failures,domains,extra)
    services={g:{domains[g],*extra[g]} for g in extra}
    deps=set().union(*services.values())
    keys=sorted(g for g in costs if costs[g] is not None)
    bits={g:1<<j for j,g in enumerate(keys)}
    size=1<<len(keys)
    witness=[None]*size
    for outage in combinations(sorted(deps),min(failures,len(deps))):
        lost=sum(bits[g] for g in keys if len(services[g].difference(outage))<required[g])
        subset=lost
        while True:
            witness[subset]=list(outage)
            if not subset:
                break
            subset=(subset-1)&lost
    choices=[]
    for mask in range(size):
        chosen=[g for g in keys if bits[g]&mask]
        choices.append((sum(costs[g] for g in chosen),chosen,mask))
    choices.sort()
    for p in result['plans']:
        breaches=[(sum(bits.get(g,0) for g in s),s) for s in p['minimal_breaches']]
        p['fallback_effort']=None
        p['fallback_sets']=[]
        p['fallback_obstruction']=next((dict(breach=s,outages=witness[m]) for m,s in breaches
                                       if witness[m] is not None),None)
        if p['fallback_obstruction'] is not None:
            continue
        for price,chosen,mask in choices:
            if p['fallback_effort'] is not None and price>p['fallback_effort']:
                break
            if all(witness[m&mask] is None for m,s in breaches):
                p['fallback_effort']=price
                p['fallback_sets'].append(chosen)
    return result

def previous_cascade(data):
    if type(data)!=dict or 'charge_cascade' not in data:
        return previous_domains(data)
    if len(data)!=1:
        raise ValueError()
    doc=data['charge_cascade']
    if type(doc)!=dict or set(doc)!=set('options bounds mandatory cap drops groups fees limit target costs failures domains extra'.split()):
        raise ValueError()
    doc=dict(doc)
    for k in ['bounds','fees','groups','costs','domains','extra']:
        if type(doc[k])!=dict or any(str(int(i))!=i for i in doc[k]):
            raise ValueError()
        doc[k]={int(i):v for i,v in doc[k].items()}
    opts=doc['options']
    if (type(opts)!=list or not 1<=len(opts)<=64 or type(doc['mandatory'])!=list
        or len(doc['bounds'])>64 or len(doc['fees'])>10):
        raise ValueError()
    for o in opts:
        if (type(o)!=dict or set(o)!=set('peak routes dropped covered'.split())
            or type(o['peak'])!=int or o['peak']<0 or type(o['routes'])!=list
            or len(o['routes'])!=len(opts[0]['routes']) or type(o['dropped'])!=list
            or type(o['covered'])!=list or any(type(i)!=int for i in o['covered'])
            or o['covered']!=[i for i,v in enumerate(o['routes']) if v is not None]):
            raise ValueError()
    return cascade(**doc)

def cascade(options,bounds,mandatory,cap,drops,groups,fees,limit,target,costs,failures,domains,extra):
    """Exact planning under overlapping shared dependencies."""
    from itertools import combinations
    if type(extra)!=dict or type(domains)!=dict or extra.keys()!=domains.keys():
        raise ValueError()
    deps=set()
    for g,others in extra.items():
        if (type(g)!=int or type(domains[g])!=int or type(others)!=list or len(others)>9
            or any(type(i)!=int or i<0 for i in others)
            or len(set(others))!=len(others) or domains[g] in others):
            raise ValueError()
        deps.update([domains[g],*others])
    if len(deps)>10:
        raise ValueError()
    result=domain_plans(options,bounds,mandatory,cap,drops,groups,fees,limit,target,costs,failures,domains)
    keys=sorted(g for g in costs if costs[g] is not None)
    bits={g:1<<j for j,g in enumerate(keys)}
    size=1<<len(keys)
    witness=[None]*size
    for outage in combinations(sorted(deps),min(failures,len(deps))):
        lost=sum(bits[g] for g in keys if domains[g] in outage or set(extra[g]).intersection(outage))
        subset=lost
        while True:
            witness[subset]=list(outage)
            if not subset:
                break
            subset=(subset-1)&lost
    choices=[]
    for mask in range(size):
        chosen=[g for g in keys if bits[g]&mask]
        choices.append((sum(costs[g] for g in chosen),chosen,mask))
    choices.sort()
    for p in result['plans']:
        breaches=[(sum(bits.get(g,0) for g in s),s) for s in p['minimal_breaches']]
        p['cascade_effort']=None
        p['cascade_sets']=[]
        p['cascade_obstruction']=next((dict(breach=s,outages=witness[m]) for m,s in breaches
                                       if witness[m] is not None),None)
        if p['cascade_obstruction'] is not None:
            continue
        for price,chosen,mask in choices:
            if p['cascade_effort'] is not None and price>p['cascade_effort']:
                break
            if all(witness[m&mask] is None for m,s in breaches):
                p['cascade_effort']=price
                p['cascade_sets'].append(chosen)
    return result

def previous_domains(data):
    if type(data)!=dict or 'charge_domains' not in data:
        return previous_redundancy(data)
    if len(data)!=1:
        raise ValueError()
    doc=data['charge_domains']
    if type(doc)!=dict or set(doc)!=set('options bounds mandatory cap drops groups fees limit target costs failures domains'.split()):
        raise ValueError()
    doc=dict(doc)
    for k in ['bounds','fees','groups','costs','domains']:
        if type(doc[k])!=dict or any(str(int(i))!=i for i in doc[k]):
            raise ValueError()
        doc[k]={int(i):v for i,v in doc[k].items()}
    opts=doc['options']
    if (type(opts)!=list or not 1<=len(opts)<=64 or type(doc['mandatory'])!=list
        or len(doc['bounds'])>64 or len(doc['fees'])>10):
        raise ValueError()
    for o in opts:
        if (type(o)!=dict or set(o)!=set('peak routes dropped covered'.split())
            or type(o['peak'])!=int or o['peak']<0 or type(o['routes'])!=list
            or len(o['routes'])!=len(opts[0]['routes']) or type(o['dropped'])!=list
            or type(o['covered'])!=list or any(type(i)!=int for i in o['covered'])
            or o['covered']!=[i for i,v in enumerate(o['routes']) if v is not None]):
            raise ValueError()
    return domain_plans(**doc)

def domain_plans(options,bounds,mandatory,cap,drops,groups,fees,limit,target,costs,failures,domains):
    """Find minimum effort when each outage removes a whole domain."""
    if (type(domains)!=dict or type(costs)!=dict or domains.keys()!=costs.keys()
        or any(type(g)!=int or type(d)!=int or d<0 for g,d in domains.items())):
        raise ValueError()
    result=redundancy(options,bounds,mandatory,cap,drops,groups,fees,limit,target,costs,failures)
    keys=sorted(g for g,v in costs.items() if v is not None)
    choices=[]
    for mask in range(1<<len(keys)):
        chosen=[g for j,g in enumerate(keys) if mask>>j&1]
        choices.append((sum(costs[g] for g in chosen),chosen))
    choices.sort()
    for p in result['plans']:
        breaches=[set(s) for s in p['minimal_breaches']]
        def sources(s,selection):
            return {domains[g] for g in s.intersection(selection)}
        p['domain_effort']=None
        p['domain_sets']=[]
        p['domain_obstruction']=next((dict(breach=sorted(s),outages=sorted(sources(s,keys)))
                                       for s in breaches if len(sources(s,keys))<=failures),None)
        if p['domain_obstruction'] is not None:
            continue
        for price,chosen in choices:
            if p['domain_effort'] is not None and price>p['domain_effort']:
                break
            if all(len(sources(s,chosen))>failures for s in breaches):
                p['domain_effort']=price
                p['domain_sets'].append(chosen)
    return result

def previous_redundancy(data):
    if type(data)!=dict or 'charge_redundancy' not in data:
        return previous_effort(data)
    if len(data)!=1:
        raise ValueError()
    doc=data['charge_redundancy']
    if type(doc)!=dict or set(doc)!=set('options bounds mandatory cap drops groups fees limit target costs failures'.split()):
        raise ValueError()
    doc=dict(doc)
    for k in ['bounds','fees','groups','costs']:
        if type(doc[k])!=dict or any(str(int(i))!=i for i in doc[k]):
            raise ValueError()
        doc[k]={int(i):v for i,v in doc[k].items()}
    opts=doc['options']
    if (type(opts)!=list or not 1<=len(opts)<=64 or type(doc['mandatory'])!=list
        or len(doc['bounds'])>64 or len(doc['fees'])>10):
        raise ValueError()
    for o in opts:
        if (type(o)!=dict or set(o)!=set('peak routes dropped covered'.split())
            or type(o['peak'])!=int or o['peak']<0 or type(o['routes'])!=list
            or len(o['routes'])!=len(opts[0]['routes']) or type(o['dropped'])!=list
            or type(o['covered'])!=list or any(type(i)!=int for i in o['covered'])
            or o['covered']!=[i for i,v in enumerate(o['routes']) if v is not None]):
            raise ValueError()
    return redundancy(**doc)

def redundancy(options,bounds,mandatory,cap,drops,groups,fees,limit,target,costs,failures):
    """Minimum upfront effort with up to failures selected actions lost."""
    if type(failures)!=int or not 0<=failures<=10:
        raise ValueError()
    result=effort(options,bounds,mandatory,cap,drops,groups,fees,limit,target,costs)
    keys=sorted(g for g,v in costs.items() if v is not None)
    choices=[]
    for mask in range(1<<len(keys)):
        chosen=[g for j,g in enumerate(keys) if mask>>j&1]
        choices.append((sum(costs[g] for g in chosen),chosen))
    choices.sort()
    for p in result['plans']:
        breaches=[set(s) for s in p['minimal_breaches']]
        p['resilient_effort']=None
        p['resilient_sets']=[]
        p['obstruction']=next((dict(breach=sorted(s),lost=sorted(s.intersection(keys)))
                               for s in breaches if len(s.intersection(keys))<=failures),None)
        if p['obstruction'] is not None:
            continue
        for price,chosen in choices:
            if p['resilient_effort'] is not None and price>p['resilient_effort']:
                break
            if all(len(s.intersection(chosen))>failures for s in breaches):
                p['resilient_effort']=price
                p['resilient_sets'].append(chosen)
    return result

def previous_effort(data):
    if type(data)!=dict or 'charge_effort' not in data:
        return previous_shield(data)
    if len(data)!=1:
        raise ValueError()
    doc=data['charge_effort']
    if type(doc)!=dict or set(doc)!=set('options bounds mandatory cap drops groups fees limit target costs'.split()):
        raise ValueError()
    doc=dict(doc)
    for k in ['bounds','fees','groups','costs']:
        if type(doc[k])!=dict or any(str(int(i))!=i for i in doc[k]):
            raise ValueError()
        doc[k]={int(i):v for i,v in doc[k].items()}
    opts=doc['options']
    if (type(opts)!=list or not 1<=len(opts)<=64 or type(doc['mandatory'])!=list
        or len(doc['bounds'])>64 or len(doc['fees'])>10):
        raise ValueError()
    for o in opts:
        if (type(o)!=dict or set(o)!=set('peak routes dropped covered'.split())
            or type(o['peak'])!=int or o['peak']<0 or type(o['routes'])!=list
            or len(o['routes'])!=len(opts[0]['routes']) or type(o['dropped'])!=list
            or type(o['covered'])!=list or any(type(i)!=int for i in o['covered'])
            or o['covered']!=[i for i,v in enumerate(o['routes']) if v is not None]):
            raise ValueError()
    return effort(**doc)

def effort(options,bounds,mandatory,cap,drops,groups,fees,limit,target,costs):
    """Enumerate all lowest-effort interventions, respecting unavailable groups."""
    if (type(costs)!=dict or type(fees)!=dict or costs.keys()!=fees.keys()
        or any(type(k)!=int or (v is not None and (type(v)!=int or v<=0))
               for k,v in costs.items())):
        raise ValueError()
    result=shield(options,bounds,mandatory,cap,drops,groups,fees,limit,target)
    available=sorted(g for g,v in costs.items() if v is not None)
    candidates=[]
    for mask in range(1<<len(available)):
        choice=[g for j,g in enumerate(available) if mask>>j&1]
        candidates.append((sum(costs[g] for g in choice),choice))
    candidates.sort()
    for plan in result['plans']:
        threats=[set(s) for s in plan['minimal_breaches']]
        plan['minimum_effort']=None
        plan['optimal_sets']=[]
        plan['unavoidable']=next((sorted(s) for s in threats if s.isdisjoint(available)),None)
        if plan['unavoidable'] is not None:
            continue
        for price,choice in candidates:
            if plan['minimum_effort'] is not None and price>plan['minimum_effort']:
                break
            if all(not s.isdisjoint(choice) for s in threats):
                plan['minimum_effort']=price
                plan['optimal_sets'].append(choice)
    return result

def previous_shield(data):
    if type(data)!=dict or 'charge_shield' not in data:
        return previous_reach(data)
    if len(data)!=1:
        raise ValueError()
    doc=data['charge_shield']
    if type(doc)!=dict or set(doc)!=set('options bounds mandatory cap drops groups fees limit target'.split()):
        raise ValueError()
    doc=dict(doc)
    for k in ['bounds','fees','groups']:
        if type(doc[k])!=dict or any(str(int(i))!=i for i in doc[k]):
            raise ValueError()
        doc[k]={int(i):v for i,v in doc[k].items()}
    opts=doc['options']
    if (type(opts)!=list or not 1<=len(opts)<=64 or type(doc['mandatory'])!=list
        or len(doc['bounds'])>64 or len(doc['fees'])>10):
        raise ValueError()
    for o in opts:
        if (type(o)!=dict or set(o)!=set('peak routes dropped covered'.split())
            or type(o['peak'])!=int or o['peak']<0 or type(o['routes'])!=list
            or len(o['routes'])!=len(opts[0]['routes']) or type(o['dropped'])!=list
            or type(o['covered'])!=list or any(type(i)!=int for i in o['covered'])
            or o['covered']!=[i for i,v in enumerate(o['routes']) if v is not None]):
            raise ValueError()
    return shield(**doc)

def shield(options,bounds,mandatory,cap,drops,groups,fees,limit,target):
    """Compute all minimum-cardinality stabilizers per eligible plan."""
    from itertools import combinations
    report=reach(options,bounds,mandatory,cap,drops,groups,fees,limit,target)
    if not report['plans']:
        return report
    keys=sorted(fees)
    plans=report['plans']
    losses=[p['withdraw'] for p in plans]
    conflicts=[[] for p in plans]
    for k in range(len(keys)+1):
        for raised in combinations(keys,k):
            if sum(fees[g] for g in raised)>limit:
                continue
            active=frozenset(raised)
            costs=[sum(bounds[i][int(groups[i] in active)] for i in a) for a in losses]
            low=min(costs)
            for bad,cost in zip(conflicts,costs):
                if cost-low>target and not any(s<=active for s in bad):
                    bad.append(active)
    for plan,bad in zip(plans,conflicts):
        plan['minimal_breaches']=[sorted(s) for s in bad]
        plan['stabilizers']=[]
        if bad and not bad[0]:
            continue
        for k in range(len(keys)+1):
            solutions=[list(v) for v in combinations(keys,k)
                       if all(not s.isdisjoint(v) for s in bad)]
            if solutions:
                plan['stabilizers']=solutions
                break
    return report

def previous_reach(data):
    if type(data)!=dict or 'charge_reach' not in data:
        return previous_breakpoints(data)
    if len(data)!=1:
        raise ValueError()
    doc=data['charge_reach']
    if type(doc)!=dict or set(doc)!=set('options bounds mandatory cap drops groups fees limit target'.split()):
        raise ValueError()
    doc=dict(doc)
    for k in ['bounds','fees','groups']:
        if type(doc[k])!=dict or any(str(int(i))!=i for i in doc[k]):
            raise ValueError()
        doc[k]={int(i):v for i,v in doc[k].items()}
    opts=doc['options']
    if (type(opts)!=list or not 1<=len(opts)<=64 or type(doc['mandatory'])!=list
        or len(doc['bounds'])>64 or len(doc['fees'])>10):
        raise ValueError()
    for o in opts:
        if (type(o)!=dict or set(o)!=set('peak routes dropped covered'.split())
            or type(o['peak'])!=int or o['peak']<0 or type(o['routes'])!=list
            or len(o['routes'])!=len(opts[0]['routes']) or type(o['dropped'])!=list
            or type(o['covered'])!=list or any(type(i)!=int for i in o['covered'])
            or o['covered']!=[i for i,v in enumerate(o['routes']) if v is not None]):
            raise ValueError()
    return reach(**doc)

def reach(options,bounds,mandatory,cap,drops,groups,fees,limit,target):
    """First budget at which each distinct fixed choice can violate target."""
    if type(target)!=int or target<0:
        raise ValueError()
    options=tuple(options)
    mandatory=tuple(mandatory)
    if len(fees)>10:
        raise ValueError()
    check=tariff_repairs(options,bounds,mandatory,cap,drops,groups,fees,limit)
    if 'choices' not in check:
        return dict(status=check['status'],plans=[],maximum=None)
    menu={}
    for j,o in enumerate(options):
        lost=tuple(sorted(bounds.keys()-set(o['covered'])))
        if o['peak']<=cap and len(o['dropped'])<=drops and not set(lost).intersection(mandatory):
            menu.setdefault(lost,[]).append(j)
    from itertools import combinations
    scenarios=sorted((sum(fees[g] for g in s),s) for k in range(len(fees)+1)
                     for s in combinations(sorted(fees),k) if sum(fees[g] for g in s)<=limit)
    failures={}
    for spend,raised in scenarios:
        cost={a:sum(bounds[i][int(groups[i] in raised)] for i in a) for a in menu}
        rival=min(menu,key=lambda a:(cost[a],a))
        for a in menu:
            regret=cost[a]-cost[rival]
            if a not in failures and regret>target:
                failures[a]=dict(spend=spend,raised=list(raised),rival=list(rival),regret=regret)
    plans=[]
    for a in sorted(menu):
        fail=failures.get(a)
        end=limit if fail is None else fail['spend']-1
        plans.append(dict(withdraw=list(a),options=menu[a],through=end if end>=0 else None,failure=fail))
    best=max(p['through'] for p in plans if p['through'] is not None)
    return dict(status='horizon' if best==limit else 'bounded',maximum=best,plans=plans)

def previous_breakpoints(data):
    if type(data)!=dict or 'charge_breakpoints' not in data:
        return previous_tariff(data)
    if len(data)!=1:
        raise ValueError()
    doc=data['charge_breakpoints']
    if type(doc)!=dict or set(doc)!=set('options bounds mandatory cap drops groups fees limit'.split()):
        raise ValueError()
    doc=dict(doc)
    for k in ['bounds','fees','groups']:
        if type(doc[k])!=dict or any(str(int(i))!=i for i in doc[k]):
            raise ValueError()
        doc[k]={int(i):v for i,v in doc[k].items()}
    opts=doc['options']
    if (type(opts)!=list or not 1<=len(opts)<=64 or type(doc['mandatory'])!=list
        or len(doc['bounds'])>64 or len(doc['fees'])>10):
        raise ValueError()
    for o in opts:
        if (type(o)!=dict or set(o)!=set('peak routes dropped covered'.split())
            or type(o['peak'])!=int or o['peak']<0 or type(o['routes'])!=list
            or len(o['routes'])!=len(opts[0]['routes']) or type(o['dropped'])!=list
            or type(o['covered'])!=list or any(type(i)!=int for i in o['covered'])
            or o['covered']!=[i for i,v in enumerate(o['routes']) if v is not None]):
            raise ValueError()
    return budget_curve(**doc)

def budget_curve(options,bounds,mandatory,cap,drops,groups,fees,limit):
    """Inclusive integer intervals. One menu evaluation per competing pair."""
    options=tuple(options)
    mandatory=tuple(mandatory)
    initial=tariff_repairs(options,bounds,mandatory,cap,drops,groups,fees,0)
    if type(limit)!=int or limit<0:
        raise ValueError('Expected nonnegative integer limit')
    if 'choices' not in initial:
        return [dict(start=0,end=limit,status=initial['status'])]
    menu={}
    for j,o in enumerate(options):
        if o['peak']>cap or len(o['dropped'])>drops:
            continue
        lost=tuple(sorted(bounds.keys()-set(o['covered'])))
        if not set(mandatory).intersection(lost):
            menu.setdefault(lost,[]).append(j)
    # One event per strict improvement. Removing dominated states is safe:
    # a cheaper state with equal or larger gain can afford every continuation.
    events={}
    for a in menu:
        for b in menu:
            gap=sum(bounds[i][0] for i in a)-sum(bounds[i][0] for i in b)
            gains={}
            for sign,items in [(1,a),(-1,b)]:
                for i in items:
                    lo,hi=bounds[i]
                    g=groups[i]
                    gains[g]=gains.get(g,0)+sign*(hi-lo)
            states={0:gap}
            for g,v in sorted(gains.items()):
                if v<=0:
                    continue
                for p,x in list(states.items()):
                    q=p+fees[g]
                    if q<=limit and (q not in states or x+v>states[q]):
                        states[q]=x+v
                high=None
                for p in sorted(states):
                    if high is None or states[p]>high:
                        high=states[p]
                    else:
                        del states[p]
            for p,x in states.items():
                events.setdefault(p,[]).append((a,x))
    worst=dict.fromkeys(menu,0)
    result=[]
    previous=None
    for p in sorted(events):
        for a,x in events[p]:
            worst[a]=max(worst[a],x)
        score=min(worst.values())
        winners=sorted(a for a in menu if worst[a]==score)
        if (score,winners)!=previous:
            if result:
                result[-1]['end']=p-1
            result.append(dict(start=p,end=limit,status=initial['status'],regret=score,
                         choices=[dict(withdraw=list(a),options=menu[a]) for a in winners]))
            previous=score,winners
    return result

def previous_tariff(data):
    key='charge_loss_fork_tariff'
    if type(data) is not dict or key not in data:
        return previous_linked_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_tariff_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_tariff_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_tariff(sides,allowance,cap,limit)]


"""Find least-cost withdrawals of requested positions while respecting mandatory positions."""
def tariff_repairs(options,bounds,mandatory,cap,drops,groups,fees,limit):
    """Positions in a group share one fractional increase from low to high."""
    if (type(bounds)!=dict or type(groups)!=dict or groups.keys()!=bounds.keys()
        or any(type(i)!=int or type(g)!=int or g<0 for i,g in groups.items())
        or type(limit)!=int or limit<0 or type(fees)!=dict
        or set(fees)!=set(groups.values())
        or any(type(g)!=int or type(v)!=int or v<1 for g,v in fees.items())
        or any(type(v) not in (list,tuple) or len(v)!=2 or type(v[0])!=int
               or type(v[1])!=int or not 1<=v[0]<=v[1] for v in bounds.values())):
        raise ValueError('Invalid bounds, groups or limit')
    options=tuple(options)
    mandatory=tuple(mandatory)
    low={i:v[0] for i,v in bounds.items()}
    base=repairs(options,low,mandatory,cap,drops)
    if 'cost' not in base:
        return base
    menu={}
    for j,o in enumerate(options):
        if o['peak']>cap or len(o['dropped'])>drops:
            continue
        lost=tuple(sorted(bounds.keys()-set(o['covered'])))
        if not set(lost).intersection(mandatory):
            menu.setdefault(lost,[]).append(j)
    exposure={}
    for lost in menu:
        delta={}
        for i in lost:
            g=groups[i]
            delta[g]=delta.get(g,0)+bounds[i][1]-low[i]
        exposure[lost]=(sum(low[i] for i in lost),delta)
    best=None
    choices=[]
    for lost in sorted(menu):
        cost,a=exposure[lost]
        worst=-1
        for rival in sorted(menu):
            other,b=exposure[rival]
            states={0:(0,())}
            for g in sorted(a):
                gain=a[g]-b.get(g,0)
                if gain<=0:
                    continue
                for spend,(value,path) in list(states.items()):
                    price=spend+fees[g]
                    if price<=limit:
                        candidate=(value+gain,path+(g,))
                        if price not in states or candidate[0]>states[price][0]:
                            states[price]=candidate
            spend=min(states,key=lambda p:(-states[p][0],p))
            gap=cost-other+states[spend][0]
            if gap>worst:
                worst=gap
                witness=dict(rival=list(rival),raised=list(states[spend][1]),spent=spend)
        if best is None or worst<best:
            choices=[]
            best=worst
        if worst==best:
            choices.append(dict(withdraw=list(lost),options=menu[lost],**witness))
    return dict(status=base['status'],regret=best,choices=choices)


def fork_tariff(sides,goal,cap,allowance):
    result=fork_linked(sides,goal,cap,allowance)
    if result is None:
        return None
    tables=[]
    for table in result['pin']:
        rows=[]
        for row in table:
            bands=[]
            for band in row['bands']:
                options=band['options']
                ceiling=min(o['peak'] for o in options)
                bounds={i:[1,3] for o in options if o['peak']==ceiling for i in o['covered']}
                groups={i:i//2 for i in bounds}
                fees={g:list(groups.values()).count(g) for g in set(groups.values())}
                report=tariff_repairs(options,bounds,[],ceiling,len(options[0]['routes']),groups,fees,2)
                bands.append(dict(through=band['through'],pins=sorted(bounds),cap=ceiling,report=report))
            rows.append(dict(by=row['by'],bands=bands))
        tables.append(rows)
    result['tariff']=tables
    return result


def previous_linked_request(data):
    key='charge_loss_fork_linked'
    if type(data) is not dict or key not in data:
        return previous_shock_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_linked_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_linked_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_linked(sides,allowance,cap,limit)]


"""Find least-cost withdrawals of requested positions while respecting mandatory positions."""
def linked_repairs(options,bounds,mandatory,cap,drops,groups,limit):
    """Positions in a group share one fractional increase from low to high."""
    if (type(bounds)!=dict or type(groups)!=dict or groups.keys()!=bounds.keys()
        or any(type(i)!=int or type(g)!=int or g<0 for i,g in groups.items())
        or type(limit)!=int or limit<0 or limit>len(set(groups.values()))
        or any(type(v) not in (list,tuple) or len(v)!=2 or type(v[0])!=int
               or type(v[1])!=int or not 1<=v[0]<=v[1] for v in bounds.values())):
        raise ValueError('Invalid bounds, groups or limit')
    mandatory=tuple(mandatory)
    low={i:v[0] for i,v in bounds.items()}
    base=repairs(options,low,mandatory,cap,drops)
    if 'cost' not in base:
        return base
    menu={}
    for j,o in enumerate(options):
        if o['peak']>cap or len(o['dropped'])>drops:
            continue
        lost=tuple(sorted(bounds.keys()-set(o['covered'])))
        if not set(lost).intersection(mandatory):
            menu.setdefault(lost,[]).append(j)
    exposure={}
    for lost in menu:
        delta={}
        for i in lost:
            g=groups[i]
            delta[g]=delta.get(g,0)+bounds[i][1]-low[i]
        exposure[lost]=(sum(low[i] for i in lost),delta)
    best=None
    choices=[]
    for lost in sorted(menu):
        cost,a=exposure[lost]
        worst=-1
        for rival in sorted(menu):
            other,b=exposure[rival]
            gains=sorted((b.get(g,0)-v,g) for g,v in a.items() if v>b.get(g,0))[:limit]
            gap=cost-other-sum(v for v,g in gains)
            if gap>worst:
                worst=gap
                witness=dict(rival=list(rival),raised=sorted(g for v,g in gains))
        if best is None or worst<best:
            choices=[]
            best=worst
        if worst==best:
            choices.append(dict(withdraw=list(lost),options=menu[lost],**witness))
    return dict(status=base['status'],regret=best,choices=choices)


def fork_linked(sides,goal,cap,allowance):
    result=fork_shock(sides,goal,cap,allowance)
    if result is None:
        return None
    tables=[]
    for table in result['pin']:
        rows=[]
        for row in table:
            bands=[]
            for band in row['bands']:
                options=band['options']
                ceiling=min(o['peak'] for o in options)
                bounds={i:[1,3] for o in options if o['peak']==ceiling for i in o['covered']}
                report=linked_repairs(options,bounds,[],ceiling,len(options[0]['routes']),{i:i//2 for i in bounds},int(bool(bounds)))
                bands.append(dict(through=band['through'],pins=sorted(bounds),cap=ceiling,report=report))
            rows.append(dict(by=row['by'],bands=bands))
        tables.append(rows)
    result['linked']=tables
    return result


def previous_shock_request(data):
    key='charge_loss_fork_shock'
    if type(data) is not dict or key not in data:
        return previous_stability_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_shock_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_shock_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_shock(sides,allowance,cap,limit)]


"""Find least-cost withdrawals of requested positions while respecting mandatory positions."""
def shock_repairs(options,bounds,mandatory,cap,drops,limit):
    if type(limit)!=int or limit<0:
        raise ValueError("Expected a nonnegative shock limit")
    if type(bounds) is not dict or any(type(v) not in (list,tuple) or len(v)!=2
        or type(v[0])!=int or type(v[1])!=int or not 1<=v[0]<=v[1] for v in bounds.values()):
        raise ValueError('Invalid cost intervals')
    mandatory=tuple(mandatory)
    low={i:v[0] for i,v in bounds.items()}
    base=repairs(options,low,mandatory,cap,drops)
    if 'cost' not in base:
        return base
    groups={}
    for j,o in enumerate(options):
        if o['peak']>cap or len(o['dropped'])>drops:
            continue
        missing=tuple(sorted(bounds.keys()-set(o['covered'])))
        if not set(missing).intersection(mandatory):
            groups.setdefault(missing,[]).append(j)
    costs={k:sum(low[i] for i in k) for k in groups}
    spread={i:v[1]-v[0] for i,v in bounds.items()}
    best=None
    choices=[]
    for lost in sorted(groups):
        order=sorted((i for i in lost if spread[i]),key=lambda i:(-spread[i],i))
        worst=-1
        for rival in sorted(groups):
            raised=[i for i in order if i not in rival][:limit]
            gap=costs[lost]-costs[rival]+sum(spread[i] for i in raised)
            if gap>worst:
                worst=gap
                witness=dict(withdraw=list(lost),options=groups[lost],rival=list(rival),raised=raised)
        if best is None or worst<best:
            best=worst
            choices=[]
        if worst==best:
            choices.append(witness)
    return dict(status=base['status'],regret=best,choices=choices)


def fork_shock(sides,goal,cap,allowance):
    result=fork_stability(sides,goal,cap,allowance)
    if result is None:
        return None
    tables=[]
    for table in result['pin']:
        rows=[]
        for row in table:
            bands=[]
            for band in row['bands']:
                options=band['options']
                ceiling=min(o['peak'] for o in options)
                bounds={i:[1,3] for o in options if o['peak']==ceiling for i in o['covered']}
                report=shock_repairs(options,bounds,[],ceiling,len(options[0]['routes']),1)
                bands.append(dict(through=band['through'],pins=sorted(bounds),cap=ceiling,report=report))
            rows.append(dict(by=row['by'],bands=bands))
        tables.append(rows)
    result['shock']=tables
    return result


def previous_stability_request(data):
    key='charge_loss_fork_stability'
    if type(data) is not dict or key not in data:
        return previous_repair_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_stability_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_stability_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_stability(sides,allowance,cap,limit)]


"""Find least-cost withdrawals of requested positions while respecting mandatory positions."""
def stable_repairs(options,bounds,mandatory,cap,drops):
    if type(bounds) is not dict or any(type(v) not in (list,tuple) or len(v)!=2
        or type(v[0])!=int or type(v[1])!=int or not 1<=v[0]<=v[1] for v in bounds.values()):
        raise ValueError('Invalid cost intervals')
    mandatory=tuple(mandatory)
    low={i:v[0] for i,v in bounds.items()}
    base=repairs(options,low,mandatory,cap,drops)
    if 'cost' not in base:
        return base
    groups={}
    for j,o in enumerate(options):
        if o['peak']>cap or len(o['dropped'])>drops:
            continue
        missing=tuple(sorted(bounds.keys()-set(o['covered'])))
        if not set(missing).intersection(mandatory):
            groups.setdefault(missing,[]).append(j)
    best=None
    choices=[]
    for lost,indices in sorted(groups.items()):
        prices=low.copy()
        prices.update({i:bounds[i][1] for i in lost})
        alternative=repairs(options,prices,mandatory,cap,drops)
        regret=sum(prices[i] for i in lost)-alternative['cost']
        if best is None or regret<best:
            best=regret
            choices=[]
        if regret==best:
            choices.append(dict(withdraw=list(lost),options=indices,
                                rival=alternative['choices'][0]['withdraw']))
    return dict(status=base['status'],regret=best,choices=choices)


def fork_stability(sides,goal,cap,allowance):
    result=fork_repair(sides,goal,cap,allowance)
    if result is None:
        return None
    tables=[]
    for table in result['pin']:
        rows=[]
        for row in table:
            bands=[]
            for band in row['bands']:
                options=band['options']
                ceiling=min(o['peak'] for o in options)
                bounds={i:[1,3] for o in options if o['peak']==ceiling for i in o['covered']}
                report=stable_repairs(options,bounds,[],ceiling,len(options[0]['routes']))
                bands.append(dict(through=band['through'],pins=sorted(bounds),cap=ceiling,report=report))
            rows.append(dict(by=row['by'],bands=bands))
        tables.append(rows)
    result['stability']=tables
    return result


def previous_repair_request(data):
    key='charge_loss_fork_repair'
    if type(data) is not dict or key not in data:
        return previous_participation_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_repair_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_repair_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_repair(sides,allowance,cap,limit)]


"""Find least-cost withdrawals of requested positions while respecting mandatory positions."""
def repairs(options, costs, locked, cap, drops):
    locked=tuple(locked)
    def natural(x):
        return type(x) is int and x >= 0
    if (not natural(cap) or not natural(drops) or type(costs) is not dict
        or any(not natural(i) or not natural(w) or not w for i,w in costs.items())
        or any(not natural(i) or i not in costs for i in locked)
        or any(i>=len(o['routes']) for i in costs for o in options)):
        raise ValueError('Invalid costs, limits or positions')
    live=False
    best=None
    witnesses={}
    for j,o in enumerate(options):
        if o['peak']>cap or len(o['dropped'])>drops:
            continue
        live=True
        missing=tuple(sorted(costs.keys()-set(o['covered'])))
        if set(locked).intersection(missing):
            continue
        total=sum(costs[i] for i in missing)
        if best is None or total<best:
            best=total
            witnesses.clear()
        if total==best:
            witnesses.setdefault(missing,[]).append(j)
    if best is None:
        return {'status':'mandatory_conflict' if live else 'limits'}
    return dict(status='feasible' if best==0 else 'repair',cost=best,
                choices=[dict(withdraw=list(k),options=witnesses[k]) for k in sorted(witnesses)])

def fork_repair(sides,goal,cap,allowance):
    result=fork_participation(sides,goal,cap,allowance)
    if result is None:
        return None
    tables=[]
    for table in result['pin']:
        rows=[]
        for row in table:
            bands=[]
            for band in row['bands']:
                options=band['options']
                ceiling=min(o['peak'] for o in options)
                weights={i:1 for o in options if o['peak']==ceiling for i in o['covered']}
                report=repairs(options,weights,[],ceiling,len(options[0]['routes']))
                bands.append(dict(through=band['through'],pins=sorted(weights),cap=ceiling,report=report))
            rows.append(dict(by=row['by'],bands=bands))
        tables.append(rows)
    result['repair']=tables
    return result


def previous_participation_request(data):
    key='charge_loss_fork_participation'
    if type(data) is not dict or key not in data:
        return previous_least_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_participation_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_participation_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_participation(sides,allowance,cap,limit)]


def fork_participation(sides,goal,cap,allowance):
    result=fork_least(sides,goal,cap,allowance)
    if result is not None:
        result['participation']=[participation_ranges(table) for table in result['pin']]
    return result


def conflict_participation(band,pins,cap,drops):
    """Return a feasible witness or a minimum-cardinality conflict with witnesses."""
    if (type(pins) is not list or any(type(i) is not int or i<0 for i in pins)
            or any(type(i) is not int or i<0 for i in (cap,drops))):
        raise ValueError()
    options=band['options']
    if any(i>=len(options[0]['routes']) for i in pins):
        raise ValueError()
    live=[(i,set(o['covered'])) for i,o in enumerate(options)
          if o['peak']<=cap and len(o['dropped'])<=drops]
    live.sort(key=lambda pair:(options[pair[0]]['worst'],options[pair[0]]['peak'],pair[0]))
    def witness(required):
        return next((i for i,covered in live if required<=covered),None)
    required=set(pins)
    found=witness(required)
    if found is not None:
        return dict(status='feasible',option=found)
    if not live:
        return dict(status='limits')
    states={(1<<len(live))-1:((),1,{})}
    for i in sorted(required):
        mask=sum(1<<j for j,(_,covered) in enumerate(live) if i in covered)
        nxt=states.copy()
        for active,(prefix,count,hits) in states.items():
            remaining=active & mask
            if remaining==active:
                continue
            candidate=prefix+(i,)
            totals={**hits,i:count}
            if remaining not in nxt or len(candidate)<len(nxt[remaining][0]):
                nxt[remaining]=(candidate,count,totals)
            elif len(candidate)==len(nxt[remaining][0]):
                old,n,prior=nxt[remaining]
                for j,value in prior.items():
                    totals[j]=totals.get(j,0)+value
                nxt[remaining]=(min(old,candidate),n+count,totals)
        states=nxt
    core,count,hits=states[0]
    participation=[[i,hits.get(i,0)] for i in sorted(required)]
    return dict(status='conflict',core=list(core),count=count,
                participation=participation,every=[i for i,n in participation if n==count],
                witnesses=[witness(set(core)-{i}) for i in core])


def participation_ranges(table):
    rows=[]
    for row in table:
        bands=[]
        for band in row['bands']:
            options=band['options']
            cap=min(o['peak'] for o in options)
            pins=sorted({i for o in options for i in o['covered']})
            bands.append(dict(through=band['through'],pins=pins,cap=cap,
                              report=conflict_participation(band,pins,cap,len(pins))))
        rows.append(dict(by=row['by'],bands=bands))
    return rows


def previous_least_request(data):
    key='charge_loss_fork_least'
    if type(data) is not dict or key not in data:
        return previous_core_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_least_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_least_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_least(sides,allowance,cap,limit)]


def fork_least(sides,goal,cap,allowance):
    result=fork_core(sides,goal,cap,allowance)
    if result is not None:
        result['least']=[least_ranges(table) for table in result['pin']]
    return result


def least_conflict(band,pins,cap,drops):
    """Return a feasible witness or a minimum-cardinality conflict with witnesses."""
    if (type(pins) is not list or any(type(i) is not int or i<0 for i in pins)
            or any(type(i) is not int or i<0 for i in (cap,drops))):
        raise ValueError()
    options=band['options']
    if any(i>=len(options[0]['routes']) for i in pins):
        raise ValueError()
    live=[(i,set(o['covered'])) for i,o in enumerate(options)
          if o['peak']<=cap and len(o['dropped'])<=drops]
    live.sort(key=lambda pair:(options[pair[0]]['worst'],options[pair[0]]['peak'],pair[0]))
    def witness(required):
        return next((i for i,covered in live if required<=covered),None)
    required=set(pins)
    found=witness(required)
    if found is not None:
        return dict(status='feasible',option=found)
    if not live:
        return dict(status='limits')
    states={(1<<len(live))-1:((),1)}
    for i in sorted(required):
        mask=sum(1<<j for j,(_,covered) in enumerate(live) if i in covered)
        nxt=states.copy()
        for active,(prefix,count) in states.items():
            remaining=active & mask
            if remaining==active:
                continue
            candidate=prefix+(i,)
            if remaining not in nxt or len(candidate)<len(nxt[remaining][0]):
                nxt[remaining]=(candidate,count)
            elif len(candidate)==len(nxt[remaining][0]):
                old,n=nxt[remaining]
                nxt[remaining]=(min(old,candidate),n+count)
        states=nxt
    core,count=states[0]
    return dict(status='conflict',core=list(core),count=count,
                witnesses=[witness(set(core)-{i}) for i in core])


def least_ranges(table):
    rows=[]
    for row in table:
        bands=[]
        for band in row['bands']:
            options=band['options']
            cap=min(o['peak'] for o in options)
            pins=sorted({i for o in options for i in o['covered']})
            bands.append(dict(through=band['through'],pins=pins,cap=cap,
                              report=least_conflict(band,pins,cap,len(pins))))
        rows.append(dict(by=row['by'],bands=bands))
    return rows


def previous_core_request(data):
    key='charge_loss_fork_core'
    if type(data) is not dict or key not in data:
        return previous_pin_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_core_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_core_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_core(sides,allowance,cap,limit)]


def fork_core(sides,goal,cap,allowance):
    result=fork_pin(sides,goal,cap,allowance)
    if result is not None:
        result['core']=[core_ranges(table) for table in result['pin']]
    return result


def explain_pins(band,pins,cap,drops):
    """Return a feasible witness or a deletion-minimal conflict with witnesses."""
    if (type(pins) is not list or any(type(i) is not int or i<0 for i in pins)
            or any(type(i) is not int or i<0 for i in (cap,drops))):
        raise ValueError()
    options=band['options']
    if any(i>=len(options[0]['routes']) for i in pins):
        raise ValueError()
    live=[(i,set(o['covered'])) for i,o in enumerate(options)
          if o['peak']<=cap and len(o['dropped'])<=drops]
    live.sort(key=lambda pair:(options[pair[0]]['worst'],options[pair[0]]['peak'],pair[0]))
    def witness(required):
        return next((i for i,covered in live if required<=covered),None)
    required=set(pins)
    found=witness(required)
    if found is not None:
        return dict(status='feasible',option=found)
    if not live:
        return dict(status='limits')
    for i in sorted(required,reverse=True):
        if witness(required-{i}) is None:
            required.remove(i)
    return dict(status='conflict',core=sorted(required),
                witnesses=[witness(required-{i}) for i in sorted(required)])


def core_ranges(table):
    rows=[]
    for row in table:
        bands=[]
        for band in row['bands']:
            options=band['options']
            cap=min(o['peak'] for o in options)
            pins=sorted({i for o in options for i in o['covered']})
            bands.append(dict(through=band['through'],pins=pins,cap=cap,
                              report=explain_pins(band,pins,cap,len(pins))))
        rows.append(dict(by=row['by'],bands=bands))
    return rows


def previous_pin_request(data):
    key='charge_loss_fork_pin'
    if type(data) is not dict or key not in data:
        return previous_turn_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_pin_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_pin_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_pin(sides,allowance,cap,limit)]


def fork_pin(sides,goal,cap,allowance):
    result=fork_turn(sides,goal,cap,allowance)
    if result is not None:
        result['pin']=[pin_ranges(groups) for groups in result['limits']]
    return result


def pin_ranges(groups):
    result=[]
    plans=[p for g in groups for p in g]
    for t in sorted({len(p['path']) for p in plans}):
        usable=[[p for p in g if len(p['path'])<=t] for g in groups]
        candidates={}
        for a in sorted({p['insert'] for g in usable for p in g}):
            floors=[min((p['remove'] for p in g if p['insert']<=a),default=None) for g in usable]
            for d in sorted({v for v in floors if v is not None}):
                paths=[min((p['path'] for p in g if p['insert']<=a and p['remove']<=d),
                           key=lambda z:(len(z),z),default=None) for g in usable]
                reached=sum(v is not None for v in paths)
                candidates[a+int(a>0),d+int(d>0)]=dict(reached=reached,routes=paths,
                    steps=sum(len(v) for v in paths if v is not None))
        bands=[]
        for q in sorted({v['reached'] for v in candidates.values()}):
            eligible=[pair for pair,v in candidates.items() if v['reached']>=q]
            costs={(a,d):(a+3*d,3*a+d) for a,d in eligible}
            ideal=list(map(min,zip(*costs.values())))
            options=[]
            for a,d in eligible:
                excess=[v-i for v,i in zip(costs[a,d],ideal)]
                options.append(dict(candidates[a,d],insert=a,remove=d,
                    costs=list(costs[a,d]),ideal=ideal,excess=excess,worst=max(excess)))
            anchor=min(options,key=lambda o:(max(o['costs']),o['worst'],-o['reached'],
                                              o['steps'],o['insert'],o['remove']))
            required=[j for j,path in enumerate(anchor['routes']) if path is not None]
            for o in options:
                o['dropped']=[j for j in required if o['routes'][j] is None]
                o['covered']=[j for j,path in enumerate(o['routes']) if path is not None]
                o['peak']=max(o['costs'])
            winners=[o for o in options if not any(
                p['peak']<=o['peak'] and set(p['covered']).issuperset(o['covered'])
                and p['worst']<o['worst'] for p in options)]
            band=dict(through=q,initial=required,options=winners)
            if bands and dict(bands[-1],through=q)==band:bands[-1]=band
            else:bands.append(band)
        if not result or result[-1]['bands']!=bands:result.append(dict(by=t,bands=bands))
    return result


def previous_turn_request(data):
    key='charge_loss_fork_turn'
    if type(data) is not dict or key not in data:
        return previous_keep_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_turn_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_turn_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_turn(sides,allowance,cap,limit)]


def fork_turn(sides,goal,cap,allowance):
    result=fork_keep(sides,goal,cap,allowance)
    if result is not None:
        result['turn']=[turn_ranges(groups) for groups in result['limits']]
    return result


def turn_ranges(groups):
    result=[]
    plans=[p for g in groups for p in g]
    for t in sorted({len(p['path']) for p in plans}):
        usable=[[p for p in g if len(p['path'])<=t] for g in groups]
        candidates={}
        for a in sorted({p['insert'] for g in usable for p in g}):
            floors=[min((p['remove'] for p in g if p['insert']<=a),default=None) for g in usable]
            for d in sorted({v for v in floors if v is not None}):
                paths=[min((p['path'] for p in g if p['insert']<=a and p['remove']<=d),
                           key=lambda z:(len(z),z),default=None) for g in usable]
                reached=sum(v is not None for v in paths)
                candidates[a+int(a>0),d+int(d>0)]=dict(reached=reached,routes=paths,
                    steps=sum(len(v) for v in paths if v is not None))
        bands=[]
        for q in sorted({v['reached'] for v in candidates.values()}):
            eligible=[pair for pair,v in candidates.items() if v['reached']>=q]
            costs={(a,d):(a+3*d,3*a+d) for a,d in eligible}
            ideal=list(map(min,zip(*costs.values())))
            options=[]
            for a,d in eligible:
                excess=[v-i for v,i in zip(costs[a,d],ideal)]
                options.append(dict(candidates[a,d],insert=a,remove=d,
                    costs=list(costs[a,d]),ideal=ideal,excess=excess,worst=max(excess)))
            anchor=min(options,key=lambda o:(max(o['costs']),o['worst'],-o['reached'],
                                              o['steps'],o['insert'],o['remove']))
            required=[j for j,path in enumerate(anchor['routes']) if path is not None]
            for o in options:
                o['dropped']=[j for j in required if o['routes'][j] is None]
                o['peak']=max(o['costs'])
            winners=[o for o in options if not any(
                p['peak']<=o['peak'] and len(p['dropped'])<=len(o['dropped'])
                and p['worst']<o['worst'] for p in options)]
            band=dict(through=q,initial=required,options=winners)
            if bands and dict(bands[-1],through=q)==band:bands[-1]=band
            else:bands.append(band)
        if not result or result[-1]['bands']!=bands:result.append(dict(by=t,bands=bands))
    return result


def previous_keep_request(data):
    key='charge_loss_fork_keep'
    if type(data) is not dict or key not in data:
        return previous_ceiling_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_keep_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_keep_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_keep(sides,allowance,cap,limit)]


def fork_keep(sides,goal,cap,allowance):
    result=fork_ceiling(sides,goal,cap,allowance)
    if result is not None:
        result['keep']=[keep_ranges(groups) for groups in result['limits']]
    return result


def keep_ranges(groups):
    result=[]
    plans=[p for g in groups for p in g]
    for t in sorted({len(p['path']) for p in plans}):
        usable=[[p for p in g if len(p['path'])<=t] for g in groups]
        candidates={}
        for a in sorted({p['insert'] for g in usable for p in g}):
            floors=[min((p['remove'] for p in g if p['insert']<=a),default=None) for g in usable]
            for d in sorted({v for v in floors if v is not None}):
                paths=[min((p['path'] for p in g if p['insert']<=a and p['remove']<=d),
                           key=lambda z:(len(z),z),default=None) for g in usable]
                reached=sum(v is not None for v in paths)
                candidates[a+int(a>0),d+int(d>0)]=dict(reached=reached,routes=paths,
                    steps=sum(len(v) for v in paths if v is not None))
        bands=[]
        for q in sorted({v['reached'] for v in candidates.values()}):
            eligible=[pair for pair,v in candidates.items() if v['reached']>=q]
            costs={(a,d):(a+3*d,3*a+d) for a,d in eligible}
            ideal=list(map(min,zip(*costs.values())))
            options=[]
            for a,d in eligible:
                excess=[v-i for v,i in zip(costs[a,d],ideal)]
                options.append(dict(candidates[a,d],insert=a,remove=d,
                    costs=list(costs[a,d]),ideal=ideal,excess=excess,worst=max(excess)))
            anchor=min(options,key=lambda o:(max(o['costs']),o['worst'],-o['reached'],
                                              o['steps'],o['insert'],o['remove']))
            required=[j for j,path in enumerate(anchor['routes']) if path is not None]
            options=[o for o in options if all(o['routes'][j] is not None for j in required)]
            levels=[]
            for minimum in sorted({max(o['costs']) for o in options}):
                affordable=[o for o in options if max(o['costs'])<=minimum]
                worst=min(o['worst'] for o in affordable)
                selected=[o for o in affordable if o['worst']==worst]
                if not levels or levels[-1]['options']!=selected:
                    levels.append(dict(minimum=minimum,options=selected))
            if bands and levels==bands[-1]['levels']:bands[-1]['through']=q
            else:bands.append(dict(through=q,levels=levels))
        if not result or result[-1]['bands']!=bands:result.append(dict(by=t,bands=bands))
    return result


def previous_ceiling_request(data):
    key='charge_loss_fork_ceiling'
    if type(data) is not dict or key not in data:
        return previous_margin_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_ceiling_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_ceiling_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_ceiling(sides,allowance,cap,limit)]


def fork_ceiling(sides,goal,cap,allowance):
    result=fork_margin(sides,goal,cap,allowance)
    if result is not None:
        result['ceiling']=[ceiling_ranges(groups) for groups in result['limits']]
    return result


def ceiling_ranges(groups):
    result=[]
    plans=[p for g in groups for p in g]
    for t in sorted({len(p['path']) for p in plans}):
        usable=[[p for p in g if len(p['path'])<=t] for g in groups]
        candidates={}
        for a in sorted({p['insert'] for g in usable for p in g}):
            floors=[min((p['remove'] for p in g if p['insert']<=a),default=None) for g in usable]
            for d in sorted({v for v in floors if v is not None}):
                paths=[min((p['path'] for p in g if p['insert']<=a and p['remove']<=d),
                           key=lambda z:(len(z),z),default=None) for g in usable]
                reached=sum(v is not None for v in paths)
                candidates[a+int(a>0),d+int(d>0)]=dict(reached=reached,routes=paths,
                    steps=sum(len(v) for v in paths if v is not None))
        bands=[]
        for q in sorted({v['reached'] for v in candidates.values()}):
            eligible=[pair for pair,v in candidates.items() if v['reached']>=q]
            costs={(a,d):(a+3*d,3*a+d) for a,d in eligible}
            ideal=list(map(min,zip(*costs.values())))
            options=[]
            for a,d in eligible:
                excess=[v-i for v,i in zip(costs[a,d],ideal)]
                options.append(dict(candidates[a,d],insert=a,remove=d,
                    costs=list(costs[a,d]),ideal=ideal,excess=excess,worst=max(excess)))
            levels=[]
            for minimum in sorted({max(o['costs']) for o in options}):
                affordable=[o for o in options if max(o['costs'])<=minimum]
                worst=min(o['worst'] for o in affordable)
                selected=[o for o in affordable if o['worst']==worst]
                if not levels or levels[-1]['options']!=selected:
                    levels.append(dict(minimum=minimum,options=selected))
            if bands and levels==bands[-1]['levels']:bands[-1]['through']=q
            else:bands.append(dict(through=q,levels=levels))
        if not result or result[-1]['bands']!=bands:result.append(dict(by=t,bands=bands))
    return result


def previous_margin_request(data):
    key='charge_loss_fork_margin'
    if type(data) is not dict or key not in data:
        return previous_quota_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_margin_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_margin_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_margin(sides,allowance,cap,limit)]


def fork_margin(sides,goal,cap,allowance):
    result=fork_quota(sides,goal,cap,allowance)
    if result is not None:
        result['margin']=[margin_ranges(groups) for groups in result['limits']]
    return result


def margin_ranges(groups):
    result=[]
    plans=[p for g in groups for p in g]
    for t in sorted({len(p['path']) for p in plans}):
        usable=[[p for p in g if len(p['path'])<=t] for g in groups]
        candidates={}
        for a in sorted({p['insert'] for g in usable for p in g}):
            floors=[min((p['remove'] for p in g if p['insert']<=a),default=None) for g in usable]
            for d in sorted({v for v in floors if v is not None}):
                paths=[min((p['path'] for p in g if p['insert']<=a and p['remove']<=d),
                           key=lambda z:(len(z),z),default=None) for g in usable]
                reached=sum(v is not None for v in paths)
                candidates[a+int(a>0),d+int(d>0)]=dict(reached=reached,routes=paths,
                    steps=sum(len(v) for v in paths if v is not None))
        bands=[]
        for q in sorted({v['reached'] for v in candidates.values()}):
            eligible=[pair for pair,v in candidates.items() if v['reached']>=q]
            costs={(a,d):(a+3*d,3*a+d) for a,d in eligible}
            ideal=list(map(min,zip(*costs.values())))
            options=[]
            for a,d in eligible:
                excess=[v-i for v,i in zip(costs[a,d],ideal)]
                options.append(dict(candidates[a,d],insert=a,remove=d,
                    costs=list(costs[a,d]),ideal=ideal,excess=excess,worst=max(excess)))
            best=min(o['worst'] for o in options)
            options=[o for o in options if o['worst']==best]
            if bands and options==bands[-1]['options']:bands[-1]['through']=q
            else:bands.append(dict(through=q,options=options))
        if not result or result[-1]['bands']!=bands:result.append(dict(by=t,bands=bands))
    return result


def previous_quota_request(data):
    key='charge_loss_fork_quota'
    if type(data) is not dict or key not in data:
        return previous_ratio_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_quota_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_quota_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_quota(sides,allowance,cap,limit)]


def fork_quota(sides,goal,cap,allowance):
    result=fork_ratio(sides,goal,cap,allowance)
    if result is not None:
        result['quota']=[quota_ranges(groups) for groups in result['limits']]
    return result


def quota_ranges(groups):
    from fractions import Fraction
    result=[]
    plans=[p for g in groups for p in g]
    for t in sorted({len(p['path']) for p in plans}):
        usable=[[p for p in g if len(p['path'])<=t] for g in groups]
        candidates={}
        for a in sorted({p['insert'] for g in usable for p in g}):
            floors=[min((p['remove'] for p in g if p['insert']<=a),default=None) for g in usable]
            for d in sorted({v for v in floors if v is not None}):
                paths=[min((p['path'] for p in g if p['insert']<=a and p['remove']<=d),
                           key=lambda z:(len(z),z),default=None) for g in usable]
                reached=sum(v is not None for v in paths)
                candidates[a+int(a>0),d+int(d>0)]=dict(reached=reached,routes=paths,
                    steps=sum(len(v) for v in paths if v is not None))
        bands=[]
        for q in sorted({v['reached'] for v in candidates.values()}):
            eligible=[pair for pair,v in candidates.items() if v['reached']>=q]
            options=[]
            for a,d in eligible:
                if any(u<=a and v<=d and (a,d)!=(u,v) for u,v in eligible):continue
                lo=max([Fraction(0)]+[Fraction(d-v,u-a) for u,v in eligible if u>a])
                hi=min((Fraction(v-d,a-u) for u,v in eligible if u<a),default=None)
                if hi is not None and hi<lo:continue
                options.append(dict(candidates[a,d],insert=a,remove=d,
                    low=[lo.numerator,lo.denominator],
                    high=None if hi is None else [hi.numerator,hi.denominator]))
            if bands and options==bands[-1]['options']:bands[-1]['through']=q
            else:bands.append(dict(through=q,options=options))
        if not result or result[-1]['bands']!=bands:result.append(dict(by=t,bands=bands))
    return result


def previous_ratio_request(data):
    key='charge_loss_fork_ratio'
    if type(data) is not dict or key not in data:
        return previous_price_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_ratio_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_ratio_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_ratio(sides,allowance,cap,limit)]


def fork_ratio(sides,goal,cap,allowance):
    result=fork_price(sides,goal,cap,allowance)
    if result is not None:
        result['ratio']=[ratio_ranges(groups) for groups in result['limits']]
    return result


def ratio_ranges(groups):
    """All minimum-cost splits for full reachable coverage at each deadline."""
    from fractions import Fraction
    lengths=sorted({len(p['path']) for g in groups for p in g})
    out=[]
    for t in lengths:
        eligible=[[p for p in g if len(p['path'])<=t] for g in groups]
        live=[g for g in eligible if g]
        frontier=[]
        for a in sorted({p['insert'] for g in live for p in g}):
            subsets=[[p['remove'] for p in g if p['insert']<=a] for g in live]
            if not all(subsets):continue
            d=max(map(min,subsets))
            pair=(a+int(a>0),d+int(d>0))
            if not frontier or pair[1]<frontier[-1][1]:frontier.append(pair)
        options=[]
        for a,d in frontier:
            low=max([Fraction(0)]+[Fraction(d-v,u-a) for u,v in frontier if u>a])
            high=min((Fraction(v-d,a-u) for u,v in frontier if u<a),default=None)
            if high is not None and high<low:continue
            routes=[min((p['path'] for p in g if p['insert']<=max(0,a-1)
                         and p['remove']<=max(0,d-1)),key=lambda p:(len(p),p),default=None)
                    for g in eligible]
            def endpoint(f):return None if f is None else [f.numerator,f.denominator]
            options.append(dict(insert=a,remove=d,low=endpoint(low),high=endpoint(high),
                                steps=sum(len(p) for p in routes if p is not None),routes=routes))
        if not out or options!=out[-1]['options']:
            out.append(dict(by=t,reached=len(live),options=options))
    return out


def previous_price_request(data):
    key='charge_loss_fork_price'
    if type(data) is not dict or key not in data:
        return previous_blind_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_price_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_price_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_price(sides,allowance,cap,limit)]


def fork_price(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    portfolios=[]
    coverage=[]
    safeguards=[]
    restorations=[]
    preparations=[]
    covers=[]
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in range(2,len(costs)+1):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        all_candidates=candidates
        candidates=[v for v in candidates if v[2]<=3]
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in all_candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min((x for x in ranking if x[2]<=3),default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        qualifying=[]
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            if max(gaps)<=0:
                qualifying.append((size,ids,steps,profile))
            if size>3:
                continue
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        minimal=[]
        for _,members,_,_ in sorted(qualifying):
            if not any(set(prior)<=set(members) for prior in minimal):
                minimal.append(members)
        essential=[j for j in range(1,len(costs)+1) if minimal and all(j in row for row in minimal)]
        without=[next((row for row in minimal if j not in row),None) for j in range(1,len(costs)+1)]
        repairs=[]
        if minimal:
            for mask in range(1<<len(costs)):
                needs={tuple(j for j in row if mask & (1<<(j-1))) for row in minimal}
                length=min(map(len,needs))
                repairs.append([list(row) for row in sorted(needs) if len(row)==length])
        blockers=[]
        guarantees=[]
        if repairs:
            n=len(costs)
            subsets=[list(c) for size in range(n+1) for c in combinations(range(1,n+1),size)]
            for subset in subsets:
                mask=sum(1<<(i-1) for i in subset)
                if repairs[mask]!=[[]] and not any(set(b)<=set(subset) for b in blockers):
                    blockers.append(subset)
            for k in range(n+1):
                ties=[]
                for reserved in subsets:
                    if ties and len(reserved)>len(ties[0]):
                        break
                    if all(not set(reserved).isdisjoint(b) for b in blockers if len(b)<=k):
                        ties.append(reserved)
                guarantees.append(dict(limit=k,reservations=ties))
        profiles=[]
        fixed=[]
        rows_by_loss=[]
        if repairs:
            buckets=[[] for _ in range(n+1)]
            for mask in range(1<<n):
                buckets[mask.bit_count()].append(mask)
            by_mask=[[] for _ in repairs]
            ready=[not entry[0] for entry in repairs]
            for k,outages in enumerate(buckets):
                budgets=[]
                best=-1
                for size,group in enumerate(buckets):
                    winners=[]
                    for reserved in group:
                        score=sum(ready[d & ~reserved] for d in outages)
                        by_mask[reserved].append(score)
                        if score>best:
                            best=score
                            winners=[]
                        if score==best:
                            winners.append([i+1 for i in range(n) if reserved>>i&1])
                    if budgets and best==budgets[-1]['covered']:
                        budgets.append(budgets[-1])
                    else:
                        budgets.append(dict(covered=best,reservations=sorted(winners)))
                rows_by_loss.append(dict(affected=k,total=len(outages),budgets=budgets))
            for members in subsets:
                mask=sum(1<<(j-1) for j in members)
                profiles.append(dict(reserve=members,counts=by_mask[mask]))
            for cap in range(n+1):
                ranks=[(-sum(v['counts']),len(v['reserve']),v['reserve']) for v in profiles if len(v['reserve'])<=cap]
                neg,size,_=min(ranks)
                tied=[r for score,l,r in ranks if score==neg and l==size]
                informed=sum(row['budgets'][cap]['covered'] for row in rows_by_loss)
                fixed.append(dict(covered=-neg,informed=informed,gap=informed+neg,reservations=tied))
        portfolios.append(dict(low=lo,high=hi,profiles=profiles,budgets=fixed))
        coverage.append(dict(low=lo,high=hi,rows=rows_by_loss))
        safeguards.append(dict(low=lo,high=hi,blockers=blockers,plans=guarantees))
        restorations.append(dict(low=lo,high=hi,repairs=repairs))
        preparations.append(dict(low=lo,high=hi,sets=minimal,essential=essential,without=without))
        _,chosen,schedule,record=min(qualifying,default=(0,None,[],[]))
        covers.append(dict(low=lo,high=hi,shortlist=chosen,schedule=schedule,
                           profile=[dict(limit=v['limit'],worst=v['worst'],optimum=v['optimum'],
                                         margin=-v['regret'],witness=v['witness']) for v in record]))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    eligible=[]
    excluded=[]
    scores={}
    for item in portfolios:
        key=[item['low'],item['high']]
        if not item['profiles']:
            excluded.append(key)
            continue
        eligible.append(key)
        for profile in item['profiles']:
            scores.setdefault(tuple(profile['reserve']),[]).append(sum(profile['counts']))
    plans=[]
    if eligible:
        for cap in range(len(costs)+1):
            ranked=[(-sum(counts),len(ids),ids,counts) for ids,counts in scores.items() if len(ids)<=cap]
            best=min(ranked)[:2]
            winners=[dict(reserve=list(ids),counts=counts) for score,size,ids,counts in sorted(ranked)
                     if (score,size)==best]
            informed=sum(item['budgets'][cap]['covered'] for item in portfolios if item['profiles'])
            plans.append(dict(covered=-best[0],informed=informed,gap=informed+best[0],options=winners))
    shared=dict(eligible=eligible,excluded=excluded,total=len(eligible)*(1<<len(costs)),budgets=plans)
    duo=[]
    for cap,base in enumerate(plans):
        single=tuple(base['options'][0]['reserve'])
        best=(-base['covered'],1,len(single),(single,))
        if base['gap']:
            allowed=sorted(key for key in scores if len(key)<=cap)
            for x,y in combinations(allowed,2):
                amount=sum(map(max,scores[x],scores[y]))
                best=min(best,(-amount,2,len(x)+len(y),(x,y)))
        menu=best[-1]
        columns=list(zip(*(scores[r] for r in menu)))
        counts=[max(col) for col in columns]
        choices=[col.index(max(col)) for col in columns]
        duo.append(dict(menu=list(map(list,menu)),choices=choices,counts=counts,
                        covered=-best[0],gain=-best[0]-base['covered'],gap=base['informed']+best[0]))
    span=[]
    for cap in range(len(plans)):
        keys=sorted(k for k in scores if len(k)<=cap)
        target=list(map(max,zip(*(scores[k] for k in keys))))
        paths={0:(0,0,())}
        for key in keys:
            bits=sum(1<<i for i,t in enumerate(target) if scores[key][i]==t)
            for mask,(count,size,path) in list(paths.items()):
                if mask|bits==mask:continue
                rank=count+1,size+len(key),path+(key,)
                if mask|bits not in paths or rank<paths[mask|bits]:
                    paths[mask|bits]=rank
        menu=paths[(1<<len(target))-1][2]
        routes=[next(j for j,k in enumerate(menu) if scores[k][i]==t) for i,t in enumerate(target)]
        span.append(dict(menu=list(map(list,menu)),choices=routes,counts=target,covered=sum(target)))
    swap=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        repairs=[]
        for j,old in enumerate(menu):
            fixed=[max([scores[m][i] for m in menu if m!=old] or [0]) for i in range(len(eligible))]
            def rank(key):
                losses=[t-max(a,b) for t,a,b in zip(plan['counts'],fixed,scores[key])]
                return max(losses),sum(losses),len(key),key
            best=min((rank(k) for k in scores if len(k)<=cap and k not in menu),default=None)
            if best is None:
                repairs.append(None)
                continue
            worst,gap,_,key=best
            changed=menu[:j]+[key]+menu[j+1:]
            cols=list(zip(*(scores[m] for m in changed)))
            repairs.append(dict(replacement=list(key),worst=worst,gap=gap,counts=list(map(max,cols)),
                                choices=[c.index(max(c)) for c in cols]))
        swap.append(repairs)
    price=[]
    blind=[]
    def committed(groups,budget,x=1,y=1):
        def reserve(n):return n+int(n>0)
        safe=[[dict(insert=reserve(p['insert']),remove=reserve(p['remove']),path=p['path'])
               for p in group] for group in groups]
        result=deadline_table(safe,budget+1,x,y)
        for row in result:
            for opt in row['options']:
                def select(group):
                    paths=(p['path'] for p in group if p['insert']<=opt['insert']
                           and p['remove']<=opt['remove'] and len(p['path'])<=row['by'])
                    return min(paths,key=lambda path:(len(path),path),default=None)
                opt['routes']=list(map(select,safe))
        return result
    derate=[]
    def paired_requirements(group):
        requirements={}
        for left in group:
            for right in group:
                a,d=left['insert'],right['remove']
                key=max(a+int(a>0),right['insert']),max(d+int(d>0),left['remove'])
                longest=max(len(left['path']),len(right['path']))
                if key not in requirements or requirements[key]>longest:requirements[key]=longest
        return [dict(insert=a,remove=d,path=range(length)) for (a,d),length in requirements.items()]
    deadline=[]
    def deadline_table(groups,budget,x=1,y=1):
        times=sorted({len(p['path']) for group in groups for p in group})
        if not times:return []
        if times==[0]:
            return [dict(by=0,options=[dict(reached=len(groups),insert=0,remove=0,steps=0)])]
        table=[]
        for when in times:
            winners={}
            for add in range(budget+1):
                for drop in range(budget+1):
                    lengths=[]
                    for group in groups:
                        n=min((len(p['path']) for p in group if p['insert']<=add and p['remove']<=drop),default=None)
                        if n is not None and n<=when:lengths.append(n)
                    rank=(-len(lengths),sum(lengths),add)
                    cost=x*add+y*drop
                    if cost not in winners or rank<winners[cost]:winners[cost]=rank
            options=[]
            reached=0
            for cost,(neg,total,add) in sorted(winners.items()):
                if -neg>reached:
                    reached=-neg
                    options.append(dict(reached=reached,insert=add,remove=(cost-x*add)//y,steps=total))
            if not table or table[-1]['options']!=options:table.append(dict(by=when,options=options))
        return table
    limits=[]
    def capacity_plans(records,capacity):
        out=[[] for _ in records]
        valid={i:r['total'] for i,r in enumerate(records) if r['total'] is not None}
        if not valid:return out
        floor=min(valid.values())
        goals={i:[] for i,v in valid.items() if v==floor}
        for i in goals:out[i].append(dict(insert=0,remove=0,path=[]))
        if len(goals)==len(records):return out
        keys=[set(r['installed']) for r in records]
        edges={i:[(j,len(keys[j]-k),len(k-keys[j])) for j in valid if j!=i]
               for i,k in enumerate(keys) if i not in goals}
        for add in range(capacity+1):
            for drop in range(capacity+1):
                routes=goals.copy()
                while True:
                    wave={}
                    for i,links in edges.items():
                        if i in routes:continue
                        for j,a,d in links:
                            if a<=add and d<=drop and j in routes:
                                wave[i]=[j]+routes[j]
                                break
                    if not wave:break
                    routes.update(wave)
                for i,path in routes.items():
                    if i in goals:continue
                    if any(x['remove']<=drop and len(x['path'])<=len(path) for x in out[i]):continue
                    out[i].append(dict(insert=add,remove=drop,path=path))
        return out
    bridge=[]
    def paths_to_optimum(rows):
        from collections import deque
        valid=[i for i,r in enumerate(rows) if r['total'] is not None]
        optimum=min((rows[i]['total'] for i in valid),default=None)
        ids=[set(r['installed']) for r in rows]
        def shortest(start,exchange):
            queue=deque([(start,[])])
            seen={start}
            while queue:
                i,path=queue.popleft()
                if optimum is not None and rows[i]['total']==optimum:return path
                for j in valid:
                    if j in seen:continue
                    a=len(ids[i]-ids[j])
                    b=len(ids[j]-ids[i])
                    if a+b==1 or (exchange and a==b==1):
                        seen.add(j)
                        queue.append((j,path+[j]))
            return None
        return [dict(single=shortest(i,False),exchange=shortest(i,True)) for i in range(len(rows))]
    edit=[]
    def frontier(rows):
        out=[]
        valid=[(set(r['installed']),r) for r in rows if r['total'] is not None]
        for start in rows:
            fixed=set(start['installed'])
            best={}
            for dest,r in valid:
                distance=len(fixed^dest)
                rank=(r['total'],len(fixed-dest),r['installed'])
                if distance not in best or rank<best[distance][0]:
                    best[distance]=rank,r
            steps=[]
            for distance,(_,r) in sorted(best.items()):
                if not steps or r['total']<steps[-1]['total']:
                    steps.append(dict(edits=distance,target=r['installed'],added=r['added'],total=r['total']))
            out.append(steps)
        return out
    retain=[]
    def installed_plans(options,threshold):
        infinity=float('inf')
        vectors={k:tuple(r['gap'] if r['worst']<=threshold else infinity for r in v[-1])
                 for k,v in options.items()}
        records=[]
        for fixed in sorted(vectors):
            row=vectors[fixed]
            best=(sum(row),0,())
            for partner,other in vectors.items():
                if partner==fixed:continue
                score=sum(map(min,row,other))
                best=min(best,(score,len(partner),partner))
            total,_,extra=best
            records.append(dict(installed=list(fixed),added=list(extra) if extra else None,
                                total=None if total==infinity else total))
        return records
    curve=[]
    pool=[]
    spare=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        def evaluate(key):
            slots=[]
            for j in range(len(menu)):
                changed=menu[:j]+[key]+menu[j+1:]
                cols=list(zip(*(scores[m] for m in changed)))
                counts=list(map(max,cols))
                losses=[t-c for t,c in zip(plan['counts'],counts)]
                slots.append(dict(worst=max(losses),gap=sum(losses),counts=counts,
                                  choices=[c.index(max(c)) for c in cols]))
            return (max(r['worst'] for r in slots),sum(r['gap'] for r in slots),len(key),key,slots)
        options={k:evaluate(k) for k in scores if len(k)<=cap and k not in menu}
        winner=min(options.values(),default=None)
        if not options:
            pool.append(None)
        else:
            peak=max(x['worst'] for x in swap[cap])
            dp={0:(0,0,())}
            for key in sorted(options):
                mask=sum(1<<j for j,r in enumerate(options[key][-1]) if r['worst']<=peak)
                for covered,(count,size,path) in list(dp.items()):
                    union=covered|mask
                    rank=count+1,size+len(key),path+(key,)
                    if union not in dp or rank<dp[union]:dp[union]=rank
            stock=dp[(1<<len(menu))-1][-1]
            assignments=[]
            for j in range(len(menu)):
                def cost(k):
                    v=options[k][-1][j]
                    return v['worst'],v['gap'],len(k),k
                chosen=min(stock,key=cost)
                assignments.append(dict(options[chosen][-1][j],replacement=list(chosen)))
            pool.append(dict(peak=peak,inventory=list(map(list,stock)),slots=assignments))
        steps=[]
        if options:
            representatives={}
            for k in sorted(options,key=lambda x:(len(x),x)):
                loss_vector=tuple(r['gap'] if r['worst']<=peak else float('inf') for r in options[k][-1])
                representatives.setdefault(loss_vector,k)
            floor=sum(map(min,zip(*representatives)))
            keys=sorted(representatives.values())
            for size in range(len(stock),len(menu)+1):
                best=None
                for group in combinations(keys,size):
                    routes=[]
                    for j in range(len(menu)):
                        valid=[(r['gap'],r['worst'],len(k),k) for k in group for r in [options[k][-1][j]] if r['worst']<=peak]
                        if not valid:break
                        routes.append(min(valid))
                    if len(routes)<len(menu):continue
                    item=sum(r[0] for r in routes),sum(map(len,group)),group,routes
                    if best is None or item<best:best=item
                if best is None:continue
                total,_,group,routes=best
                if not steps or total<steps[-1]['total']:
                    chosen=[dict(options[k][-1][j],replacement=list(k)) for j,(*_,k) in enumerate(routes)]
                    steps.append(dict(total=total,inventory=list(map(list,group)),slots=chosen))
                if total==floor:break
        curve.append(steps)
        retain.append(installed_plans(options,peak) if options else [])
        limits.append(capacity_plans(retain[-1],cap))
        price.append(dict(insert3=committed(limits[-1],cap,3,1),remove3=committed(limits[-1],cap,1,3)))
        blind.append(committed(limits[-1],cap))
        derate.append(deadline_table([paired_requirements(g) for g in limits[-1]],cap+1))
        deadline.append(deadline_table(limits[-1],cap))
        bridge.append(paths_to_optimum(retain[-1]))
        edit.append(frontier(retain[-1]))
        if winner is None:
            spare.append(None)
        else:
            worst,gap,_,key,slots=winner
            spare.append(dict(replacement=list(key),worst=worst,gap=gap,slots=slots))
    return dict(price=price,blind=blind,derate=derate,deadline=deadline,limits=limits,bridge=bridge,edit=edit,retain=retain,curve=curve,pool=pool,spare=spare,swap=swap,span=span,duo=duo,shared=shared,portfolios=portfolios,coverage=coverage,safeguards=safeguards,restorations=restorations,preparations=preparations,covers=covers,hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})




def previous_blind_request(data):
    key='charge_loss_fork_blind'
    if type(data) is not dict or key not in data:
        return previous_derate_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_blind_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_blind_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_blind(sides,allowance,cap,limit)]


def fork_blind(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    portfolios=[]
    coverage=[]
    safeguards=[]
    restorations=[]
    preparations=[]
    covers=[]
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in range(2,len(costs)+1):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        all_candidates=candidates
        candidates=[v for v in candidates if v[2]<=3]
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in all_candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min((x for x in ranking if x[2]<=3),default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        qualifying=[]
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            if max(gaps)<=0:
                qualifying.append((size,ids,steps,profile))
            if size>3:
                continue
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        minimal=[]
        for _,members,_,_ in sorted(qualifying):
            if not any(set(prior)<=set(members) for prior in minimal):
                minimal.append(members)
        essential=[j for j in range(1,len(costs)+1) if minimal and all(j in row for row in minimal)]
        without=[next((row for row in minimal if j not in row),None) for j in range(1,len(costs)+1)]
        repairs=[]
        if minimal:
            for mask in range(1<<len(costs)):
                needs={tuple(j for j in row if mask & (1<<(j-1))) for row in minimal}
                length=min(map(len,needs))
                repairs.append([list(row) for row in sorted(needs) if len(row)==length])
        blockers=[]
        guarantees=[]
        if repairs:
            n=len(costs)
            subsets=[list(c) for size in range(n+1) for c in combinations(range(1,n+1),size)]
            for subset in subsets:
                mask=sum(1<<(i-1) for i in subset)
                if repairs[mask]!=[[]] and not any(set(b)<=set(subset) for b in blockers):
                    blockers.append(subset)
            for k in range(n+1):
                ties=[]
                for reserved in subsets:
                    if ties and len(reserved)>len(ties[0]):
                        break
                    if all(not set(reserved).isdisjoint(b) for b in blockers if len(b)<=k):
                        ties.append(reserved)
                guarantees.append(dict(limit=k,reservations=ties))
        profiles=[]
        fixed=[]
        rows_by_loss=[]
        if repairs:
            buckets=[[] for _ in range(n+1)]
            for mask in range(1<<n):
                buckets[mask.bit_count()].append(mask)
            by_mask=[[] for _ in repairs]
            ready=[not entry[0] for entry in repairs]
            for k,outages in enumerate(buckets):
                budgets=[]
                best=-1
                for size,group in enumerate(buckets):
                    winners=[]
                    for reserved in group:
                        score=sum(ready[d & ~reserved] for d in outages)
                        by_mask[reserved].append(score)
                        if score>best:
                            best=score
                            winners=[]
                        if score==best:
                            winners.append([i+1 for i in range(n) if reserved>>i&1])
                    if budgets and best==budgets[-1]['covered']:
                        budgets.append(budgets[-1])
                    else:
                        budgets.append(dict(covered=best,reservations=sorted(winners)))
                rows_by_loss.append(dict(affected=k,total=len(outages),budgets=budgets))
            for members in subsets:
                mask=sum(1<<(j-1) for j in members)
                profiles.append(dict(reserve=members,counts=by_mask[mask]))
            for cap in range(n+1):
                ranks=[(-sum(v['counts']),len(v['reserve']),v['reserve']) for v in profiles if len(v['reserve'])<=cap]
                neg,size,_=min(ranks)
                tied=[r for score,l,r in ranks if score==neg and l==size]
                informed=sum(row['budgets'][cap]['covered'] for row in rows_by_loss)
                fixed.append(dict(covered=-neg,informed=informed,gap=informed+neg,reservations=tied))
        portfolios.append(dict(low=lo,high=hi,profiles=profiles,budgets=fixed))
        coverage.append(dict(low=lo,high=hi,rows=rows_by_loss))
        safeguards.append(dict(low=lo,high=hi,blockers=blockers,plans=guarantees))
        restorations.append(dict(low=lo,high=hi,repairs=repairs))
        preparations.append(dict(low=lo,high=hi,sets=minimal,essential=essential,without=without))
        _,chosen,schedule,record=min(qualifying,default=(0,None,[],[]))
        covers.append(dict(low=lo,high=hi,shortlist=chosen,schedule=schedule,
                           profile=[dict(limit=v['limit'],worst=v['worst'],optimum=v['optimum'],
                                         margin=-v['regret'],witness=v['witness']) for v in record]))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    eligible=[]
    excluded=[]
    scores={}
    for item in portfolios:
        key=[item['low'],item['high']]
        if not item['profiles']:
            excluded.append(key)
            continue
        eligible.append(key)
        for profile in item['profiles']:
            scores.setdefault(tuple(profile['reserve']),[]).append(sum(profile['counts']))
    plans=[]
    if eligible:
        for cap in range(len(costs)+1):
            ranked=[(-sum(counts),len(ids),ids,counts) for ids,counts in scores.items() if len(ids)<=cap]
            best=min(ranked)[:2]
            winners=[dict(reserve=list(ids),counts=counts) for score,size,ids,counts in sorted(ranked)
                     if (score,size)==best]
            informed=sum(item['budgets'][cap]['covered'] for item in portfolios if item['profiles'])
            plans.append(dict(covered=-best[0],informed=informed,gap=informed+best[0],options=winners))
    shared=dict(eligible=eligible,excluded=excluded,total=len(eligible)*(1<<len(costs)),budgets=plans)
    duo=[]
    for cap,base in enumerate(plans):
        single=tuple(base['options'][0]['reserve'])
        best=(-base['covered'],1,len(single),(single,))
        if base['gap']:
            allowed=sorted(key for key in scores if len(key)<=cap)
            for x,y in combinations(allowed,2):
                amount=sum(map(max,scores[x],scores[y]))
                best=min(best,(-amount,2,len(x)+len(y),(x,y)))
        menu=best[-1]
        columns=list(zip(*(scores[r] for r in menu)))
        counts=[max(col) for col in columns]
        choices=[col.index(max(col)) for col in columns]
        duo.append(dict(menu=list(map(list,menu)),choices=choices,counts=counts,
                        covered=-best[0],gain=-best[0]-base['covered'],gap=base['informed']+best[0]))
    span=[]
    for cap in range(len(plans)):
        keys=sorted(k for k in scores if len(k)<=cap)
        target=list(map(max,zip(*(scores[k] for k in keys))))
        paths={0:(0,0,())}
        for key in keys:
            bits=sum(1<<i for i,t in enumerate(target) if scores[key][i]==t)
            for mask,(count,size,path) in list(paths.items()):
                if mask|bits==mask:continue
                rank=count+1,size+len(key),path+(key,)
                if mask|bits not in paths or rank<paths[mask|bits]:
                    paths[mask|bits]=rank
        menu=paths[(1<<len(target))-1][2]
        routes=[next(j for j,k in enumerate(menu) if scores[k][i]==t) for i,t in enumerate(target)]
        span.append(dict(menu=list(map(list,menu)),choices=routes,counts=target,covered=sum(target)))
    swap=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        repairs=[]
        for j,old in enumerate(menu):
            fixed=[max([scores[m][i] for m in menu if m!=old] or [0]) for i in range(len(eligible))]
            def rank(key):
                losses=[t-max(a,b) for t,a,b in zip(plan['counts'],fixed,scores[key])]
                return max(losses),sum(losses),len(key),key
            best=min((rank(k) for k in scores if len(k)<=cap and k not in menu),default=None)
            if best is None:
                repairs.append(None)
                continue
            worst,gap,_,key=best
            changed=menu[:j]+[key]+menu[j+1:]
            cols=list(zip(*(scores[m] for m in changed)))
            repairs.append(dict(replacement=list(key),worst=worst,gap=gap,counts=list(map(max,cols)),
                                choices=[c.index(max(c)) for c in cols]))
        swap.append(repairs)
    blind=[]
    def committed(groups,budget):
        def reserve(n):return n+int(n>0)
        safe=[[dict(insert=reserve(p['insert']),remove=reserve(p['remove']),path=p['path'])
               for p in group] for group in groups]
        result=deadline_table(safe,budget+1)
        for row in result:
            for opt in row['options']:
                def select(group):
                    paths=(p['path'] for p in group if p['insert']<=opt['insert']
                           and p['remove']<=opt['remove'] and len(p['path'])<=row['by'])
                    return min(paths,key=lambda path:(len(path),path),default=None)
                opt['routes']=list(map(select,safe))
        return result
    derate=[]
    def paired_requirements(group):
        requirements={}
        for left in group:
            for right in group:
                a,d=left['insert'],right['remove']
                key=max(a+int(a>0),right['insert']),max(d+int(d>0),left['remove'])
                longest=max(len(left['path']),len(right['path']))
                if key not in requirements or requirements[key]>longest:requirements[key]=longest
        return [dict(insert=a,remove=d,path=range(length)) for (a,d),length in requirements.items()]
    deadline=[]
    def deadline_table(groups,budget):
        times=sorted({len(p['path']) for group in groups for p in group})
        if not times:return []
        if times==[0]:
            return [dict(by=0,options=[dict(reached=len(groups),insert=0,remove=0,steps=0)])]
        table=[]
        for when in times:
            winners={}
            for add in range(budget+1):
                for drop in range(budget+1):
                    lengths=[]
                    for group in groups:
                        n=min((len(p['path']) for p in group if p['insert']<=add and p['remove']<=drop),default=None)
                        if n is not None and n<=when:lengths.append(n)
                    rank=(-len(lengths),sum(lengths),add)
                    cost=add+drop
                    if cost not in winners or rank<winners[cost]:winners[cost]=rank
            options=[]
            reached=0
            for cost,(neg,total,add) in sorted(winners.items()):
                if -neg>reached:
                    reached=-neg
                    options.append(dict(reached=reached,insert=add,remove=cost-add,steps=total))
            if not table or table[-1]['options']!=options:table.append(dict(by=when,options=options))
        return table
    limits=[]
    def capacity_plans(records,capacity):
        out=[[] for _ in records]
        valid={i:r['total'] for i,r in enumerate(records) if r['total'] is not None}
        if not valid:return out
        floor=min(valid.values())
        goals={i:[] for i,v in valid.items() if v==floor}
        for i in goals:out[i].append(dict(insert=0,remove=0,path=[]))
        if len(goals)==len(records):return out
        keys=[set(r['installed']) for r in records]
        edges={i:[(j,len(keys[j]-k),len(k-keys[j])) for j in valid if j!=i]
               for i,k in enumerate(keys) if i not in goals}
        for add in range(capacity+1):
            for drop in range(capacity+1):
                routes=goals.copy()
                while True:
                    wave={}
                    for i,links in edges.items():
                        if i in routes:continue
                        for j,a,d in links:
                            if a<=add and d<=drop and j in routes:
                                wave[i]=[j]+routes[j]
                                break
                    if not wave:break
                    routes.update(wave)
                for i,path in routes.items():
                    if i in goals:continue
                    if any(x['remove']<=drop and len(x['path'])<=len(path) for x in out[i]):continue
                    out[i].append(dict(insert=add,remove=drop,path=path))
        return out
    bridge=[]
    def paths_to_optimum(rows):
        from collections import deque
        valid=[i for i,r in enumerate(rows) if r['total'] is not None]
        optimum=min((rows[i]['total'] for i in valid),default=None)
        ids=[set(r['installed']) for r in rows]
        def shortest(start,exchange):
            queue=deque([(start,[])])
            seen={start}
            while queue:
                i,path=queue.popleft()
                if optimum is not None and rows[i]['total']==optimum:return path
                for j in valid:
                    if j in seen:continue
                    a=len(ids[i]-ids[j])
                    b=len(ids[j]-ids[i])
                    if a+b==1 or (exchange and a==b==1):
                        seen.add(j)
                        queue.append((j,path+[j]))
            return None
        return [dict(single=shortest(i,False),exchange=shortest(i,True)) for i in range(len(rows))]
    edit=[]
    def frontier(rows):
        out=[]
        valid=[(set(r['installed']),r) for r in rows if r['total'] is not None]
        for start in rows:
            fixed=set(start['installed'])
            best={}
            for dest,r in valid:
                distance=len(fixed^dest)
                rank=(r['total'],len(fixed-dest),r['installed'])
                if distance not in best or rank<best[distance][0]:
                    best[distance]=rank,r
            steps=[]
            for distance,(_,r) in sorted(best.items()):
                if not steps or r['total']<steps[-1]['total']:
                    steps.append(dict(edits=distance,target=r['installed'],added=r['added'],total=r['total']))
            out.append(steps)
        return out
    retain=[]
    def installed_plans(options,threshold):
        infinity=float('inf')
        vectors={k:tuple(r['gap'] if r['worst']<=threshold else infinity for r in v[-1])
                 for k,v in options.items()}
        records=[]
        for fixed in sorted(vectors):
            row=vectors[fixed]
            best=(sum(row),0,())
            for partner,other in vectors.items():
                if partner==fixed:continue
                score=sum(map(min,row,other))
                best=min(best,(score,len(partner),partner))
            total,_,extra=best
            records.append(dict(installed=list(fixed),added=list(extra) if extra else None,
                                total=None if total==infinity else total))
        return records
    curve=[]
    pool=[]
    spare=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        def evaluate(key):
            slots=[]
            for j in range(len(menu)):
                changed=menu[:j]+[key]+menu[j+1:]
                cols=list(zip(*(scores[m] for m in changed)))
                counts=list(map(max,cols))
                losses=[t-c for t,c in zip(plan['counts'],counts)]
                slots.append(dict(worst=max(losses),gap=sum(losses),counts=counts,
                                  choices=[c.index(max(c)) for c in cols]))
            return (max(r['worst'] for r in slots),sum(r['gap'] for r in slots),len(key),key,slots)
        options={k:evaluate(k) for k in scores if len(k)<=cap and k not in menu}
        winner=min(options.values(),default=None)
        if not options:
            pool.append(None)
        else:
            peak=max(x['worst'] for x in swap[cap])
            dp={0:(0,0,())}
            for key in sorted(options):
                mask=sum(1<<j for j,r in enumerate(options[key][-1]) if r['worst']<=peak)
                for covered,(count,size,path) in list(dp.items()):
                    union=covered|mask
                    rank=count+1,size+len(key),path+(key,)
                    if union not in dp or rank<dp[union]:dp[union]=rank
            stock=dp[(1<<len(menu))-1][-1]
            assignments=[]
            for j in range(len(menu)):
                def cost(k):
                    v=options[k][-1][j]
                    return v['worst'],v['gap'],len(k),k
                chosen=min(stock,key=cost)
                assignments.append(dict(options[chosen][-1][j],replacement=list(chosen)))
            pool.append(dict(peak=peak,inventory=list(map(list,stock)),slots=assignments))
        steps=[]
        if options:
            representatives={}
            for k in sorted(options,key=lambda x:(len(x),x)):
                loss_vector=tuple(r['gap'] if r['worst']<=peak else float('inf') for r in options[k][-1])
                representatives.setdefault(loss_vector,k)
            floor=sum(map(min,zip(*representatives)))
            keys=sorted(representatives.values())
            for size in range(len(stock),len(menu)+1):
                best=None
                for group in combinations(keys,size):
                    routes=[]
                    for j in range(len(menu)):
                        valid=[(r['gap'],r['worst'],len(k),k) for k in group for r in [options[k][-1][j]] if r['worst']<=peak]
                        if not valid:break
                        routes.append(min(valid))
                    if len(routes)<len(menu):continue
                    item=sum(r[0] for r in routes),sum(map(len,group)),group,routes
                    if best is None or item<best:best=item
                if best is None:continue
                total,_,group,routes=best
                if not steps or total<steps[-1]['total']:
                    chosen=[dict(options[k][-1][j],replacement=list(k)) for j,(*_,k) in enumerate(routes)]
                    steps.append(dict(total=total,inventory=list(map(list,group)),slots=chosen))
                if total==floor:break
        curve.append(steps)
        retain.append(installed_plans(options,peak) if options else [])
        limits.append(capacity_plans(retain[-1],cap))
        blind.append(committed(limits[-1],cap))
        derate.append(deadline_table([paired_requirements(g) for g in limits[-1]],cap+1))
        deadline.append(deadline_table(limits[-1],cap))
        bridge.append(paths_to_optimum(retain[-1]))
        edit.append(frontier(retain[-1]))
        if winner is None:
            spare.append(None)
        else:
            worst,gap,_,key,slots=winner
            spare.append(dict(replacement=list(key),worst=worst,gap=gap,slots=slots))
    return dict(blind=blind,derate=derate,deadline=deadline,limits=limits,bridge=bridge,edit=edit,retain=retain,curve=curve,pool=pool,spare=spare,swap=swap,span=span,duo=duo,shared=shared,portfolios=portfolios,coverage=coverage,safeguards=safeguards,restorations=restorations,preparations=preparations,covers=covers,hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})




def previous_derate_request(data):
    key='charge_loss_fork_derate'
    if type(data) is not dict or key not in data:
        return previous_deadline_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_derate_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_derate_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_derate(sides,allowance,cap,limit)]


def fork_derate(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    portfolios=[]
    coverage=[]
    safeguards=[]
    restorations=[]
    preparations=[]
    covers=[]
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in range(2,len(costs)+1):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        all_candidates=candidates
        candidates=[v for v in candidates if v[2]<=3]
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in all_candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min((x for x in ranking if x[2]<=3),default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        qualifying=[]
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            if max(gaps)<=0:
                qualifying.append((size,ids,steps,profile))
            if size>3:
                continue
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        minimal=[]
        for _,members,_,_ in sorted(qualifying):
            if not any(set(prior)<=set(members) for prior in minimal):
                minimal.append(members)
        essential=[j for j in range(1,len(costs)+1) if minimal and all(j in row for row in minimal)]
        without=[next((row for row in minimal if j not in row),None) for j in range(1,len(costs)+1)]
        repairs=[]
        if minimal:
            for mask in range(1<<len(costs)):
                needs={tuple(j for j in row if mask & (1<<(j-1))) for row in minimal}
                length=min(map(len,needs))
                repairs.append([list(row) for row in sorted(needs) if len(row)==length])
        blockers=[]
        guarantees=[]
        if repairs:
            n=len(costs)
            subsets=[list(c) for size in range(n+1) for c in combinations(range(1,n+1),size)]
            for subset in subsets:
                mask=sum(1<<(i-1) for i in subset)
                if repairs[mask]!=[[]] and not any(set(b)<=set(subset) for b in blockers):
                    blockers.append(subset)
            for k in range(n+1):
                ties=[]
                for reserved in subsets:
                    if ties and len(reserved)>len(ties[0]):
                        break
                    if all(not set(reserved).isdisjoint(b) for b in blockers if len(b)<=k):
                        ties.append(reserved)
                guarantees.append(dict(limit=k,reservations=ties))
        profiles=[]
        fixed=[]
        rows_by_loss=[]
        if repairs:
            buckets=[[] for _ in range(n+1)]
            for mask in range(1<<n):
                buckets[mask.bit_count()].append(mask)
            by_mask=[[] for _ in repairs]
            ready=[not entry[0] for entry in repairs]
            for k,outages in enumerate(buckets):
                budgets=[]
                best=-1
                for size,group in enumerate(buckets):
                    winners=[]
                    for reserved in group:
                        score=sum(ready[d & ~reserved] for d in outages)
                        by_mask[reserved].append(score)
                        if score>best:
                            best=score
                            winners=[]
                        if score==best:
                            winners.append([i+1 for i in range(n) if reserved>>i&1])
                    if budgets and best==budgets[-1]['covered']:
                        budgets.append(budgets[-1])
                    else:
                        budgets.append(dict(covered=best,reservations=sorted(winners)))
                rows_by_loss.append(dict(affected=k,total=len(outages),budgets=budgets))
            for members in subsets:
                mask=sum(1<<(j-1) for j in members)
                profiles.append(dict(reserve=members,counts=by_mask[mask]))
            for cap in range(n+1):
                ranks=[(-sum(v['counts']),len(v['reserve']),v['reserve']) for v in profiles if len(v['reserve'])<=cap]
                neg,size,_=min(ranks)
                tied=[r for score,l,r in ranks if score==neg and l==size]
                informed=sum(row['budgets'][cap]['covered'] for row in rows_by_loss)
                fixed.append(dict(covered=-neg,informed=informed,gap=informed+neg,reservations=tied))
        portfolios.append(dict(low=lo,high=hi,profiles=profiles,budgets=fixed))
        coverage.append(dict(low=lo,high=hi,rows=rows_by_loss))
        safeguards.append(dict(low=lo,high=hi,blockers=blockers,plans=guarantees))
        restorations.append(dict(low=lo,high=hi,repairs=repairs))
        preparations.append(dict(low=lo,high=hi,sets=minimal,essential=essential,without=without))
        _,chosen,schedule,record=min(qualifying,default=(0,None,[],[]))
        covers.append(dict(low=lo,high=hi,shortlist=chosen,schedule=schedule,
                           profile=[dict(limit=v['limit'],worst=v['worst'],optimum=v['optimum'],
                                         margin=-v['regret'],witness=v['witness']) for v in record]))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    eligible=[]
    excluded=[]
    scores={}
    for item in portfolios:
        key=[item['low'],item['high']]
        if not item['profiles']:
            excluded.append(key)
            continue
        eligible.append(key)
        for profile in item['profiles']:
            scores.setdefault(tuple(profile['reserve']),[]).append(sum(profile['counts']))
    plans=[]
    if eligible:
        for cap in range(len(costs)+1):
            ranked=[(-sum(counts),len(ids),ids,counts) for ids,counts in scores.items() if len(ids)<=cap]
            best=min(ranked)[:2]
            winners=[dict(reserve=list(ids),counts=counts) for score,size,ids,counts in sorted(ranked)
                     if (score,size)==best]
            informed=sum(item['budgets'][cap]['covered'] for item in portfolios if item['profiles'])
            plans.append(dict(covered=-best[0],informed=informed,gap=informed+best[0],options=winners))
    shared=dict(eligible=eligible,excluded=excluded,total=len(eligible)*(1<<len(costs)),budgets=plans)
    duo=[]
    for cap,base in enumerate(plans):
        single=tuple(base['options'][0]['reserve'])
        best=(-base['covered'],1,len(single),(single,))
        if base['gap']:
            allowed=sorted(key for key in scores if len(key)<=cap)
            for x,y in combinations(allowed,2):
                amount=sum(map(max,scores[x],scores[y]))
                best=min(best,(-amount,2,len(x)+len(y),(x,y)))
        menu=best[-1]
        columns=list(zip(*(scores[r] for r in menu)))
        counts=[max(col) for col in columns]
        choices=[col.index(max(col)) for col in columns]
        duo.append(dict(menu=list(map(list,menu)),choices=choices,counts=counts,
                        covered=-best[0],gain=-best[0]-base['covered'],gap=base['informed']+best[0]))
    span=[]
    for cap in range(len(plans)):
        keys=sorted(k for k in scores if len(k)<=cap)
        target=list(map(max,zip(*(scores[k] for k in keys))))
        paths={0:(0,0,())}
        for key in keys:
            bits=sum(1<<i for i,t in enumerate(target) if scores[key][i]==t)
            for mask,(count,size,path) in list(paths.items()):
                if mask|bits==mask:continue
                rank=count+1,size+len(key),path+(key,)
                if mask|bits not in paths or rank<paths[mask|bits]:
                    paths[mask|bits]=rank
        menu=paths[(1<<len(target))-1][2]
        routes=[next(j for j,k in enumerate(menu) if scores[k][i]==t) for i,t in enumerate(target)]
        span.append(dict(menu=list(map(list,menu)),choices=routes,counts=target,covered=sum(target)))
    swap=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        repairs=[]
        for j,old in enumerate(menu):
            fixed=[max([scores[m][i] for m in menu if m!=old] or [0]) for i in range(len(eligible))]
            def rank(key):
                losses=[t-max(a,b) for t,a,b in zip(plan['counts'],fixed,scores[key])]
                return max(losses),sum(losses),len(key),key
            best=min((rank(k) for k in scores if len(k)<=cap and k not in menu),default=None)
            if best is None:
                repairs.append(None)
                continue
            worst,gap,_,key=best
            changed=menu[:j]+[key]+menu[j+1:]
            cols=list(zip(*(scores[m] for m in changed)))
            repairs.append(dict(replacement=list(key),worst=worst,gap=gap,counts=list(map(max,cols)),
                                choices=[c.index(max(c)) for c in cols]))
        swap.append(repairs)
    derate=[]
    def paired_requirements(group):
        requirements={}
        for left in group:
            for right in group:
                a,d=left['insert'],right['remove']
                key=max(a+int(a>0),right['insert']),max(d+int(d>0),left['remove'])
                longest=max(len(left['path']),len(right['path']))
                if key not in requirements or requirements[key]>longest:requirements[key]=longest
        return [dict(insert=a,remove=d,path=range(length)) for (a,d),length in requirements.items()]
    deadline=[]
    def deadline_table(groups,budget):
        times=sorted({len(p['path']) for group in groups for p in group})
        if not times:return []
        if times==[0]:
            return [dict(by=0,options=[dict(reached=len(groups),insert=0,remove=0,steps=0)])]
        table=[]
        for when in times:
            winners={}
            for add in range(budget+1):
                for drop in range(budget+1):
                    lengths=[]
                    for group in groups:
                        n=min((len(p['path']) for p in group if p['insert']<=add and p['remove']<=drop),default=None)
                        if n is not None and n<=when:lengths.append(n)
                    rank=(-len(lengths),sum(lengths),add)
                    cost=add+drop
                    if cost not in winners or rank<winners[cost]:winners[cost]=rank
            options=[]
            reached=0
            for cost,(neg,total,add) in sorted(winners.items()):
                if -neg>reached:
                    reached=-neg
                    options.append(dict(reached=reached,insert=add,remove=cost-add,steps=total))
            if not table or table[-1]['options']!=options:table.append(dict(by=when,options=options))
        return table
    limits=[]
    def capacity_plans(records,capacity):
        out=[[] for _ in records]
        valid={i:r['total'] for i,r in enumerate(records) if r['total'] is not None}
        if not valid:return out
        floor=min(valid.values())
        goals={i:[] for i,v in valid.items() if v==floor}
        for i in goals:out[i].append(dict(insert=0,remove=0,path=[]))
        if len(goals)==len(records):return out
        keys=[set(r['installed']) for r in records]
        edges={i:[(j,len(keys[j]-k),len(k-keys[j])) for j in valid if j!=i]
               for i,k in enumerate(keys) if i not in goals}
        for add in range(capacity+1):
            for drop in range(capacity+1):
                routes=goals.copy()
                while True:
                    wave={}
                    for i,links in edges.items():
                        if i in routes:continue
                        for j,a,d in links:
                            if a<=add and d<=drop and j in routes:
                                wave[i]=[j]+routes[j]
                                break
                    if not wave:break
                    routes.update(wave)
                for i,path in routes.items():
                    if i in goals:continue
                    if any(x['remove']<=drop and len(x['path'])<=len(path) for x in out[i]):continue
                    out[i].append(dict(insert=add,remove=drop,path=path))
        return out
    bridge=[]
    def paths_to_optimum(rows):
        from collections import deque
        valid=[i for i,r in enumerate(rows) if r['total'] is not None]
        optimum=min((rows[i]['total'] for i in valid),default=None)
        ids=[set(r['installed']) for r in rows]
        def shortest(start,exchange):
            queue=deque([(start,[])])
            seen={start}
            while queue:
                i,path=queue.popleft()
                if optimum is not None and rows[i]['total']==optimum:return path
                for j in valid:
                    if j in seen:continue
                    a=len(ids[i]-ids[j])
                    b=len(ids[j]-ids[i])
                    if a+b==1 or (exchange and a==b==1):
                        seen.add(j)
                        queue.append((j,path+[j]))
            return None
        return [dict(single=shortest(i,False),exchange=shortest(i,True)) for i in range(len(rows))]
    edit=[]
    def frontier(rows):
        out=[]
        valid=[(set(r['installed']),r) for r in rows if r['total'] is not None]
        for start in rows:
            fixed=set(start['installed'])
            best={}
            for dest,r in valid:
                distance=len(fixed^dest)
                rank=(r['total'],len(fixed-dest),r['installed'])
                if distance not in best or rank<best[distance][0]:
                    best[distance]=rank,r
            steps=[]
            for distance,(_,r) in sorted(best.items()):
                if not steps or r['total']<steps[-1]['total']:
                    steps.append(dict(edits=distance,target=r['installed'],added=r['added'],total=r['total']))
            out.append(steps)
        return out
    retain=[]
    def installed_plans(options,threshold):
        infinity=float('inf')
        vectors={k:tuple(r['gap'] if r['worst']<=threshold else infinity for r in v[-1])
                 for k,v in options.items()}
        records=[]
        for fixed in sorted(vectors):
            row=vectors[fixed]
            best=(sum(row),0,())
            for partner,other in vectors.items():
                if partner==fixed:continue
                score=sum(map(min,row,other))
                best=min(best,(score,len(partner),partner))
            total,_,extra=best
            records.append(dict(installed=list(fixed),added=list(extra) if extra else None,
                                total=None if total==infinity else total))
        return records
    curve=[]
    pool=[]
    spare=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        def evaluate(key):
            slots=[]
            for j in range(len(menu)):
                changed=menu[:j]+[key]+menu[j+1:]
                cols=list(zip(*(scores[m] for m in changed)))
                counts=list(map(max,cols))
                losses=[t-c for t,c in zip(plan['counts'],counts)]
                slots.append(dict(worst=max(losses),gap=sum(losses),counts=counts,
                                  choices=[c.index(max(c)) for c in cols]))
            return (max(r['worst'] for r in slots),sum(r['gap'] for r in slots),len(key),key,slots)
        options={k:evaluate(k) for k in scores if len(k)<=cap and k not in menu}
        winner=min(options.values(),default=None)
        if not options:
            pool.append(None)
        else:
            peak=max(x['worst'] for x in swap[cap])
            dp={0:(0,0,())}
            for key in sorted(options):
                mask=sum(1<<j for j,r in enumerate(options[key][-1]) if r['worst']<=peak)
                for covered,(count,size,path) in list(dp.items()):
                    union=covered|mask
                    rank=count+1,size+len(key),path+(key,)
                    if union not in dp or rank<dp[union]:dp[union]=rank
            stock=dp[(1<<len(menu))-1][-1]
            assignments=[]
            for j in range(len(menu)):
                def cost(k):
                    v=options[k][-1][j]
                    return v['worst'],v['gap'],len(k),k
                chosen=min(stock,key=cost)
                assignments.append(dict(options[chosen][-1][j],replacement=list(chosen)))
            pool.append(dict(peak=peak,inventory=list(map(list,stock)),slots=assignments))
        steps=[]
        if options:
            representatives={}
            for k in sorted(options,key=lambda x:(len(x),x)):
                loss_vector=tuple(r['gap'] if r['worst']<=peak else float('inf') for r in options[k][-1])
                representatives.setdefault(loss_vector,k)
            floor=sum(map(min,zip(*representatives)))
            keys=sorted(representatives.values())
            for size in range(len(stock),len(menu)+1):
                best=None
                for group in combinations(keys,size):
                    routes=[]
                    for j in range(len(menu)):
                        valid=[(r['gap'],r['worst'],len(k),k) for k in group for r in [options[k][-1][j]] if r['worst']<=peak]
                        if not valid:break
                        routes.append(min(valid))
                    if len(routes)<len(menu):continue
                    item=sum(r[0] for r in routes),sum(map(len,group)),group,routes
                    if best is None or item<best:best=item
                if best is None:continue
                total,_,group,routes=best
                if not steps or total<steps[-1]['total']:
                    chosen=[dict(options[k][-1][j],replacement=list(k)) for j,(*_,k) in enumerate(routes)]
                    steps.append(dict(total=total,inventory=list(map(list,group)),slots=chosen))
                if total==floor:break
        curve.append(steps)
        retain.append(installed_plans(options,peak) if options else [])
        limits.append(capacity_plans(retain[-1],cap))
        derate.append(deadline_table([paired_requirements(g) for g in limits[-1]],cap+1))
        deadline.append(deadline_table(limits[-1],cap))
        bridge.append(paths_to_optimum(retain[-1]))
        edit.append(frontier(retain[-1]))
        if winner is None:
            spare.append(None)
        else:
            worst,gap,_,key,slots=winner
            spare.append(dict(replacement=list(key),worst=worst,gap=gap,slots=slots))
    return dict(derate=derate,deadline=deadline,limits=limits,bridge=bridge,edit=edit,retain=retain,curve=curve,pool=pool,spare=spare,swap=swap,span=span,duo=duo,shared=shared,portfolios=portfolios,coverage=coverage,safeguards=safeguards,restorations=restorations,preparations=preparations,covers=covers,hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})




def previous_deadline_request(data):
    key='charge_loss_fork_deadline'
    if type(data) is not dict or key not in data:
        return previous_limits_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_deadline_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_deadline_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_deadline(sides,allowance,cap,limit)]


def fork_deadline(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    portfolios=[]
    coverage=[]
    safeguards=[]
    restorations=[]
    preparations=[]
    covers=[]
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in range(2,len(costs)+1):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        all_candidates=candidates
        candidates=[v for v in candidates if v[2]<=3]
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in all_candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min((x for x in ranking if x[2]<=3),default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        qualifying=[]
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            if max(gaps)<=0:
                qualifying.append((size,ids,steps,profile))
            if size>3:
                continue
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        minimal=[]
        for _,members,_,_ in sorted(qualifying):
            if not any(set(prior)<=set(members) for prior in minimal):
                minimal.append(members)
        essential=[j for j in range(1,len(costs)+1) if minimal and all(j in row for row in minimal)]
        without=[next((row for row in minimal if j not in row),None) for j in range(1,len(costs)+1)]
        repairs=[]
        if minimal:
            for mask in range(1<<len(costs)):
                needs={tuple(j for j in row if mask & (1<<(j-1))) for row in minimal}
                length=min(map(len,needs))
                repairs.append([list(row) for row in sorted(needs) if len(row)==length])
        blockers=[]
        guarantees=[]
        if repairs:
            n=len(costs)
            subsets=[list(c) for size in range(n+1) for c in combinations(range(1,n+1),size)]
            for subset in subsets:
                mask=sum(1<<(i-1) for i in subset)
                if repairs[mask]!=[[]] and not any(set(b)<=set(subset) for b in blockers):
                    blockers.append(subset)
            for k in range(n+1):
                ties=[]
                for reserved in subsets:
                    if ties and len(reserved)>len(ties[0]):
                        break
                    if all(not set(reserved).isdisjoint(b) for b in blockers if len(b)<=k):
                        ties.append(reserved)
                guarantees.append(dict(limit=k,reservations=ties))
        profiles=[]
        fixed=[]
        rows_by_loss=[]
        if repairs:
            buckets=[[] for _ in range(n+1)]
            for mask in range(1<<n):
                buckets[mask.bit_count()].append(mask)
            by_mask=[[] for _ in repairs]
            ready=[not entry[0] for entry in repairs]
            for k,outages in enumerate(buckets):
                budgets=[]
                best=-1
                for size,group in enumerate(buckets):
                    winners=[]
                    for reserved in group:
                        score=sum(ready[d & ~reserved] for d in outages)
                        by_mask[reserved].append(score)
                        if score>best:
                            best=score
                            winners=[]
                        if score==best:
                            winners.append([i+1 for i in range(n) if reserved>>i&1])
                    if budgets and best==budgets[-1]['covered']:
                        budgets.append(budgets[-1])
                    else:
                        budgets.append(dict(covered=best,reservations=sorted(winners)))
                rows_by_loss.append(dict(affected=k,total=len(outages),budgets=budgets))
            for members in subsets:
                mask=sum(1<<(j-1) for j in members)
                profiles.append(dict(reserve=members,counts=by_mask[mask]))
            for cap in range(n+1):
                ranks=[(-sum(v['counts']),len(v['reserve']),v['reserve']) for v in profiles if len(v['reserve'])<=cap]
                neg,size,_=min(ranks)
                tied=[r for score,l,r in ranks if score==neg and l==size]
                informed=sum(row['budgets'][cap]['covered'] for row in rows_by_loss)
                fixed.append(dict(covered=-neg,informed=informed,gap=informed+neg,reservations=tied))
        portfolios.append(dict(low=lo,high=hi,profiles=profiles,budgets=fixed))
        coverage.append(dict(low=lo,high=hi,rows=rows_by_loss))
        safeguards.append(dict(low=lo,high=hi,blockers=blockers,plans=guarantees))
        restorations.append(dict(low=lo,high=hi,repairs=repairs))
        preparations.append(dict(low=lo,high=hi,sets=minimal,essential=essential,without=without))
        _,chosen,schedule,record=min(qualifying,default=(0,None,[],[]))
        covers.append(dict(low=lo,high=hi,shortlist=chosen,schedule=schedule,
                           profile=[dict(limit=v['limit'],worst=v['worst'],optimum=v['optimum'],
                                         margin=-v['regret'],witness=v['witness']) for v in record]))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    eligible=[]
    excluded=[]
    scores={}
    for item in portfolios:
        key=[item['low'],item['high']]
        if not item['profiles']:
            excluded.append(key)
            continue
        eligible.append(key)
        for profile in item['profiles']:
            scores.setdefault(tuple(profile['reserve']),[]).append(sum(profile['counts']))
    plans=[]
    if eligible:
        for cap in range(len(costs)+1):
            ranked=[(-sum(counts),len(ids),ids,counts) for ids,counts in scores.items() if len(ids)<=cap]
            best=min(ranked)[:2]
            winners=[dict(reserve=list(ids),counts=counts) for score,size,ids,counts in sorted(ranked)
                     if (score,size)==best]
            informed=sum(item['budgets'][cap]['covered'] for item in portfolios if item['profiles'])
            plans.append(dict(covered=-best[0],informed=informed,gap=informed+best[0],options=winners))
    shared=dict(eligible=eligible,excluded=excluded,total=len(eligible)*(1<<len(costs)),budgets=plans)
    duo=[]
    for cap,base in enumerate(plans):
        single=tuple(base['options'][0]['reserve'])
        best=(-base['covered'],1,len(single),(single,))
        if base['gap']:
            allowed=sorted(key for key in scores if len(key)<=cap)
            for x,y in combinations(allowed,2):
                amount=sum(map(max,scores[x],scores[y]))
                best=min(best,(-amount,2,len(x)+len(y),(x,y)))
        menu=best[-1]
        columns=list(zip(*(scores[r] for r in menu)))
        counts=[max(col) for col in columns]
        choices=[col.index(max(col)) for col in columns]
        duo.append(dict(menu=list(map(list,menu)),choices=choices,counts=counts,
                        covered=-best[0],gain=-best[0]-base['covered'],gap=base['informed']+best[0]))
    span=[]
    for cap in range(len(plans)):
        keys=sorted(k for k in scores if len(k)<=cap)
        target=list(map(max,zip(*(scores[k] for k in keys))))
        paths={0:(0,0,())}
        for key in keys:
            bits=sum(1<<i for i,t in enumerate(target) if scores[key][i]==t)
            for mask,(count,size,path) in list(paths.items()):
                if mask|bits==mask:continue
                rank=count+1,size+len(key),path+(key,)
                if mask|bits not in paths or rank<paths[mask|bits]:
                    paths[mask|bits]=rank
        menu=paths[(1<<len(target))-1][2]
        routes=[next(j for j,k in enumerate(menu) if scores[k][i]==t) for i,t in enumerate(target)]
        span.append(dict(menu=list(map(list,menu)),choices=routes,counts=target,covered=sum(target)))
    swap=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        repairs=[]
        for j,old in enumerate(menu):
            fixed=[max([scores[m][i] for m in menu if m!=old] or [0]) for i in range(len(eligible))]
            def rank(key):
                losses=[t-max(a,b) for t,a,b in zip(plan['counts'],fixed,scores[key])]
                return max(losses),sum(losses),len(key),key
            best=min((rank(k) for k in scores if len(k)<=cap and k not in menu),default=None)
            if best is None:
                repairs.append(None)
                continue
            worst,gap,_,key=best
            changed=menu[:j]+[key]+menu[j+1:]
            cols=list(zip(*(scores[m] for m in changed)))
            repairs.append(dict(replacement=list(key),worst=worst,gap=gap,counts=list(map(max,cols)),
                                choices=[c.index(max(c)) for c in cols]))
        swap.append(repairs)
    deadline=[]
    def deadline_table(groups,budget):
        times=sorted({len(p['path']) for group in groups for p in group})
        if not times:return []
        if times==[0]:
            return [dict(by=0,options=[dict(reached=len(groups),insert=0,remove=0,steps=0)])]
        table=[]
        for when in times:
            winners={}
            for add in range(budget+1):
                for drop in range(budget+1):
                    lengths=[]
                    for group in groups:
                        n=min((len(p['path']) for p in group if p['insert']<=add and p['remove']<=drop),default=None)
                        if n is not None and n<=when:lengths.append(n)
                    rank=(-len(lengths),sum(lengths),add)
                    cost=add+drop
                    if cost not in winners or rank<winners[cost]:winners[cost]=rank
            options=[]
            reached=0
            for cost,(neg,total,add) in sorted(winners.items()):
                if -neg>reached:
                    reached=-neg
                    options.append(dict(reached=reached,insert=add,remove=cost-add,steps=total))
            if not table or table[-1]['options']!=options:table.append(dict(by=when,options=options))
        return table
    limits=[]
    def capacity_plans(records,capacity):
        out=[[] for _ in records]
        valid={i:r['total'] for i,r in enumerate(records) if r['total'] is not None}
        if not valid:return out
        floor=min(valid.values())
        goals={i:[] for i,v in valid.items() if v==floor}
        for i in goals:out[i].append(dict(insert=0,remove=0,path=[]))
        if len(goals)==len(records):return out
        keys=[set(r['installed']) for r in records]
        edges={i:[(j,len(keys[j]-k),len(k-keys[j])) for j in valid if j!=i]
               for i,k in enumerate(keys) if i not in goals}
        for add in range(capacity+1):
            for drop in range(capacity+1):
                routes=goals.copy()
                while True:
                    wave={}
                    for i,links in edges.items():
                        if i in routes:continue
                        for j,a,d in links:
                            if a<=add and d<=drop and j in routes:
                                wave[i]=[j]+routes[j]
                                break
                    if not wave:break
                    routes.update(wave)
                for i,path in routes.items():
                    if i in goals:continue
                    if any(x['remove']<=drop and len(x['path'])<=len(path) for x in out[i]):continue
                    out[i].append(dict(insert=add,remove=drop,path=path))
        return out
    bridge=[]
    def paths_to_optimum(rows):
        from collections import deque
        valid=[i for i,r in enumerate(rows) if r['total'] is not None]
        optimum=min((rows[i]['total'] for i in valid),default=None)
        ids=[set(r['installed']) for r in rows]
        def shortest(start,exchange):
            queue=deque([(start,[])])
            seen={start}
            while queue:
                i,path=queue.popleft()
                if optimum is not None and rows[i]['total']==optimum:return path
                for j in valid:
                    if j in seen:continue
                    a=len(ids[i]-ids[j])
                    b=len(ids[j]-ids[i])
                    if a+b==1 or (exchange and a==b==1):
                        seen.add(j)
                        queue.append((j,path+[j]))
            return None
        return [dict(single=shortest(i,False),exchange=shortest(i,True)) for i in range(len(rows))]
    edit=[]
    def frontier(rows):
        out=[]
        valid=[(set(r['installed']),r) for r in rows if r['total'] is not None]
        for start in rows:
            fixed=set(start['installed'])
            best={}
            for dest,r in valid:
                distance=len(fixed^dest)
                rank=(r['total'],len(fixed-dest),r['installed'])
                if distance not in best or rank<best[distance][0]:
                    best[distance]=rank,r
            steps=[]
            for distance,(_,r) in sorted(best.items()):
                if not steps or r['total']<steps[-1]['total']:
                    steps.append(dict(edits=distance,target=r['installed'],added=r['added'],total=r['total']))
            out.append(steps)
        return out
    retain=[]
    def installed_plans(options,threshold):
        infinity=float('inf')
        vectors={k:tuple(r['gap'] if r['worst']<=threshold else infinity for r in v[-1])
                 for k,v in options.items()}
        records=[]
        for fixed in sorted(vectors):
            row=vectors[fixed]
            best=(sum(row),0,())
            for partner,other in vectors.items():
                if partner==fixed:continue
                score=sum(map(min,row,other))
                best=min(best,(score,len(partner),partner))
            total,_,extra=best
            records.append(dict(installed=list(fixed),added=list(extra) if extra else None,
                                total=None if total==infinity else total))
        return records
    curve=[]
    pool=[]
    spare=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        def evaluate(key):
            slots=[]
            for j in range(len(menu)):
                changed=menu[:j]+[key]+menu[j+1:]
                cols=list(zip(*(scores[m] for m in changed)))
                counts=list(map(max,cols))
                losses=[t-c for t,c in zip(plan['counts'],counts)]
                slots.append(dict(worst=max(losses),gap=sum(losses),counts=counts,
                                  choices=[c.index(max(c)) for c in cols]))
            return (max(r['worst'] for r in slots),sum(r['gap'] for r in slots),len(key),key,slots)
        options={k:evaluate(k) for k in scores if len(k)<=cap and k not in menu}
        winner=min(options.values(),default=None)
        if not options:
            pool.append(None)
        else:
            peak=max(x['worst'] for x in swap[cap])
            dp={0:(0,0,())}
            for key in sorted(options):
                mask=sum(1<<j for j,r in enumerate(options[key][-1]) if r['worst']<=peak)
                for covered,(count,size,path) in list(dp.items()):
                    union=covered|mask
                    rank=count+1,size+len(key),path+(key,)
                    if union not in dp or rank<dp[union]:dp[union]=rank
            stock=dp[(1<<len(menu))-1][-1]
            assignments=[]
            for j in range(len(menu)):
                def cost(k):
                    v=options[k][-1][j]
                    return v['worst'],v['gap'],len(k),k
                chosen=min(stock,key=cost)
                assignments.append(dict(options[chosen][-1][j],replacement=list(chosen)))
            pool.append(dict(peak=peak,inventory=list(map(list,stock)),slots=assignments))
        steps=[]
        if options:
            representatives={}
            for k in sorted(options,key=lambda x:(len(x),x)):
                loss_vector=tuple(r['gap'] if r['worst']<=peak else float('inf') for r in options[k][-1])
                representatives.setdefault(loss_vector,k)
            floor=sum(map(min,zip(*representatives)))
            keys=sorted(representatives.values())
            for size in range(len(stock),len(menu)+1):
                best=None
                for group in combinations(keys,size):
                    routes=[]
                    for j in range(len(menu)):
                        valid=[(r['gap'],r['worst'],len(k),k) for k in group for r in [options[k][-1][j]] if r['worst']<=peak]
                        if not valid:break
                        routes.append(min(valid))
                    if len(routes)<len(menu):continue
                    item=sum(r[0] for r in routes),sum(map(len,group)),group,routes
                    if best is None or item<best:best=item
                if best is None:continue
                total,_,group,routes=best
                if not steps or total<steps[-1]['total']:
                    chosen=[dict(options[k][-1][j],replacement=list(k)) for j,(*_,k) in enumerate(routes)]
                    steps.append(dict(total=total,inventory=list(map(list,group)),slots=chosen))
                if total==floor:break
        curve.append(steps)
        retain.append(installed_plans(options,peak) if options else [])
        limits.append(capacity_plans(retain[-1],cap))
        deadline.append(deadline_table(limits[-1],cap))
        bridge.append(paths_to_optimum(retain[-1]))
        edit.append(frontier(retain[-1]))
        if winner is None:
            spare.append(None)
        else:
            worst,gap,_,key,slots=winner
            spare.append(dict(replacement=list(key),worst=worst,gap=gap,slots=slots))
    return dict(deadline=deadline,limits=limits,bridge=bridge,edit=edit,retain=retain,curve=curve,pool=pool,spare=spare,swap=swap,span=span,duo=duo,shared=shared,portfolios=portfolios,coverage=coverage,safeguards=safeguards,restorations=restorations,preparations=preparations,covers=covers,hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})




def previous_limits_request(data):
    key='charge_loss_fork_limits'
    if type(data) is not dict or key not in data:
        return previous_bridge_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_limits_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_limits_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_limits(sides,allowance,cap,limit)]


def fork_limits(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    portfolios=[]
    coverage=[]
    safeguards=[]
    restorations=[]
    preparations=[]
    covers=[]
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in range(2,len(costs)+1):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        all_candidates=candidates
        candidates=[v for v in candidates if v[2]<=3]
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in all_candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min((x for x in ranking if x[2]<=3),default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        qualifying=[]
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            if max(gaps)<=0:
                qualifying.append((size,ids,steps,profile))
            if size>3:
                continue
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        minimal=[]
        for _,members,_,_ in sorted(qualifying):
            if not any(set(prior)<=set(members) for prior in minimal):
                minimal.append(members)
        essential=[j for j in range(1,len(costs)+1) if minimal and all(j in row for row in minimal)]
        without=[next((row for row in minimal if j not in row),None) for j in range(1,len(costs)+1)]
        repairs=[]
        if minimal:
            for mask in range(1<<len(costs)):
                needs={tuple(j for j in row if mask & (1<<(j-1))) for row in minimal}
                length=min(map(len,needs))
                repairs.append([list(row) for row in sorted(needs) if len(row)==length])
        blockers=[]
        guarantees=[]
        if repairs:
            n=len(costs)
            subsets=[list(c) for size in range(n+1) for c in combinations(range(1,n+1),size)]
            for subset in subsets:
                mask=sum(1<<(i-1) for i in subset)
                if repairs[mask]!=[[]] and not any(set(b)<=set(subset) for b in blockers):
                    blockers.append(subset)
            for k in range(n+1):
                ties=[]
                for reserved in subsets:
                    if ties and len(reserved)>len(ties[0]):
                        break
                    if all(not set(reserved).isdisjoint(b) for b in blockers if len(b)<=k):
                        ties.append(reserved)
                guarantees.append(dict(limit=k,reservations=ties))
        profiles=[]
        fixed=[]
        rows_by_loss=[]
        if repairs:
            buckets=[[] for _ in range(n+1)]
            for mask in range(1<<n):
                buckets[mask.bit_count()].append(mask)
            by_mask=[[] for _ in repairs]
            ready=[not entry[0] for entry in repairs]
            for k,outages in enumerate(buckets):
                budgets=[]
                best=-1
                for size,group in enumerate(buckets):
                    winners=[]
                    for reserved in group:
                        score=sum(ready[d & ~reserved] for d in outages)
                        by_mask[reserved].append(score)
                        if score>best:
                            best=score
                            winners=[]
                        if score==best:
                            winners.append([i+1 for i in range(n) if reserved>>i&1])
                    if budgets and best==budgets[-1]['covered']:
                        budgets.append(budgets[-1])
                    else:
                        budgets.append(dict(covered=best,reservations=sorted(winners)))
                rows_by_loss.append(dict(affected=k,total=len(outages),budgets=budgets))
            for members in subsets:
                mask=sum(1<<(j-1) for j in members)
                profiles.append(dict(reserve=members,counts=by_mask[mask]))
            for cap in range(n+1):
                ranks=[(-sum(v['counts']),len(v['reserve']),v['reserve']) for v in profiles if len(v['reserve'])<=cap]
                neg,size,_=min(ranks)
                tied=[r for score,l,r in ranks if score==neg and l==size]
                informed=sum(row['budgets'][cap]['covered'] for row in rows_by_loss)
                fixed.append(dict(covered=-neg,informed=informed,gap=informed+neg,reservations=tied))
        portfolios.append(dict(low=lo,high=hi,profiles=profiles,budgets=fixed))
        coverage.append(dict(low=lo,high=hi,rows=rows_by_loss))
        safeguards.append(dict(low=lo,high=hi,blockers=blockers,plans=guarantees))
        restorations.append(dict(low=lo,high=hi,repairs=repairs))
        preparations.append(dict(low=lo,high=hi,sets=minimal,essential=essential,without=without))
        _,chosen,schedule,record=min(qualifying,default=(0,None,[],[]))
        covers.append(dict(low=lo,high=hi,shortlist=chosen,schedule=schedule,
                           profile=[dict(limit=v['limit'],worst=v['worst'],optimum=v['optimum'],
                                         margin=-v['regret'],witness=v['witness']) for v in record]))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    eligible=[]
    excluded=[]
    scores={}
    for item in portfolios:
        key=[item['low'],item['high']]
        if not item['profiles']:
            excluded.append(key)
            continue
        eligible.append(key)
        for profile in item['profiles']:
            scores.setdefault(tuple(profile['reserve']),[]).append(sum(profile['counts']))
    plans=[]
    if eligible:
        for cap in range(len(costs)+1):
            ranked=[(-sum(counts),len(ids),ids,counts) for ids,counts in scores.items() if len(ids)<=cap]
            best=min(ranked)[:2]
            winners=[dict(reserve=list(ids),counts=counts) for score,size,ids,counts in sorted(ranked)
                     if (score,size)==best]
            informed=sum(item['budgets'][cap]['covered'] for item in portfolios if item['profiles'])
            plans.append(dict(covered=-best[0],informed=informed,gap=informed+best[0],options=winners))
    shared=dict(eligible=eligible,excluded=excluded,total=len(eligible)*(1<<len(costs)),budgets=plans)
    duo=[]
    for cap,base in enumerate(plans):
        single=tuple(base['options'][0]['reserve'])
        best=(-base['covered'],1,len(single),(single,))
        if base['gap']:
            allowed=sorted(key for key in scores if len(key)<=cap)
            for x,y in combinations(allowed,2):
                amount=sum(map(max,scores[x],scores[y]))
                best=min(best,(-amount,2,len(x)+len(y),(x,y)))
        menu=best[-1]
        columns=list(zip(*(scores[r] for r in menu)))
        counts=[max(col) for col in columns]
        choices=[col.index(max(col)) for col in columns]
        duo.append(dict(menu=list(map(list,menu)),choices=choices,counts=counts,
                        covered=-best[0],gain=-best[0]-base['covered'],gap=base['informed']+best[0]))
    span=[]
    for cap in range(len(plans)):
        keys=sorted(k for k in scores if len(k)<=cap)
        target=list(map(max,zip(*(scores[k] for k in keys))))
        paths={0:(0,0,())}
        for key in keys:
            bits=sum(1<<i for i,t in enumerate(target) if scores[key][i]==t)
            for mask,(count,size,path) in list(paths.items()):
                if mask|bits==mask:continue
                rank=count+1,size+len(key),path+(key,)
                if mask|bits not in paths or rank<paths[mask|bits]:
                    paths[mask|bits]=rank
        menu=paths[(1<<len(target))-1][2]
        routes=[next(j for j,k in enumerate(menu) if scores[k][i]==t) for i,t in enumerate(target)]
        span.append(dict(menu=list(map(list,menu)),choices=routes,counts=target,covered=sum(target)))
    swap=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        repairs=[]
        for j,old in enumerate(menu):
            fixed=[max([scores[m][i] for m in menu if m!=old] or [0]) for i in range(len(eligible))]
            def rank(key):
                losses=[t-max(a,b) for t,a,b in zip(plan['counts'],fixed,scores[key])]
                return max(losses),sum(losses),len(key),key
            best=min((rank(k) for k in scores if len(k)<=cap and k not in menu),default=None)
            if best is None:
                repairs.append(None)
                continue
            worst,gap,_,key=best
            changed=menu[:j]+[key]+menu[j+1:]
            cols=list(zip(*(scores[m] for m in changed)))
            repairs.append(dict(replacement=list(key),worst=worst,gap=gap,counts=list(map(max,cols)),
                                choices=[c.index(max(c)) for c in cols]))
        swap.append(repairs)
    limits=[]
    def capacity_plans(records,capacity):
        out=[[] for _ in records]
        valid={i:r['total'] for i,r in enumerate(records) if r['total'] is not None}
        if not valid:return out
        floor=min(valid.values())
        goals={i:[] for i,v in valid.items() if v==floor}
        for i in goals:out[i].append(dict(insert=0,remove=0,path=[]))
        if len(goals)==len(records):return out
        keys=[set(r['installed']) for r in records]
        edges={i:[(j,len(keys[j]-k),len(k-keys[j])) for j in valid if j!=i]
               for i,k in enumerate(keys) if i not in goals}
        for add in range(capacity+1):
            for drop in range(capacity+1):
                routes=goals.copy()
                while True:
                    wave={}
                    for i,links in edges.items():
                        if i in routes:continue
                        for j,a,d in links:
                            if a<=add and d<=drop and j in routes:
                                wave[i]=[j]+routes[j]
                                break
                    if not wave:break
                    routes.update(wave)
                for i,path in routes.items():
                    if i in goals:continue
                    if any(x['remove']<=drop and len(x['path'])<=len(path) for x in out[i]):continue
                    out[i].append(dict(insert=add,remove=drop,path=path))
        return out
    bridge=[]
    def paths_to_optimum(rows):
        from collections import deque
        valid=[i for i,r in enumerate(rows) if r['total'] is not None]
        optimum=min((rows[i]['total'] for i in valid),default=None)
        ids=[set(r['installed']) for r in rows]
        def shortest(start,exchange):
            queue=deque([(start,[])])
            seen={start}
            while queue:
                i,path=queue.popleft()
                if optimum is not None and rows[i]['total']==optimum:return path
                for j in valid:
                    if j in seen:continue
                    a=len(ids[i]-ids[j])
                    b=len(ids[j]-ids[i])
                    if a+b==1 or (exchange and a==b==1):
                        seen.add(j)
                        queue.append((j,path+[j]))
            return None
        return [dict(single=shortest(i,False),exchange=shortest(i,True)) for i in range(len(rows))]
    edit=[]
    def frontier(rows):
        out=[]
        valid=[(set(r['installed']),r) for r in rows if r['total'] is not None]
        for start in rows:
            fixed=set(start['installed'])
            best={}
            for dest,r in valid:
                distance=len(fixed^dest)
                rank=(r['total'],len(fixed-dest),r['installed'])
                if distance not in best or rank<best[distance][0]:
                    best[distance]=rank,r
            steps=[]
            for distance,(_,r) in sorted(best.items()):
                if not steps or r['total']<steps[-1]['total']:
                    steps.append(dict(edits=distance,target=r['installed'],added=r['added'],total=r['total']))
            out.append(steps)
        return out
    retain=[]
    def installed_plans(options,threshold):
        infinity=float('inf')
        vectors={k:tuple(r['gap'] if r['worst']<=threshold else infinity for r in v[-1])
                 for k,v in options.items()}
        records=[]
        for fixed in sorted(vectors):
            row=vectors[fixed]
            best=(sum(row),0,())
            for partner,other in vectors.items():
                if partner==fixed:continue
                score=sum(map(min,row,other))
                best=min(best,(score,len(partner),partner))
            total,_,extra=best
            records.append(dict(installed=list(fixed),added=list(extra) if extra else None,
                                total=None if total==infinity else total))
        return records
    curve=[]
    pool=[]
    spare=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        def evaluate(key):
            slots=[]
            for j in range(len(menu)):
                changed=menu[:j]+[key]+menu[j+1:]
                cols=list(zip(*(scores[m] for m in changed)))
                counts=list(map(max,cols))
                losses=[t-c for t,c in zip(plan['counts'],counts)]
                slots.append(dict(worst=max(losses),gap=sum(losses),counts=counts,
                                  choices=[c.index(max(c)) for c in cols]))
            return (max(r['worst'] for r in slots),sum(r['gap'] for r in slots),len(key),key,slots)
        options={k:evaluate(k) for k in scores if len(k)<=cap and k not in menu}
        winner=min(options.values(),default=None)
        if not options:
            pool.append(None)
        else:
            peak=max(x['worst'] for x in swap[cap])
            dp={0:(0,0,())}
            for key in sorted(options):
                mask=sum(1<<j for j,r in enumerate(options[key][-1]) if r['worst']<=peak)
                for covered,(count,size,path) in list(dp.items()):
                    union=covered|mask
                    rank=count+1,size+len(key),path+(key,)
                    if union not in dp or rank<dp[union]:dp[union]=rank
            stock=dp[(1<<len(menu))-1][-1]
            assignments=[]
            for j in range(len(menu)):
                def cost(k):
                    v=options[k][-1][j]
                    return v['worst'],v['gap'],len(k),k
                chosen=min(stock,key=cost)
                assignments.append(dict(options[chosen][-1][j],replacement=list(chosen)))
            pool.append(dict(peak=peak,inventory=list(map(list,stock)),slots=assignments))
        steps=[]
        if options:
            representatives={}
            for k in sorted(options,key=lambda x:(len(x),x)):
                loss_vector=tuple(r['gap'] if r['worst']<=peak else float('inf') for r in options[k][-1])
                representatives.setdefault(loss_vector,k)
            floor=sum(map(min,zip(*representatives)))
            keys=sorted(representatives.values())
            for size in range(len(stock),len(menu)+1):
                best=None
                for group in combinations(keys,size):
                    routes=[]
                    for j in range(len(menu)):
                        valid=[(r['gap'],r['worst'],len(k),k) for k in group for r in [options[k][-1][j]] if r['worst']<=peak]
                        if not valid:break
                        routes.append(min(valid))
                    if len(routes)<len(menu):continue
                    item=sum(r[0] for r in routes),sum(map(len,group)),group,routes
                    if best is None or item<best:best=item
                if best is None:continue
                total,_,group,routes=best
                if not steps or total<steps[-1]['total']:
                    chosen=[dict(options[k][-1][j],replacement=list(k)) for j,(*_,k) in enumerate(routes)]
                    steps.append(dict(total=total,inventory=list(map(list,group)),slots=chosen))
                if total==floor:break
        curve.append(steps)
        retain.append(installed_plans(options,peak) if options else [])
        limits.append(capacity_plans(retain[-1],cap))
        bridge.append(paths_to_optimum(retain[-1]))
        edit.append(frontier(retain[-1]))
        if winner is None:
            spare.append(None)
        else:
            worst,gap,_,key,slots=winner
            spare.append(dict(replacement=list(key),worst=worst,gap=gap,slots=slots))
    return dict(limits=limits,bridge=bridge,edit=edit,retain=retain,curve=curve,pool=pool,spare=spare,swap=swap,span=span,duo=duo,shared=shared,portfolios=portfolios,coverage=coverage,safeguards=safeguards,restorations=restorations,preparations=preparations,covers=covers,hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})




def previous_bridge_request(data):
    key='charge_loss_fork_bridge'
    if type(data) is not dict or key not in data:
        return previous_edit_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_bridge_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_bridge_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_bridge(sides,allowance,cap,limit)]


def fork_bridge(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    portfolios=[]
    coverage=[]
    safeguards=[]
    restorations=[]
    preparations=[]
    covers=[]
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in range(2,len(costs)+1):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        all_candidates=candidates
        candidates=[v for v in candidates if v[2]<=3]
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in all_candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min((x for x in ranking if x[2]<=3),default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        qualifying=[]
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            if max(gaps)<=0:
                qualifying.append((size,ids,steps,profile))
            if size>3:
                continue
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        minimal=[]
        for _,members,_,_ in sorted(qualifying):
            if not any(set(prior)<=set(members) for prior in minimal):
                minimal.append(members)
        essential=[j for j in range(1,len(costs)+1) if minimal and all(j in row for row in minimal)]
        without=[next((row for row in minimal if j not in row),None) for j in range(1,len(costs)+1)]
        repairs=[]
        if minimal:
            for mask in range(1<<len(costs)):
                needs={tuple(j for j in row if mask & (1<<(j-1))) for row in minimal}
                length=min(map(len,needs))
                repairs.append([list(row) for row in sorted(needs) if len(row)==length])
        blockers=[]
        guarantees=[]
        if repairs:
            n=len(costs)
            subsets=[list(c) for size in range(n+1) for c in combinations(range(1,n+1),size)]
            for subset in subsets:
                mask=sum(1<<(i-1) for i in subset)
                if repairs[mask]!=[[]] and not any(set(b)<=set(subset) for b in blockers):
                    blockers.append(subset)
            for k in range(n+1):
                ties=[]
                for reserved in subsets:
                    if ties and len(reserved)>len(ties[0]):
                        break
                    if all(not set(reserved).isdisjoint(b) for b in blockers if len(b)<=k):
                        ties.append(reserved)
                guarantees.append(dict(limit=k,reservations=ties))
        profiles=[]
        fixed=[]
        rows_by_loss=[]
        if repairs:
            buckets=[[] for _ in range(n+1)]
            for mask in range(1<<n):
                buckets[mask.bit_count()].append(mask)
            by_mask=[[] for _ in repairs]
            ready=[not entry[0] for entry in repairs]
            for k,outages in enumerate(buckets):
                budgets=[]
                best=-1
                for size,group in enumerate(buckets):
                    winners=[]
                    for reserved in group:
                        score=sum(ready[d & ~reserved] for d in outages)
                        by_mask[reserved].append(score)
                        if score>best:
                            best=score
                            winners=[]
                        if score==best:
                            winners.append([i+1 for i in range(n) if reserved>>i&1])
                    if budgets and best==budgets[-1]['covered']:
                        budgets.append(budgets[-1])
                    else:
                        budgets.append(dict(covered=best,reservations=sorted(winners)))
                rows_by_loss.append(dict(affected=k,total=len(outages),budgets=budgets))
            for members in subsets:
                mask=sum(1<<(j-1) for j in members)
                profiles.append(dict(reserve=members,counts=by_mask[mask]))
            for cap in range(n+1):
                ranks=[(-sum(v['counts']),len(v['reserve']),v['reserve']) for v in profiles if len(v['reserve'])<=cap]
                neg,size,_=min(ranks)
                tied=[r for score,l,r in ranks if score==neg and l==size]
                informed=sum(row['budgets'][cap]['covered'] for row in rows_by_loss)
                fixed.append(dict(covered=-neg,informed=informed,gap=informed+neg,reservations=tied))
        portfolios.append(dict(low=lo,high=hi,profiles=profiles,budgets=fixed))
        coverage.append(dict(low=lo,high=hi,rows=rows_by_loss))
        safeguards.append(dict(low=lo,high=hi,blockers=blockers,plans=guarantees))
        restorations.append(dict(low=lo,high=hi,repairs=repairs))
        preparations.append(dict(low=lo,high=hi,sets=minimal,essential=essential,without=without))
        _,chosen,schedule,record=min(qualifying,default=(0,None,[],[]))
        covers.append(dict(low=lo,high=hi,shortlist=chosen,schedule=schedule,
                           profile=[dict(limit=v['limit'],worst=v['worst'],optimum=v['optimum'],
                                         margin=-v['regret'],witness=v['witness']) for v in record]))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    eligible=[]
    excluded=[]
    scores={}
    for item in portfolios:
        key=[item['low'],item['high']]
        if not item['profiles']:
            excluded.append(key)
            continue
        eligible.append(key)
        for profile in item['profiles']:
            scores.setdefault(tuple(profile['reserve']),[]).append(sum(profile['counts']))
    plans=[]
    if eligible:
        for cap in range(len(costs)+1):
            ranked=[(-sum(counts),len(ids),ids,counts) for ids,counts in scores.items() if len(ids)<=cap]
            best=min(ranked)[:2]
            winners=[dict(reserve=list(ids),counts=counts) for score,size,ids,counts in sorted(ranked)
                     if (score,size)==best]
            informed=sum(item['budgets'][cap]['covered'] for item in portfolios if item['profiles'])
            plans.append(dict(covered=-best[0],informed=informed,gap=informed+best[0],options=winners))
    shared=dict(eligible=eligible,excluded=excluded,total=len(eligible)*(1<<len(costs)),budgets=plans)
    duo=[]
    for cap,base in enumerate(plans):
        single=tuple(base['options'][0]['reserve'])
        best=(-base['covered'],1,len(single),(single,))
        if base['gap']:
            allowed=sorted(key for key in scores if len(key)<=cap)
            for x,y in combinations(allowed,2):
                amount=sum(map(max,scores[x],scores[y]))
                best=min(best,(-amount,2,len(x)+len(y),(x,y)))
        menu=best[-1]
        columns=list(zip(*(scores[r] for r in menu)))
        counts=[max(col) for col in columns]
        choices=[col.index(max(col)) for col in columns]
        duo.append(dict(menu=list(map(list,menu)),choices=choices,counts=counts,
                        covered=-best[0],gain=-best[0]-base['covered'],gap=base['informed']+best[0]))
    span=[]
    for cap in range(len(plans)):
        keys=sorted(k for k in scores if len(k)<=cap)
        target=list(map(max,zip(*(scores[k] for k in keys))))
        paths={0:(0,0,())}
        for key in keys:
            bits=sum(1<<i for i,t in enumerate(target) if scores[key][i]==t)
            for mask,(count,size,path) in list(paths.items()):
                if mask|bits==mask:continue
                rank=count+1,size+len(key),path+(key,)
                if mask|bits not in paths or rank<paths[mask|bits]:
                    paths[mask|bits]=rank
        menu=paths[(1<<len(target))-1][2]
        routes=[next(j for j,k in enumerate(menu) if scores[k][i]==t) for i,t in enumerate(target)]
        span.append(dict(menu=list(map(list,menu)),choices=routes,counts=target,covered=sum(target)))
    swap=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        repairs=[]
        for j,old in enumerate(menu):
            fixed=[max([scores[m][i] for m in menu if m!=old] or [0]) for i in range(len(eligible))]
            def rank(key):
                losses=[t-max(a,b) for t,a,b in zip(plan['counts'],fixed,scores[key])]
                return max(losses),sum(losses),len(key),key
            best=min((rank(k) for k in scores if len(k)<=cap and k not in menu),default=None)
            if best is None:
                repairs.append(None)
                continue
            worst,gap,_,key=best
            changed=menu[:j]+[key]+menu[j+1:]
            cols=list(zip(*(scores[m] for m in changed)))
            repairs.append(dict(replacement=list(key),worst=worst,gap=gap,counts=list(map(max,cols)),
                                choices=[c.index(max(c)) for c in cols]))
        swap.append(repairs)
    bridge=[]
    def paths_to_optimum(rows):
        from collections import deque
        valid=[i for i,r in enumerate(rows) if r['total'] is not None]
        optimum=min((rows[i]['total'] for i in valid),default=None)
        ids=[set(r['installed']) for r in rows]
        def shortest(start,exchange):
            queue=deque([(start,[])])
            seen={start}
            while queue:
                i,path=queue.popleft()
                if optimum is not None and rows[i]['total']==optimum:return path
                for j in valid:
                    if j in seen:continue
                    a=len(ids[i]-ids[j])
                    b=len(ids[j]-ids[i])
                    if a+b==1 or (exchange and a==b==1):
                        seen.add(j)
                        queue.append((j,path+[j]))
            return None
        return [dict(single=shortest(i,False),exchange=shortest(i,True)) for i in range(len(rows))]
    edit=[]
    def frontier(rows):
        out=[]
        valid=[(set(r['installed']),r) for r in rows if r['total'] is not None]
        for start in rows:
            fixed=set(start['installed'])
            best={}
            for dest,r in valid:
                distance=len(fixed^dest)
                rank=(r['total'],len(fixed-dest),r['installed'])
                if distance not in best or rank<best[distance][0]:
                    best[distance]=rank,r
            steps=[]
            for distance,(_,r) in sorted(best.items()):
                if not steps or r['total']<steps[-1]['total']:
                    steps.append(dict(edits=distance,target=r['installed'],added=r['added'],total=r['total']))
            out.append(steps)
        return out
    retain=[]
    def installed_plans(options,threshold):
        infinity=float('inf')
        vectors={k:tuple(r['gap'] if r['worst']<=threshold else infinity for r in v[-1])
                 for k,v in options.items()}
        records=[]
        for fixed in sorted(vectors):
            row=vectors[fixed]
            best=(sum(row),0,())
            for partner,other in vectors.items():
                if partner==fixed:continue
                score=sum(map(min,row,other))
                best=min(best,(score,len(partner),partner))
            total,_,extra=best
            records.append(dict(installed=list(fixed),added=list(extra) if extra else None,
                                total=None if total==infinity else total))
        return records
    curve=[]
    pool=[]
    spare=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        def evaluate(key):
            slots=[]
            for j in range(len(menu)):
                changed=menu[:j]+[key]+menu[j+1:]
                cols=list(zip(*(scores[m] for m in changed)))
                counts=list(map(max,cols))
                losses=[t-c for t,c in zip(plan['counts'],counts)]
                slots.append(dict(worst=max(losses),gap=sum(losses),counts=counts,
                                  choices=[c.index(max(c)) for c in cols]))
            return (max(r['worst'] for r in slots),sum(r['gap'] for r in slots),len(key),key,slots)
        options={k:evaluate(k) for k in scores if len(k)<=cap and k not in menu}
        winner=min(options.values(),default=None)
        if not options:
            pool.append(None)
        else:
            peak=max(x['worst'] for x in swap[cap])
            dp={0:(0,0,())}
            for key in sorted(options):
                mask=sum(1<<j for j,r in enumerate(options[key][-1]) if r['worst']<=peak)
                for covered,(count,size,path) in list(dp.items()):
                    union=covered|mask
                    rank=count+1,size+len(key),path+(key,)
                    if union not in dp or rank<dp[union]:dp[union]=rank
            stock=dp[(1<<len(menu))-1][-1]
            assignments=[]
            for j in range(len(menu)):
                def cost(k):
                    v=options[k][-1][j]
                    return v['worst'],v['gap'],len(k),k
                chosen=min(stock,key=cost)
                assignments.append(dict(options[chosen][-1][j],replacement=list(chosen)))
            pool.append(dict(peak=peak,inventory=list(map(list,stock)),slots=assignments))
        steps=[]
        if options:
            representatives={}
            for k in sorted(options,key=lambda x:(len(x),x)):
                loss_vector=tuple(r['gap'] if r['worst']<=peak else float('inf') for r in options[k][-1])
                representatives.setdefault(loss_vector,k)
            floor=sum(map(min,zip(*representatives)))
            keys=sorted(representatives.values())
            for size in range(len(stock),len(menu)+1):
                best=None
                for group in combinations(keys,size):
                    routes=[]
                    for j in range(len(menu)):
                        valid=[(r['gap'],r['worst'],len(k),k) for k in group for r in [options[k][-1][j]] if r['worst']<=peak]
                        if not valid:break
                        routes.append(min(valid))
                    if len(routes)<len(menu):continue
                    item=sum(r[0] for r in routes),sum(map(len,group)),group,routes
                    if best is None or item<best:best=item
                if best is None:continue
                total,_,group,routes=best
                if not steps or total<steps[-1]['total']:
                    chosen=[dict(options[k][-1][j],replacement=list(k)) for j,(*_,k) in enumerate(routes)]
                    steps.append(dict(total=total,inventory=list(map(list,group)),slots=chosen))
                if total==floor:break
        curve.append(steps)
        retain.append(installed_plans(options,peak) if options else [])
        bridge.append(paths_to_optimum(retain[-1]))
        edit.append(frontier(retain[-1]))
        if winner is None:
            spare.append(None)
        else:
            worst,gap,_,key,slots=winner
            spare.append(dict(replacement=list(key),worst=worst,gap=gap,slots=slots))
    return dict(bridge=bridge,edit=edit,retain=retain,curve=curve,pool=pool,spare=spare,swap=swap,span=span,duo=duo,shared=shared,portfolios=portfolios,coverage=coverage,safeguards=safeguards,restorations=restorations,preparations=preparations,covers=covers,hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})




def previous_edit_request(data):
    key='charge_loss_fork_edit'
    if type(data) is not dict or key not in data:
        return previous_retain_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_edit_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_edit_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_edit(sides,allowance,cap,limit)]


def fork_edit(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    portfolios=[]
    coverage=[]
    safeguards=[]
    restorations=[]
    preparations=[]
    covers=[]
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in range(2,len(costs)+1):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        all_candidates=candidates
        candidates=[v for v in candidates if v[2]<=3]
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in all_candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min((x for x in ranking if x[2]<=3),default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        qualifying=[]
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            if max(gaps)<=0:
                qualifying.append((size,ids,steps,profile))
            if size>3:
                continue
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        minimal=[]
        for _,members,_,_ in sorted(qualifying):
            if not any(set(prior)<=set(members) for prior in minimal):
                minimal.append(members)
        essential=[j for j in range(1,len(costs)+1) if minimal and all(j in row for row in minimal)]
        without=[next((row for row in minimal if j not in row),None) for j in range(1,len(costs)+1)]
        repairs=[]
        if minimal:
            for mask in range(1<<len(costs)):
                needs={tuple(j for j in row if mask & (1<<(j-1))) for row in minimal}
                length=min(map(len,needs))
                repairs.append([list(row) for row in sorted(needs) if len(row)==length])
        blockers=[]
        guarantees=[]
        if repairs:
            n=len(costs)
            subsets=[list(c) for size in range(n+1) for c in combinations(range(1,n+1),size)]
            for subset in subsets:
                mask=sum(1<<(i-1) for i in subset)
                if repairs[mask]!=[[]] and not any(set(b)<=set(subset) for b in blockers):
                    blockers.append(subset)
            for k in range(n+1):
                ties=[]
                for reserved in subsets:
                    if ties and len(reserved)>len(ties[0]):
                        break
                    if all(not set(reserved).isdisjoint(b) for b in blockers if len(b)<=k):
                        ties.append(reserved)
                guarantees.append(dict(limit=k,reservations=ties))
        profiles=[]
        fixed=[]
        rows_by_loss=[]
        if repairs:
            buckets=[[] for _ in range(n+1)]
            for mask in range(1<<n):
                buckets[mask.bit_count()].append(mask)
            by_mask=[[] for _ in repairs]
            ready=[not entry[0] for entry in repairs]
            for k,outages in enumerate(buckets):
                budgets=[]
                best=-1
                for size,group in enumerate(buckets):
                    winners=[]
                    for reserved in group:
                        score=sum(ready[d & ~reserved] for d in outages)
                        by_mask[reserved].append(score)
                        if score>best:
                            best=score
                            winners=[]
                        if score==best:
                            winners.append([i+1 for i in range(n) if reserved>>i&1])
                    if budgets and best==budgets[-1]['covered']:
                        budgets.append(budgets[-1])
                    else:
                        budgets.append(dict(covered=best,reservations=sorted(winners)))
                rows_by_loss.append(dict(affected=k,total=len(outages),budgets=budgets))
            for members in subsets:
                mask=sum(1<<(j-1) for j in members)
                profiles.append(dict(reserve=members,counts=by_mask[mask]))
            for cap in range(n+1):
                ranks=[(-sum(v['counts']),len(v['reserve']),v['reserve']) for v in profiles if len(v['reserve'])<=cap]
                neg,size,_=min(ranks)
                tied=[r for score,l,r in ranks if score==neg and l==size]
                informed=sum(row['budgets'][cap]['covered'] for row in rows_by_loss)
                fixed.append(dict(covered=-neg,informed=informed,gap=informed+neg,reservations=tied))
        portfolios.append(dict(low=lo,high=hi,profiles=profiles,budgets=fixed))
        coverage.append(dict(low=lo,high=hi,rows=rows_by_loss))
        safeguards.append(dict(low=lo,high=hi,blockers=blockers,plans=guarantees))
        restorations.append(dict(low=lo,high=hi,repairs=repairs))
        preparations.append(dict(low=lo,high=hi,sets=minimal,essential=essential,without=without))
        _,chosen,schedule,record=min(qualifying,default=(0,None,[],[]))
        covers.append(dict(low=lo,high=hi,shortlist=chosen,schedule=schedule,
                           profile=[dict(limit=v['limit'],worst=v['worst'],optimum=v['optimum'],
                                         margin=-v['regret'],witness=v['witness']) for v in record]))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    eligible=[]
    excluded=[]
    scores={}
    for item in portfolios:
        key=[item['low'],item['high']]
        if not item['profiles']:
            excluded.append(key)
            continue
        eligible.append(key)
        for profile in item['profiles']:
            scores.setdefault(tuple(profile['reserve']),[]).append(sum(profile['counts']))
    plans=[]
    if eligible:
        for cap in range(len(costs)+1):
            ranked=[(-sum(counts),len(ids),ids,counts) for ids,counts in scores.items() if len(ids)<=cap]
            best=min(ranked)[:2]
            winners=[dict(reserve=list(ids),counts=counts) for score,size,ids,counts in sorted(ranked)
                     if (score,size)==best]
            informed=sum(item['budgets'][cap]['covered'] for item in portfolios if item['profiles'])
            plans.append(dict(covered=-best[0],informed=informed,gap=informed+best[0],options=winners))
    shared=dict(eligible=eligible,excluded=excluded,total=len(eligible)*(1<<len(costs)),budgets=plans)
    duo=[]
    for cap,base in enumerate(plans):
        single=tuple(base['options'][0]['reserve'])
        best=(-base['covered'],1,len(single),(single,))
        if base['gap']:
            allowed=sorted(key for key in scores if len(key)<=cap)
            for x,y in combinations(allowed,2):
                amount=sum(map(max,scores[x],scores[y]))
                best=min(best,(-amount,2,len(x)+len(y),(x,y)))
        menu=best[-1]
        columns=list(zip(*(scores[r] for r in menu)))
        counts=[max(col) for col in columns]
        choices=[col.index(max(col)) for col in columns]
        duo.append(dict(menu=list(map(list,menu)),choices=choices,counts=counts,
                        covered=-best[0],gain=-best[0]-base['covered'],gap=base['informed']+best[0]))
    span=[]
    for cap in range(len(plans)):
        keys=sorted(k for k in scores if len(k)<=cap)
        target=list(map(max,zip(*(scores[k] for k in keys))))
        paths={0:(0,0,())}
        for key in keys:
            bits=sum(1<<i for i,t in enumerate(target) if scores[key][i]==t)
            for mask,(count,size,path) in list(paths.items()):
                if mask|bits==mask:continue
                rank=count+1,size+len(key),path+(key,)
                if mask|bits not in paths or rank<paths[mask|bits]:
                    paths[mask|bits]=rank
        menu=paths[(1<<len(target))-1][2]
        routes=[next(j for j,k in enumerate(menu) if scores[k][i]==t) for i,t in enumerate(target)]
        span.append(dict(menu=list(map(list,menu)),choices=routes,counts=target,covered=sum(target)))
    swap=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        repairs=[]
        for j,old in enumerate(menu):
            fixed=[max([scores[m][i] for m in menu if m!=old] or [0]) for i in range(len(eligible))]
            def rank(key):
                losses=[t-max(a,b) for t,a,b in zip(plan['counts'],fixed,scores[key])]
                return max(losses),sum(losses),len(key),key
            best=min((rank(k) for k in scores if len(k)<=cap and k not in menu),default=None)
            if best is None:
                repairs.append(None)
                continue
            worst,gap,_,key=best
            changed=menu[:j]+[key]+menu[j+1:]
            cols=list(zip(*(scores[m] for m in changed)))
            repairs.append(dict(replacement=list(key),worst=worst,gap=gap,counts=list(map(max,cols)),
                                choices=[c.index(max(c)) for c in cols]))
        swap.append(repairs)
    edit=[]
    def frontier(rows):
        out=[]
        valid=[(set(r['installed']),r) for r in rows if r['total'] is not None]
        for start in rows:
            fixed=set(start['installed'])
            best={}
            for dest,r in valid:
                distance=len(fixed^dest)
                rank=(r['total'],len(fixed-dest),r['installed'])
                if distance not in best or rank<best[distance][0]:
                    best[distance]=rank,r
            steps=[]
            for distance,(_,r) in sorted(best.items()):
                if not steps or r['total']<steps[-1]['total']:
                    steps.append(dict(edits=distance,target=r['installed'],added=r['added'],total=r['total']))
            out.append(steps)
        return out
    retain=[]
    def installed_plans(options,threshold):
        infinity=float('inf')
        vectors={k:tuple(r['gap'] if r['worst']<=threshold else infinity for r in v[-1])
                 for k,v in options.items()}
        records=[]
        for fixed in sorted(vectors):
            row=vectors[fixed]
            best=(sum(row),0,())
            for partner,other in vectors.items():
                if partner==fixed:continue
                score=sum(map(min,row,other))
                best=min(best,(score,len(partner),partner))
            total,_,extra=best
            records.append(dict(installed=list(fixed),added=list(extra) if extra else None,
                                total=None if total==infinity else total))
        return records
    curve=[]
    pool=[]
    spare=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        def evaluate(key):
            slots=[]
            for j in range(len(menu)):
                changed=menu[:j]+[key]+menu[j+1:]
                cols=list(zip(*(scores[m] for m in changed)))
                counts=list(map(max,cols))
                losses=[t-c for t,c in zip(plan['counts'],counts)]
                slots.append(dict(worst=max(losses),gap=sum(losses),counts=counts,
                                  choices=[c.index(max(c)) for c in cols]))
            return (max(r['worst'] for r in slots),sum(r['gap'] for r in slots),len(key),key,slots)
        options={k:evaluate(k) for k in scores if len(k)<=cap and k not in menu}
        winner=min(options.values(),default=None)
        if not options:
            pool.append(None)
        else:
            peak=max(x['worst'] for x in swap[cap])
            dp={0:(0,0,())}
            for key in sorted(options):
                mask=sum(1<<j for j,r in enumerate(options[key][-1]) if r['worst']<=peak)
                for covered,(count,size,path) in list(dp.items()):
                    union=covered|mask
                    rank=count+1,size+len(key),path+(key,)
                    if union not in dp or rank<dp[union]:dp[union]=rank
            stock=dp[(1<<len(menu))-1][-1]
            assignments=[]
            for j in range(len(menu)):
                def cost(k):
                    v=options[k][-1][j]
                    return v['worst'],v['gap'],len(k),k
                chosen=min(stock,key=cost)
                assignments.append(dict(options[chosen][-1][j],replacement=list(chosen)))
            pool.append(dict(peak=peak,inventory=list(map(list,stock)),slots=assignments))
        steps=[]
        if options:
            representatives={}
            for k in sorted(options,key=lambda x:(len(x),x)):
                loss_vector=tuple(r['gap'] if r['worst']<=peak else float('inf') for r in options[k][-1])
                representatives.setdefault(loss_vector,k)
            floor=sum(map(min,zip(*representatives)))
            keys=sorted(representatives.values())
            for size in range(len(stock),len(menu)+1):
                best=None
                for group in combinations(keys,size):
                    routes=[]
                    for j in range(len(menu)):
                        valid=[(r['gap'],r['worst'],len(k),k) for k in group for r in [options[k][-1][j]] if r['worst']<=peak]
                        if not valid:break
                        routes.append(min(valid))
                    if len(routes)<len(menu):continue
                    item=sum(r[0] for r in routes),sum(map(len,group)),group,routes
                    if best is None or item<best:best=item
                if best is None:continue
                total,_,group,routes=best
                if not steps or total<steps[-1]['total']:
                    chosen=[dict(options[k][-1][j],replacement=list(k)) for j,(*_,k) in enumerate(routes)]
                    steps.append(dict(total=total,inventory=list(map(list,group)),slots=chosen))
                if total==floor:break
        curve.append(steps)
        retain.append(installed_plans(options,peak) if options else [])
        edit.append(frontier(retain[-1]))
        if winner is None:
            spare.append(None)
        else:
            worst,gap,_,key,slots=winner
            spare.append(dict(replacement=list(key),worst=worst,gap=gap,slots=slots))
    return dict(edit=edit,retain=retain,curve=curve,pool=pool,spare=spare,swap=swap,span=span,duo=duo,shared=shared,portfolios=portfolios,coverage=coverage,safeguards=safeguards,restorations=restorations,preparations=preparations,covers=covers,hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})




def previous_retain_request(data):
    key='charge_loss_fork_retain'
    if type(data) is not dict or key not in data:
        return previous_curve_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_retain_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_retain_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_retain(sides,allowance,cap,limit)]


def fork_retain(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    portfolios=[]
    coverage=[]
    safeguards=[]
    restorations=[]
    preparations=[]
    covers=[]
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in range(2,len(costs)+1):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        all_candidates=candidates
        candidates=[v for v in candidates if v[2]<=3]
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in all_candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min((x for x in ranking if x[2]<=3),default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        qualifying=[]
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            if max(gaps)<=0:
                qualifying.append((size,ids,steps,profile))
            if size>3:
                continue
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        minimal=[]
        for _,members,_,_ in sorted(qualifying):
            if not any(set(prior)<=set(members) for prior in minimal):
                minimal.append(members)
        essential=[j for j in range(1,len(costs)+1) if minimal and all(j in row for row in minimal)]
        without=[next((row for row in minimal if j not in row),None) for j in range(1,len(costs)+1)]
        repairs=[]
        if minimal:
            for mask in range(1<<len(costs)):
                needs={tuple(j for j in row if mask & (1<<(j-1))) for row in minimal}
                length=min(map(len,needs))
                repairs.append([list(row) for row in sorted(needs) if len(row)==length])
        blockers=[]
        guarantees=[]
        if repairs:
            n=len(costs)
            subsets=[list(c) for size in range(n+1) for c in combinations(range(1,n+1),size)]
            for subset in subsets:
                mask=sum(1<<(i-1) for i in subset)
                if repairs[mask]!=[[]] and not any(set(b)<=set(subset) for b in blockers):
                    blockers.append(subset)
            for k in range(n+1):
                ties=[]
                for reserved in subsets:
                    if ties and len(reserved)>len(ties[0]):
                        break
                    if all(not set(reserved).isdisjoint(b) for b in blockers if len(b)<=k):
                        ties.append(reserved)
                guarantees.append(dict(limit=k,reservations=ties))
        profiles=[]
        fixed=[]
        rows_by_loss=[]
        if repairs:
            buckets=[[] for _ in range(n+1)]
            for mask in range(1<<n):
                buckets[mask.bit_count()].append(mask)
            by_mask=[[] for _ in repairs]
            ready=[not entry[0] for entry in repairs]
            for k,outages in enumerate(buckets):
                budgets=[]
                best=-1
                for size,group in enumerate(buckets):
                    winners=[]
                    for reserved in group:
                        score=sum(ready[d & ~reserved] for d in outages)
                        by_mask[reserved].append(score)
                        if score>best:
                            best=score
                            winners=[]
                        if score==best:
                            winners.append([i+1 for i in range(n) if reserved>>i&1])
                    if budgets and best==budgets[-1]['covered']:
                        budgets.append(budgets[-1])
                    else:
                        budgets.append(dict(covered=best,reservations=sorted(winners)))
                rows_by_loss.append(dict(affected=k,total=len(outages),budgets=budgets))
            for members in subsets:
                mask=sum(1<<(j-1) for j in members)
                profiles.append(dict(reserve=members,counts=by_mask[mask]))
            for cap in range(n+1):
                ranks=[(-sum(v['counts']),len(v['reserve']),v['reserve']) for v in profiles if len(v['reserve'])<=cap]
                neg,size,_=min(ranks)
                tied=[r for score,l,r in ranks if score==neg and l==size]
                informed=sum(row['budgets'][cap]['covered'] for row in rows_by_loss)
                fixed.append(dict(covered=-neg,informed=informed,gap=informed+neg,reservations=tied))
        portfolios.append(dict(low=lo,high=hi,profiles=profiles,budgets=fixed))
        coverage.append(dict(low=lo,high=hi,rows=rows_by_loss))
        safeguards.append(dict(low=lo,high=hi,blockers=blockers,plans=guarantees))
        restorations.append(dict(low=lo,high=hi,repairs=repairs))
        preparations.append(dict(low=lo,high=hi,sets=minimal,essential=essential,without=without))
        _,chosen,schedule,record=min(qualifying,default=(0,None,[],[]))
        covers.append(dict(low=lo,high=hi,shortlist=chosen,schedule=schedule,
                           profile=[dict(limit=v['limit'],worst=v['worst'],optimum=v['optimum'],
                                         margin=-v['regret'],witness=v['witness']) for v in record]))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    eligible=[]
    excluded=[]
    scores={}
    for item in portfolios:
        key=[item['low'],item['high']]
        if not item['profiles']:
            excluded.append(key)
            continue
        eligible.append(key)
        for profile in item['profiles']:
            scores.setdefault(tuple(profile['reserve']),[]).append(sum(profile['counts']))
    plans=[]
    if eligible:
        for cap in range(len(costs)+1):
            ranked=[(-sum(counts),len(ids),ids,counts) for ids,counts in scores.items() if len(ids)<=cap]
            best=min(ranked)[:2]
            winners=[dict(reserve=list(ids),counts=counts) for score,size,ids,counts in sorted(ranked)
                     if (score,size)==best]
            informed=sum(item['budgets'][cap]['covered'] for item in portfolios if item['profiles'])
            plans.append(dict(covered=-best[0],informed=informed,gap=informed+best[0],options=winners))
    shared=dict(eligible=eligible,excluded=excluded,total=len(eligible)*(1<<len(costs)),budgets=plans)
    duo=[]
    for cap,base in enumerate(plans):
        single=tuple(base['options'][0]['reserve'])
        best=(-base['covered'],1,len(single),(single,))
        if base['gap']:
            allowed=sorted(key for key in scores if len(key)<=cap)
            for x,y in combinations(allowed,2):
                amount=sum(map(max,scores[x],scores[y]))
                best=min(best,(-amount,2,len(x)+len(y),(x,y)))
        menu=best[-1]
        columns=list(zip(*(scores[r] for r in menu)))
        counts=[max(col) for col in columns]
        choices=[col.index(max(col)) for col in columns]
        duo.append(dict(menu=list(map(list,menu)),choices=choices,counts=counts,
                        covered=-best[0],gain=-best[0]-base['covered'],gap=base['informed']+best[0]))
    span=[]
    for cap in range(len(plans)):
        keys=sorted(k for k in scores if len(k)<=cap)
        target=list(map(max,zip(*(scores[k] for k in keys))))
        paths={0:(0,0,())}
        for key in keys:
            bits=sum(1<<i for i,t in enumerate(target) if scores[key][i]==t)
            for mask,(count,size,path) in list(paths.items()):
                if mask|bits==mask:continue
                rank=count+1,size+len(key),path+(key,)
                if mask|bits not in paths or rank<paths[mask|bits]:
                    paths[mask|bits]=rank
        menu=paths[(1<<len(target))-1][2]
        routes=[next(j for j,k in enumerate(menu) if scores[k][i]==t) for i,t in enumerate(target)]
        span.append(dict(menu=list(map(list,menu)),choices=routes,counts=target,covered=sum(target)))
    swap=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        repairs=[]
        for j,old in enumerate(menu):
            fixed=[max([scores[m][i] for m in menu if m!=old] or [0]) for i in range(len(eligible))]
            def rank(key):
                losses=[t-max(a,b) for t,a,b in zip(plan['counts'],fixed,scores[key])]
                return max(losses),sum(losses),len(key),key
            best=min((rank(k) for k in scores if len(k)<=cap and k not in menu),default=None)
            if best is None:
                repairs.append(None)
                continue
            worst,gap,_,key=best
            changed=menu[:j]+[key]+menu[j+1:]
            cols=list(zip(*(scores[m] for m in changed)))
            repairs.append(dict(replacement=list(key),worst=worst,gap=gap,counts=list(map(max,cols)),
                                choices=[c.index(max(c)) for c in cols]))
        swap.append(repairs)
    retain=[]
    def installed_plans(options,threshold):
        infinity=float('inf')
        vectors={k:tuple(r['gap'] if r['worst']<=threshold else infinity for r in v[-1])
                 for k,v in options.items()}
        records=[]
        for fixed in sorted(vectors):
            row=vectors[fixed]
            best=(sum(row),0,())
            for partner,other in vectors.items():
                if partner==fixed:continue
                score=sum(map(min,row,other))
                best=min(best,(score,len(partner),partner))
            total,_,extra=best
            records.append(dict(installed=list(fixed),added=list(extra) if extra else None,
                                total=None if total==infinity else total))
        return records
    curve=[]
    pool=[]
    spare=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        def evaluate(key):
            slots=[]
            for j in range(len(menu)):
                changed=menu[:j]+[key]+menu[j+1:]
                cols=list(zip(*(scores[m] for m in changed)))
                counts=list(map(max,cols))
                losses=[t-c for t,c in zip(plan['counts'],counts)]
                slots.append(dict(worst=max(losses),gap=sum(losses),counts=counts,
                                  choices=[c.index(max(c)) for c in cols]))
            return (max(r['worst'] for r in slots),sum(r['gap'] for r in slots),len(key),key,slots)
        options={k:evaluate(k) for k in scores if len(k)<=cap and k not in menu}
        winner=min(options.values(),default=None)
        if not options:
            pool.append(None)
        else:
            peak=max(x['worst'] for x in swap[cap])
            dp={0:(0,0,())}
            for key in sorted(options):
                mask=sum(1<<j for j,r in enumerate(options[key][-1]) if r['worst']<=peak)
                for covered,(count,size,path) in list(dp.items()):
                    union=covered|mask
                    rank=count+1,size+len(key),path+(key,)
                    if union not in dp or rank<dp[union]:dp[union]=rank
            stock=dp[(1<<len(menu))-1][-1]
            assignments=[]
            for j in range(len(menu)):
                def cost(k):
                    v=options[k][-1][j]
                    return v['worst'],v['gap'],len(k),k
                chosen=min(stock,key=cost)
                assignments.append(dict(options[chosen][-1][j],replacement=list(chosen)))
            pool.append(dict(peak=peak,inventory=list(map(list,stock)),slots=assignments))
        steps=[]
        if options:
            representatives={}
            for k in sorted(options,key=lambda x:(len(x),x)):
                loss_vector=tuple(r['gap'] if r['worst']<=peak else float('inf') for r in options[k][-1])
                representatives.setdefault(loss_vector,k)
            floor=sum(map(min,zip(*representatives)))
            keys=sorted(representatives.values())
            for size in range(len(stock),len(menu)+1):
                best=None
                for group in combinations(keys,size):
                    routes=[]
                    for j in range(len(menu)):
                        valid=[(r['gap'],r['worst'],len(k),k) for k in group for r in [options[k][-1][j]] if r['worst']<=peak]
                        if not valid:break
                        routes.append(min(valid))
                    if len(routes)<len(menu):continue
                    item=sum(r[0] for r in routes),sum(map(len,group)),group,routes
                    if best is None or item<best:best=item
                if best is None:continue
                total,_,group,routes=best
                if not steps or total<steps[-1]['total']:
                    chosen=[dict(options[k][-1][j],replacement=list(k)) for j,(*_,k) in enumerate(routes)]
                    steps.append(dict(total=total,inventory=list(map(list,group)),slots=chosen))
                if total==floor:break
        curve.append(steps)
        retain.append(installed_plans(options,peak) if options else [])
        if winner is None:
            spare.append(None)
        else:
            worst,gap,_,key,slots=winner
            spare.append(dict(replacement=list(key),worst=worst,gap=gap,slots=slots))
    return dict(retain=retain,curve=curve,pool=pool,spare=spare,swap=swap,span=span,duo=duo,shared=shared,portfolios=portfolios,coverage=coverage,safeguards=safeguards,restorations=restorations,preparations=preparations,covers=covers,hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})




def previous_curve_request(data):
    key='charge_loss_fork_curve'
    if type(data) is not dict or key not in data:
        return previous_pool_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_curve_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_curve_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_curve(sides,allowance,cap,limit)]


def fork_curve(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    portfolios=[]
    coverage=[]
    safeguards=[]
    restorations=[]
    preparations=[]
    covers=[]
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in range(2,len(costs)+1):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        all_candidates=candidates
        candidates=[v for v in candidates if v[2]<=3]
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in all_candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min((x for x in ranking if x[2]<=3),default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        qualifying=[]
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            if max(gaps)<=0:
                qualifying.append((size,ids,steps,profile))
            if size>3:
                continue
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        minimal=[]
        for _,members,_,_ in sorted(qualifying):
            if not any(set(prior)<=set(members) for prior in minimal):
                minimal.append(members)
        essential=[j for j in range(1,len(costs)+1) if minimal and all(j in row for row in minimal)]
        without=[next((row for row in minimal if j not in row),None) for j in range(1,len(costs)+1)]
        repairs=[]
        if minimal:
            for mask in range(1<<len(costs)):
                needs={tuple(j for j in row if mask & (1<<(j-1))) for row in minimal}
                length=min(map(len,needs))
                repairs.append([list(row) for row in sorted(needs) if len(row)==length])
        blockers=[]
        guarantees=[]
        if repairs:
            n=len(costs)
            subsets=[list(c) for size in range(n+1) for c in combinations(range(1,n+1),size)]
            for subset in subsets:
                mask=sum(1<<(i-1) for i in subset)
                if repairs[mask]!=[[]] and not any(set(b)<=set(subset) for b in blockers):
                    blockers.append(subset)
            for k in range(n+1):
                ties=[]
                for reserved in subsets:
                    if ties and len(reserved)>len(ties[0]):
                        break
                    if all(not set(reserved).isdisjoint(b) for b in blockers if len(b)<=k):
                        ties.append(reserved)
                guarantees.append(dict(limit=k,reservations=ties))
        profiles=[]
        fixed=[]
        rows_by_loss=[]
        if repairs:
            buckets=[[] for _ in range(n+1)]
            for mask in range(1<<n):
                buckets[mask.bit_count()].append(mask)
            by_mask=[[] for _ in repairs]
            ready=[not entry[0] for entry in repairs]
            for k,outages in enumerate(buckets):
                budgets=[]
                best=-1
                for size,group in enumerate(buckets):
                    winners=[]
                    for reserved in group:
                        score=sum(ready[d & ~reserved] for d in outages)
                        by_mask[reserved].append(score)
                        if score>best:
                            best=score
                            winners=[]
                        if score==best:
                            winners.append([i+1 for i in range(n) if reserved>>i&1])
                    if budgets and best==budgets[-1]['covered']:
                        budgets.append(budgets[-1])
                    else:
                        budgets.append(dict(covered=best,reservations=sorted(winners)))
                rows_by_loss.append(dict(affected=k,total=len(outages),budgets=budgets))
            for members in subsets:
                mask=sum(1<<(j-1) for j in members)
                profiles.append(dict(reserve=members,counts=by_mask[mask]))
            for cap in range(n+1):
                ranks=[(-sum(v['counts']),len(v['reserve']),v['reserve']) for v in profiles if len(v['reserve'])<=cap]
                neg,size,_=min(ranks)
                tied=[r for score,l,r in ranks if score==neg and l==size]
                informed=sum(row['budgets'][cap]['covered'] for row in rows_by_loss)
                fixed.append(dict(covered=-neg,informed=informed,gap=informed+neg,reservations=tied))
        portfolios.append(dict(low=lo,high=hi,profiles=profiles,budgets=fixed))
        coverage.append(dict(low=lo,high=hi,rows=rows_by_loss))
        safeguards.append(dict(low=lo,high=hi,blockers=blockers,plans=guarantees))
        restorations.append(dict(low=lo,high=hi,repairs=repairs))
        preparations.append(dict(low=lo,high=hi,sets=minimal,essential=essential,without=without))
        _,chosen,schedule,record=min(qualifying,default=(0,None,[],[]))
        covers.append(dict(low=lo,high=hi,shortlist=chosen,schedule=schedule,
                           profile=[dict(limit=v['limit'],worst=v['worst'],optimum=v['optimum'],
                                         margin=-v['regret'],witness=v['witness']) for v in record]))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    eligible=[]
    excluded=[]
    scores={}
    for item in portfolios:
        key=[item['low'],item['high']]
        if not item['profiles']:
            excluded.append(key)
            continue
        eligible.append(key)
        for profile in item['profiles']:
            scores.setdefault(tuple(profile['reserve']),[]).append(sum(profile['counts']))
    plans=[]
    if eligible:
        for cap in range(len(costs)+1):
            ranked=[(-sum(counts),len(ids),ids,counts) for ids,counts in scores.items() if len(ids)<=cap]
            best=min(ranked)[:2]
            winners=[dict(reserve=list(ids),counts=counts) for score,size,ids,counts in sorted(ranked)
                     if (score,size)==best]
            informed=sum(item['budgets'][cap]['covered'] for item in portfolios if item['profiles'])
            plans.append(dict(covered=-best[0],informed=informed,gap=informed+best[0],options=winners))
    shared=dict(eligible=eligible,excluded=excluded,total=len(eligible)*(1<<len(costs)),budgets=plans)
    duo=[]
    for cap,base in enumerate(plans):
        single=tuple(base['options'][0]['reserve'])
        best=(-base['covered'],1,len(single),(single,))
        if base['gap']:
            allowed=sorted(key for key in scores if len(key)<=cap)
            for x,y in combinations(allowed,2):
                amount=sum(map(max,scores[x],scores[y]))
                best=min(best,(-amount,2,len(x)+len(y),(x,y)))
        menu=best[-1]
        columns=list(zip(*(scores[r] for r in menu)))
        counts=[max(col) for col in columns]
        choices=[col.index(max(col)) for col in columns]
        duo.append(dict(menu=list(map(list,menu)),choices=choices,counts=counts,
                        covered=-best[0],gain=-best[0]-base['covered'],gap=base['informed']+best[0]))
    span=[]
    for cap in range(len(plans)):
        keys=sorted(k for k in scores if len(k)<=cap)
        target=list(map(max,zip(*(scores[k] for k in keys))))
        paths={0:(0,0,())}
        for key in keys:
            bits=sum(1<<i for i,t in enumerate(target) if scores[key][i]==t)
            for mask,(count,size,path) in list(paths.items()):
                if mask|bits==mask:continue
                rank=count+1,size+len(key),path+(key,)
                if mask|bits not in paths or rank<paths[mask|bits]:
                    paths[mask|bits]=rank
        menu=paths[(1<<len(target))-1][2]
        routes=[next(j for j,k in enumerate(menu) if scores[k][i]==t) for i,t in enumerate(target)]
        span.append(dict(menu=list(map(list,menu)),choices=routes,counts=target,covered=sum(target)))
    swap=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        repairs=[]
        for j,old in enumerate(menu):
            fixed=[max([scores[m][i] for m in menu if m!=old] or [0]) for i in range(len(eligible))]
            def rank(key):
                losses=[t-max(a,b) for t,a,b in zip(plan['counts'],fixed,scores[key])]
                return max(losses),sum(losses),len(key),key
            best=min((rank(k) for k in scores if len(k)<=cap and k not in menu),default=None)
            if best is None:
                repairs.append(None)
                continue
            worst,gap,_,key=best
            changed=menu[:j]+[key]+menu[j+1:]
            cols=list(zip(*(scores[m] for m in changed)))
            repairs.append(dict(replacement=list(key),worst=worst,gap=gap,counts=list(map(max,cols)),
                                choices=[c.index(max(c)) for c in cols]))
        swap.append(repairs)
    curve=[]
    pool=[]
    spare=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        def evaluate(key):
            slots=[]
            for j in range(len(menu)):
                changed=menu[:j]+[key]+menu[j+1:]
                cols=list(zip(*(scores[m] for m in changed)))
                counts=list(map(max,cols))
                losses=[t-c for t,c in zip(plan['counts'],counts)]
                slots.append(dict(worst=max(losses),gap=sum(losses),counts=counts,
                                  choices=[c.index(max(c)) for c in cols]))
            return (max(r['worst'] for r in slots),sum(r['gap'] for r in slots),len(key),key,slots)
        options={k:evaluate(k) for k in scores if len(k)<=cap and k not in menu}
        winner=min(options.values(),default=None)
        if not options:
            pool.append(None)
        else:
            peak=max(x['worst'] for x in swap[cap])
            dp={0:(0,0,())}
            for key in sorted(options):
                mask=sum(1<<j for j,r in enumerate(options[key][-1]) if r['worst']<=peak)
                for covered,(count,size,path) in list(dp.items()):
                    union=covered|mask
                    rank=count+1,size+len(key),path+(key,)
                    if union not in dp or rank<dp[union]:dp[union]=rank
            stock=dp[(1<<len(menu))-1][-1]
            assignments=[]
            for j in range(len(menu)):
                def cost(k):
                    v=options[k][-1][j]
                    return v['worst'],v['gap'],len(k),k
                chosen=min(stock,key=cost)
                assignments.append(dict(options[chosen][-1][j],replacement=list(chosen)))
            pool.append(dict(peak=peak,inventory=list(map(list,stock)),slots=assignments))
        steps=[]
        if options:
            representatives={}
            for k in sorted(options,key=lambda x:(len(x),x)):
                loss_vector=tuple(r['gap'] if r['worst']<=peak else float('inf') for r in options[k][-1])
                representatives.setdefault(loss_vector,k)
            floor=sum(map(min,zip(*representatives)))
            keys=sorted(representatives.values())
            for size in range(len(stock),len(menu)+1):
                best=None
                for group in combinations(keys,size):
                    routes=[]
                    for j in range(len(menu)):
                        valid=[(r['gap'],r['worst'],len(k),k) for k in group for r in [options[k][-1][j]] if r['worst']<=peak]
                        if not valid:break
                        routes.append(min(valid))
                    if len(routes)<len(menu):continue
                    item=sum(r[0] for r in routes),sum(map(len,group)),group,routes
                    if best is None or item<best:best=item
                if best is None:continue
                total,_,group,routes=best
                if not steps or total<steps[-1]['total']:
                    chosen=[dict(options[k][-1][j],replacement=list(k)) for j,(*_,k) in enumerate(routes)]
                    steps.append(dict(total=total,inventory=list(map(list,group)),slots=chosen))
                if total==floor:break
        curve.append(steps)
        if winner is None:
            spare.append(None)
        else:
            worst,gap,_,key,slots=winner
            spare.append(dict(replacement=list(key),worst=worst,gap=gap,slots=slots))
    return dict(curve=curve,pool=pool,spare=spare,swap=swap,span=span,duo=duo,shared=shared,portfolios=portfolios,coverage=coverage,safeguards=safeguards,restorations=restorations,preparations=preparations,covers=covers,hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})




def previous_pool_request(data):
    key='charge_loss_fork_pool'
    if type(data) is not dict or key not in data:
        return previous_spare_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_pool_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_pool_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_pool(sides,allowance,cap,limit)]


def fork_pool(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    portfolios=[]
    coverage=[]
    safeguards=[]
    restorations=[]
    preparations=[]
    covers=[]
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in range(2,len(costs)+1):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        all_candidates=candidates
        candidates=[v for v in candidates if v[2]<=3]
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in all_candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min((x for x in ranking if x[2]<=3),default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        qualifying=[]
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            if max(gaps)<=0:
                qualifying.append((size,ids,steps,profile))
            if size>3:
                continue
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        minimal=[]
        for _,members,_,_ in sorted(qualifying):
            if not any(set(prior)<=set(members) for prior in minimal):
                minimal.append(members)
        essential=[j for j in range(1,len(costs)+1) if minimal and all(j in row for row in minimal)]
        without=[next((row for row in minimal if j not in row),None) for j in range(1,len(costs)+1)]
        repairs=[]
        if minimal:
            for mask in range(1<<len(costs)):
                needs={tuple(j for j in row if mask & (1<<(j-1))) for row in minimal}
                length=min(map(len,needs))
                repairs.append([list(row) for row in sorted(needs) if len(row)==length])
        blockers=[]
        guarantees=[]
        if repairs:
            n=len(costs)
            subsets=[list(c) for size in range(n+1) for c in combinations(range(1,n+1),size)]
            for subset in subsets:
                mask=sum(1<<(i-1) for i in subset)
                if repairs[mask]!=[[]] and not any(set(b)<=set(subset) for b in blockers):
                    blockers.append(subset)
            for k in range(n+1):
                ties=[]
                for reserved in subsets:
                    if ties and len(reserved)>len(ties[0]):
                        break
                    if all(not set(reserved).isdisjoint(b) for b in blockers if len(b)<=k):
                        ties.append(reserved)
                guarantees.append(dict(limit=k,reservations=ties))
        profiles=[]
        fixed=[]
        rows_by_loss=[]
        if repairs:
            buckets=[[] for _ in range(n+1)]
            for mask in range(1<<n):
                buckets[mask.bit_count()].append(mask)
            by_mask=[[] for _ in repairs]
            ready=[not entry[0] for entry in repairs]
            for k,outages in enumerate(buckets):
                budgets=[]
                best=-1
                for size,group in enumerate(buckets):
                    winners=[]
                    for reserved in group:
                        score=sum(ready[d & ~reserved] for d in outages)
                        by_mask[reserved].append(score)
                        if score>best:
                            best=score
                            winners=[]
                        if score==best:
                            winners.append([i+1 for i in range(n) if reserved>>i&1])
                    if budgets and best==budgets[-1]['covered']:
                        budgets.append(budgets[-1])
                    else:
                        budgets.append(dict(covered=best,reservations=sorted(winners)))
                rows_by_loss.append(dict(affected=k,total=len(outages),budgets=budgets))
            for members in subsets:
                mask=sum(1<<(j-1) for j in members)
                profiles.append(dict(reserve=members,counts=by_mask[mask]))
            for cap in range(n+1):
                ranks=[(-sum(v['counts']),len(v['reserve']),v['reserve']) for v in profiles if len(v['reserve'])<=cap]
                neg,size,_=min(ranks)
                tied=[r for score,l,r in ranks if score==neg and l==size]
                informed=sum(row['budgets'][cap]['covered'] for row in rows_by_loss)
                fixed.append(dict(covered=-neg,informed=informed,gap=informed+neg,reservations=tied))
        portfolios.append(dict(low=lo,high=hi,profiles=profiles,budgets=fixed))
        coverage.append(dict(low=lo,high=hi,rows=rows_by_loss))
        safeguards.append(dict(low=lo,high=hi,blockers=blockers,plans=guarantees))
        restorations.append(dict(low=lo,high=hi,repairs=repairs))
        preparations.append(dict(low=lo,high=hi,sets=minimal,essential=essential,without=without))
        _,chosen,schedule,record=min(qualifying,default=(0,None,[],[]))
        covers.append(dict(low=lo,high=hi,shortlist=chosen,schedule=schedule,
                           profile=[dict(limit=v['limit'],worst=v['worst'],optimum=v['optimum'],
                                         margin=-v['regret'],witness=v['witness']) for v in record]))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    eligible=[]
    excluded=[]
    scores={}
    for item in portfolios:
        key=[item['low'],item['high']]
        if not item['profiles']:
            excluded.append(key)
            continue
        eligible.append(key)
        for profile in item['profiles']:
            scores.setdefault(tuple(profile['reserve']),[]).append(sum(profile['counts']))
    plans=[]
    if eligible:
        for cap in range(len(costs)+1):
            ranked=[(-sum(counts),len(ids),ids,counts) for ids,counts in scores.items() if len(ids)<=cap]
            best=min(ranked)[:2]
            winners=[dict(reserve=list(ids),counts=counts) for score,size,ids,counts in sorted(ranked)
                     if (score,size)==best]
            informed=sum(item['budgets'][cap]['covered'] for item in portfolios if item['profiles'])
            plans.append(dict(covered=-best[0],informed=informed,gap=informed+best[0],options=winners))
    shared=dict(eligible=eligible,excluded=excluded,total=len(eligible)*(1<<len(costs)),budgets=plans)
    duo=[]
    for cap,base in enumerate(plans):
        single=tuple(base['options'][0]['reserve'])
        best=(-base['covered'],1,len(single),(single,))
        if base['gap']:
            allowed=sorted(key for key in scores if len(key)<=cap)
            for x,y in combinations(allowed,2):
                amount=sum(map(max,scores[x],scores[y]))
                best=min(best,(-amount,2,len(x)+len(y),(x,y)))
        menu=best[-1]
        columns=list(zip(*(scores[r] for r in menu)))
        counts=[max(col) for col in columns]
        choices=[col.index(max(col)) for col in columns]
        duo.append(dict(menu=list(map(list,menu)),choices=choices,counts=counts,
                        covered=-best[0],gain=-best[0]-base['covered'],gap=base['informed']+best[0]))
    span=[]
    for cap in range(len(plans)):
        keys=sorted(k for k in scores if len(k)<=cap)
        target=list(map(max,zip(*(scores[k] for k in keys))))
        paths={0:(0,0,())}
        for key in keys:
            bits=sum(1<<i for i,t in enumerate(target) if scores[key][i]==t)
            for mask,(count,size,path) in list(paths.items()):
                if mask|bits==mask:continue
                rank=count+1,size+len(key),path+(key,)
                if mask|bits not in paths or rank<paths[mask|bits]:
                    paths[mask|bits]=rank
        menu=paths[(1<<len(target))-1][2]
        routes=[next(j for j,k in enumerate(menu) if scores[k][i]==t) for i,t in enumerate(target)]
        span.append(dict(menu=list(map(list,menu)),choices=routes,counts=target,covered=sum(target)))
    swap=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        repairs=[]
        for j,old in enumerate(menu):
            fixed=[max([scores[m][i] for m in menu if m!=old] or [0]) for i in range(len(eligible))]
            def rank(key):
                losses=[t-max(a,b) for t,a,b in zip(plan['counts'],fixed,scores[key])]
                return max(losses),sum(losses),len(key),key
            best=min((rank(k) for k in scores if len(k)<=cap and k not in menu),default=None)
            if best is None:
                repairs.append(None)
                continue
            worst,gap,_,key=best
            changed=menu[:j]+[key]+menu[j+1:]
            cols=list(zip(*(scores[m] for m in changed)))
            repairs.append(dict(replacement=list(key),worst=worst,gap=gap,counts=list(map(max,cols)),
                                choices=[c.index(max(c)) for c in cols]))
        swap.append(repairs)
    pool=[]
    spare=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        def evaluate(key):
            slots=[]
            for j in range(len(menu)):
                changed=menu[:j]+[key]+menu[j+1:]
                cols=list(zip(*(scores[m] for m in changed)))
                counts=list(map(max,cols))
                losses=[t-c for t,c in zip(plan['counts'],counts)]
                slots.append(dict(worst=max(losses),gap=sum(losses),counts=counts,
                                  choices=[c.index(max(c)) for c in cols]))
            return (max(r['worst'] for r in slots),sum(r['gap'] for r in slots),len(key),key,slots)
        options={k:evaluate(k) for k in scores if len(k)<=cap and k not in menu}
        winner=min(options.values(),default=None)
        if not options:
            pool.append(None)
        else:
            peak=max(x['worst'] for x in swap[cap])
            dp={0:(0,0,())}
            for key in sorted(options):
                mask=sum(1<<j for j,r in enumerate(options[key][-1]) if r['worst']<=peak)
                for covered,(count,size,path) in list(dp.items()):
                    union=covered|mask
                    rank=count+1,size+len(key),path+(key,)
                    if union not in dp or rank<dp[union]:dp[union]=rank
            stock=dp[(1<<len(menu))-1][-1]
            assignments=[]
            for j in range(len(menu)):
                def cost(k):
                    v=options[k][-1][j]
                    return v['worst'],v['gap'],len(k),k
                chosen=min(stock,key=cost)
                assignments.append(dict(options[chosen][-1][j],replacement=list(chosen)))
            pool.append(dict(peak=peak,inventory=list(map(list,stock)),slots=assignments))
        if winner is None:
            spare.append(None)
        else:
            worst,gap,_,key,slots=winner
            spare.append(dict(replacement=list(key),worst=worst,gap=gap,slots=slots))
    return dict(pool=pool,spare=spare,swap=swap,span=span,duo=duo,shared=shared,portfolios=portfolios,coverage=coverage,safeguards=safeguards,restorations=restorations,preparations=preparations,covers=covers,hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})


def previous_spare_request(data):
    key='charge_loss_fork_spare'
    if type(data) is not dict or key not in data:
        return previous_swap_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_spare_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_spare_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_spare(sides,allowance,cap,limit)]


def fork_spare(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    portfolios=[]
    coverage=[]
    safeguards=[]
    restorations=[]
    preparations=[]
    covers=[]
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in range(2,len(costs)+1):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        all_candidates=candidates
        candidates=[v for v in candidates if v[2]<=3]
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in all_candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min((x for x in ranking if x[2]<=3),default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        qualifying=[]
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            if max(gaps)<=0:
                qualifying.append((size,ids,steps,profile))
            if size>3:
                continue
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        minimal=[]
        for _,members,_,_ in sorted(qualifying):
            if not any(set(prior)<=set(members) for prior in minimal):
                minimal.append(members)
        essential=[j for j in range(1,len(costs)+1) if minimal and all(j in row for row in minimal)]
        without=[next((row for row in minimal if j not in row),None) for j in range(1,len(costs)+1)]
        repairs=[]
        if minimal:
            for mask in range(1<<len(costs)):
                needs={tuple(j for j in row if mask & (1<<(j-1))) for row in minimal}
                length=min(map(len,needs))
                repairs.append([list(row) for row in sorted(needs) if len(row)==length])
        blockers=[]
        guarantees=[]
        if repairs:
            n=len(costs)
            subsets=[list(c) for size in range(n+1) for c in combinations(range(1,n+1),size)]
            for subset in subsets:
                mask=sum(1<<(i-1) for i in subset)
                if repairs[mask]!=[[]] and not any(set(b)<=set(subset) for b in blockers):
                    blockers.append(subset)
            for k in range(n+1):
                ties=[]
                for reserved in subsets:
                    if ties and len(reserved)>len(ties[0]):
                        break
                    if all(not set(reserved).isdisjoint(b) for b in blockers if len(b)<=k):
                        ties.append(reserved)
                guarantees.append(dict(limit=k,reservations=ties))
        profiles=[]
        fixed=[]
        rows_by_loss=[]
        if repairs:
            buckets=[[] for _ in range(n+1)]
            for mask in range(1<<n):
                buckets[mask.bit_count()].append(mask)
            by_mask=[[] for _ in repairs]
            ready=[not entry[0] for entry in repairs]
            for k,outages in enumerate(buckets):
                budgets=[]
                best=-1
                for size,group in enumerate(buckets):
                    winners=[]
                    for reserved in group:
                        score=sum(ready[d & ~reserved] for d in outages)
                        by_mask[reserved].append(score)
                        if score>best:
                            best=score
                            winners=[]
                        if score==best:
                            winners.append([i+1 for i in range(n) if reserved>>i&1])
                    if budgets and best==budgets[-1]['covered']:
                        budgets.append(budgets[-1])
                    else:
                        budgets.append(dict(covered=best,reservations=sorted(winners)))
                rows_by_loss.append(dict(affected=k,total=len(outages),budgets=budgets))
            for members in subsets:
                mask=sum(1<<(j-1) for j in members)
                profiles.append(dict(reserve=members,counts=by_mask[mask]))
            for cap in range(n+1):
                ranks=[(-sum(v['counts']),len(v['reserve']),v['reserve']) for v in profiles if len(v['reserve'])<=cap]
                neg,size,_=min(ranks)
                tied=[r for score,l,r in ranks if score==neg and l==size]
                informed=sum(row['budgets'][cap]['covered'] for row in rows_by_loss)
                fixed.append(dict(covered=-neg,informed=informed,gap=informed+neg,reservations=tied))
        portfolios.append(dict(low=lo,high=hi,profiles=profiles,budgets=fixed))
        coverage.append(dict(low=lo,high=hi,rows=rows_by_loss))
        safeguards.append(dict(low=lo,high=hi,blockers=blockers,plans=guarantees))
        restorations.append(dict(low=lo,high=hi,repairs=repairs))
        preparations.append(dict(low=lo,high=hi,sets=minimal,essential=essential,without=without))
        _,chosen,schedule,record=min(qualifying,default=(0,None,[],[]))
        covers.append(dict(low=lo,high=hi,shortlist=chosen,schedule=schedule,
                           profile=[dict(limit=v['limit'],worst=v['worst'],optimum=v['optimum'],
                                         margin=-v['regret'],witness=v['witness']) for v in record]))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    eligible=[]
    excluded=[]
    scores={}
    for item in portfolios:
        key=[item['low'],item['high']]
        if not item['profiles']:
            excluded.append(key)
            continue
        eligible.append(key)
        for profile in item['profiles']:
            scores.setdefault(tuple(profile['reserve']),[]).append(sum(profile['counts']))
    plans=[]
    if eligible:
        for cap in range(len(costs)+1):
            ranked=[(-sum(counts),len(ids),ids,counts) for ids,counts in scores.items() if len(ids)<=cap]
            best=min(ranked)[:2]
            winners=[dict(reserve=list(ids),counts=counts) for score,size,ids,counts in sorted(ranked)
                     if (score,size)==best]
            informed=sum(item['budgets'][cap]['covered'] for item in portfolios if item['profiles'])
            plans.append(dict(covered=-best[0],informed=informed,gap=informed+best[0],options=winners))
    shared=dict(eligible=eligible,excluded=excluded,total=len(eligible)*(1<<len(costs)),budgets=plans)
    duo=[]
    for cap,base in enumerate(plans):
        single=tuple(base['options'][0]['reserve'])
        best=(-base['covered'],1,len(single),(single,))
        if base['gap']:
            allowed=sorted(key for key in scores if len(key)<=cap)
            for x,y in combinations(allowed,2):
                amount=sum(map(max,scores[x],scores[y]))
                best=min(best,(-amount,2,len(x)+len(y),(x,y)))
        menu=best[-1]
        columns=list(zip(*(scores[r] for r in menu)))
        counts=[max(col) for col in columns]
        choices=[col.index(max(col)) for col in columns]
        duo.append(dict(menu=list(map(list,menu)),choices=choices,counts=counts,
                        covered=-best[0],gain=-best[0]-base['covered'],gap=base['informed']+best[0]))
    span=[]
    for cap in range(len(plans)):
        keys=sorted(k for k in scores if len(k)<=cap)
        target=list(map(max,zip(*(scores[k] for k in keys))))
        paths={0:(0,0,())}
        for key in keys:
            bits=sum(1<<i for i,t in enumerate(target) if scores[key][i]==t)
            for mask,(count,size,path) in list(paths.items()):
                if mask|bits==mask:continue
                rank=count+1,size+len(key),path+(key,)
                if mask|bits not in paths or rank<paths[mask|bits]:
                    paths[mask|bits]=rank
        menu=paths[(1<<len(target))-1][2]
        routes=[next(j for j,k in enumerate(menu) if scores[k][i]==t) for i,t in enumerate(target)]
        span.append(dict(menu=list(map(list,menu)),choices=routes,counts=target,covered=sum(target)))
    swap=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        repairs=[]
        for j,old in enumerate(menu):
            fixed=[max([scores[m][i] for m in menu if m!=old] or [0]) for i in range(len(eligible))]
            def rank(key):
                losses=[t-max(a,b) for t,a,b in zip(plan['counts'],fixed,scores[key])]
                return max(losses),sum(losses),len(key),key
            best=min((rank(k) for k in scores if len(k)<=cap and k not in menu),default=None)
            if best is None:
                repairs.append(None)
                continue
            worst,gap,_,key=best
            changed=menu[:j]+[key]+menu[j+1:]
            cols=list(zip(*(scores[m] for m in changed)))
            repairs.append(dict(replacement=list(key),worst=worst,gap=gap,counts=list(map(max,cols)),
                                choices=[c.index(max(c)) for c in cols]))
        swap.append(repairs)
    spare=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        def evaluate(key):
            slots=[]
            for j in range(len(menu)):
                changed=menu[:j]+[key]+menu[j+1:]
                cols=list(zip(*(scores[m] for m in changed)))
                counts=list(map(max,cols))
                losses=[t-c for t,c in zip(plan['counts'],counts)]
                slots.append(dict(worst=max(losses),gap=sum(losses),counts=counts,
                                  choices=[c.index(max(c)) for c in cols]))
            return (max(r['worst'] for r in slots),sum(r['gap'] for r in slots),len(key),key,slots)
        winner=min((evaluate(k) for k in scores if len(k)<=cap and k not in menu),default=None)
        if winner is None:
            spare.append(None)
        else:
            worst,gap,_,key,slots=winner
            spare.append(dict(replacement=list(key),worst=worst,gap=gap,slots=slots))
    return dict(spare=spare,swap=swap,span=span,duo=duo,shared=shared,portfolios=portfolios,coverage=coverage,safeguards=safeguards,restorations=restorations,preparations=preparations,covers=covers,hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})


def previous_swap_request(data):
    key='charge_loss_fork_swap'
    if type(data) is not dict or key not in data:
        return previous_span_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_swap_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_swap_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_swap(sides,allowance,cap,limit)]


def fork_swap(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    portfolios=[]
    coverage=[]
    safeguards=[]
    restorations=[]
    preparations=[]
    covers=[]
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in range(2,len(costs)+1):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        all_candidates=candidates
        candidates=[v for v in candidates if v[2]<=3]
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in all_candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min((x for x in ranking if x[2]<=3),default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        qualifying=[]
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            if max(gaps)<=0:
                qualifying.append((size,ids,steps,profile))
            if size>3:
                continue
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        minimal=[]
        for _,members,_,_ in sorted(qualifying):
            if not any(set(prior)<=set(members) for prior in minimal):
                minimal.append(members)
        essential=[j for j in range(1,len(costs)+1) if minimal and all(j in row for row in minimal)]
        without=[next((row for row in minimal if j not in row),None) for j in range(1,len(costs)+1)]
        repairs=[]
        if minimal:
            for mask in range(1<<len(costs)):
                needs={tuple(j for j in row if mask & (1<<(j-1))) for row in minimal}
                length=min(map(len,needs))
                repairs.append([list(row) for row in sorted(needs) if len(row)==length])
        blockers=[]
        guarantees=[]
        if repairs:
            n=len(costs)
            subsets=[list(c) for size in range(n+1) for c in combinations(range(1,n+1),size)]
            for subset in subsets:
                mask=sum(1<<(i-1) for i in subset)
                if repairs[mask]!=[[]] and not any(set(b)<=set(subset) for b in blockers):
                    blockers.append(subset)
            for k in range(n+1):
                ties=[]
                for reserved in subsets:
                    if ties and len(reserved)>len(ties[0]):
                        break
                    if all(not set(reserved).isdisjoint(b) for b in blockers if len(b)<=k):
                        ties.append(reserved)
                guarantees.append(dict(limit=k,reservations=ties))
        profiles=[]
        fixed=[]
        rows_by_loss=[]
        if repairs:
            buckets=[[] for _ in range(n+1)]
            for mask in range(1<<n):
                buckets[mask.bit_count()].append(mask)
            by_mask=[[] for _ in repairs]
            ready=[not entry[0] for entry in repairs]
            for k,outages in enumerate(buckets):
                budgets=[]
                best=-1
                for size,group in enumerate(buckets):
                    winners=[]
                    for reserved in group:
                        score=sum(ready[d & ~reserved] for d in outages)
                        by_mask[reserved].append(score)
                        if score>best:
                            best=score
                            winners=[]
                        if score==best:
                            winners.append([i+1 for i in range(n) if reserved>>i&1])
                    if budgets and best==budgets[-1]['covered']:
                        budgets.append(budgets[-1])
                    else:
                        budgets.append(dict(covered=best,reservations=sorted(winners)))
                rows_by_loss.append(dict(affected=k,total=len(outages),budgets=budgets))
            for members in subsets:
                mask=sum(1<<(j-1) for j in members)
                profiles.append(dict(reserve=members,counts=by_mask[mask]))
            for cap in range(n+1):
                ranks=[(-sum(v['counts']),len(v['reserve']),v['reserve']) for v in profiles if len(v['reserve'])<=cap]
                neg,size,_=min(ranks)
                tied=[r for score,l,r in ranks if score==neg and l==size]
                informed=sum(row['budgets'][cap]['covered'] for row in rows_by_loss)
                fixed.append(dict(covered=-neg,informed=informed,gap=informed+neg,reservations=tied))
        portfolios.append(dict(low=lo,high=hi,profiles=profiles,budgets=fixed))
        coverage.append(dict(low=lo,high=hi,rows=rows_by_loss))
        safeguards.append(dict(low=lo,high=hi,blockers=blockers,plans=guarantees))
        restorations.append(dict(low=lo,high=hi,repairs=repairs))
        preparations.append(dict(low=lo,high=hi,sets=minimal,essential=essential,without=without))
        _,chosen,schedule,record=min(qualifying,default=(0,None,[],[]))
        covers.append(dict(low=lo,high=hi,shortlist=chosen,schedule=schedule,
                           profile=[dict(limit=v['limit'],worst=v['worst'],optimum=v['optimum'],
                                         margin=-v['regret'],witness=v['witness']) for v in record]))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    eligible=[]
    excluded=[]
    scores={}
    for item in portfolios:
        key=[item['low'],item['high']]
        if not item['profiles']:
            excluded.append(key)
            continue
        eligible.append(key)
        for profile in item['profiles']:
            scores.setdefault(tuple(profile['reserve']),[]).append(sum(profile['counts']))
    plans=[]
    if eligible:
        for cap in range(len(costs)+1):
            ranked=[(-sum(counts),len(ids),ids,counts) for ids,counts in scores.items() if len(ids)<=cap]
            best=min(ranked)[:2]
            winners=[dict(reserve=list(ids),counts=counts) for score,size,ids,counts in sorted(ranked)
                     if (score,size)==best]
            informed=sum(item['budgets'][cap]['covered'] for item in portfolios if item['profiles'])
            plans.append(dict(covered=-best[0],informed=informed,gap=informed+best[0],options=winners))
    shared=dict(eligible=eligible,excluded=excluded,total=len(eligible)*(1<<len(costs)),budgets=plans)
    duo=[]
    for cap,base in enumerate(plans):
        single=tuple(base['options'][0]['reserve'])
        best=(-base['covered'],1,len(single),(single,))
        if base['gap']:
            allowed=sorted(key for key in scores if len(key)<=cap)
            for x,y in combinations(allowed,2):
                amount=sum(map(max,scores[x],scores[y]))
                best=min(best,(-amount,2,len(x)+len(y),(x,y)))
        menu=best[-1]
        columns=list(zip(*(scores[r] for r in menu)))
        counts=[max(col) for col in columns]
        choices=[col.index(max(col)) for col in columns]
        duo.append(dict(menu=list(map(list,menu)),choices=choices,counts=counts,
                        covered=-best[0],gain=-best[0]-base['covered'],gap=base['informed']+best[0]))
    span=[]
    for cap in range(len(plans)):
        keys=sorted(k for k in scores if len(k)<=cap)
        target=list(map(max,zip(*(scores[k] for k in keys))))
        paths={0:(0,0,())}
        for key in keys:
            bits=sum(1<<i for i,t in enumerate(target) if scores[key][i]==t)
            for mask,(count,size,path) in list(paths.items()):
                if mask|bits==mask:continue
                rank=count+1,size+len(key),path+(key,)
                if mask|bits not in paths or rank<paths[mask|bits]:
                    paths[mask|bits]=rank
        menu=paths[(1<<len(target))-1][2]
        routes=[next(j for j,k in enumerate(menu) if scores[k][i]==t) for i,t in enumerate(target)]
        span.append(dict(menu=list(map(list,menu)),choices=routes,counts=target,covered=sum(target)))
    swap=[]
    for cap,plan in enumerate(span):
        menu=list(map(tuple,plan['menu']))
        repairs=[]
        for j,old in enumerate(menu):
            fixed=[max([scores[m][i] for m in menu if m!=old] or [0]) for i in range(len(eligible))]
            def rank(key):
                losses=[t-max(a,b) for t,a,b in zip(plan['counts'],fixed,scores[key])]
                return max(losses),sum(losses),len(key),key
            best=min((rank(k) for k in scores if len(k)<=cap and k not in menu),default=None)
            if best is None:
                repairs.append(None)
                continue
            worst,gap,_,key=best
            changed=menu[:j]+[key]+menu[j+1:]
            cols=list(zip(*(scores[m] for m in changed)))
            repairs.append(dict(replacement=list(key),worst=worst,gap=gap,counts=list(map(max,cols)),
                                choices=[c.index(max(c)) for c in cols]))
        swap.append(repairs)
    return dict(swap=swap,span=span,duo=duo,shared=shared,portfolios=portfolios,coverage=coverage,safeguards=safeguards,restorations=restorations,preparations=preparations,covers=covers,hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})


def previous_span_request(data):
    key='charge_loss_fork_span'
    if type(data) is not dict or key not in data:
        return previous_duo_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_span_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_span_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_span(sides,allowance,cap,limit)]


def fork_span(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    portfolios=[]
    coverage=[]
    safeguards=[]
    restorations=[]
    preparations=[]
    covers=[]
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in range(2,len(costs)+1):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        all_candidates=candidates
        candidates=[v for v in candidates if v[2]<=3]
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in all_candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min((x for x in ranking if x[2]<=3),default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        qualifying=[]
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            if max(gaps)<=0:
                qualifying.append((size,ids,steps,profile))
            if size>3:
                continue
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        minimal=[]
        for _,members,_,_ in sorted(qualifying):
            if not any(set(prior)<=set(members) for prior in minimal):
                minimal.append(members)
        essential=[j for j in range(1,len(costs)+1) if minimal and all(j in row for row in minimal)]
        without=[next((row for row in minimal if j not in row),None) for j in range(1,len(costs)+1)]
        repairs=[]
        if minimal:
            for mask in range(1<<len(costs)):
                needs={tuple(j for j in row if mask & (1<<(j-1))) for row in minimal}
                length=min(map(len,needs))
                repairs.append([list(row) for row in sorted(needs) if len(row)==length])
        blockers=[]
        guarantees=[]
        if repairs:
            n=len(costs)
            subsets=[list(c) for size in range(n+1) for c in combinations(range(1,n+1),size)]
            for subset in subsets:
                mask=sum(1<<(i-1) for i in subset)
                if repairs[mask]!=[[]] and not any(set(b)<=set(subset) for b in blockers):
                    blockers.append(subset)
            for k in range(n+1):
                ties=[]
                for reserved in subsets:
                    if ties and len(reserved)>len(ties[0]):
                        break
                    if all(not set(reserved).isdisjoint(b) for b in blockers if len(b)<=k):
                        ties.append(reserved)
                guarantees.append(dict(limit=k,reservations=ties))
        profiles=[]
        fixed=[]
        rows_by_loss=[]
        if repairs:
            buckets=[[] for _ in range(n+1)]
            for mask in range(1<<n):
                buckets[mask.bit_count()].append(mask)
            by_mask=[[] for _ in repairs]
            ready=[not entry[0] for entry in repairs]
            for k,outages in enumerate(buckets):
                budgets=[]
                best=-1
                for size,group in enumerate(buckets):
                    winners=[]
                    for reserved in group:
                        score=sum(ready[d & ~reserved] for d in outages)
                        by_mask[reserved].append(score)
                        if score>best:
                            best=score
                            winners=[]
                        if score==best:
                            winners.append([i+1 for i in range(n) if reserved>>i&1])
                    if budgets and best==budgets[-1]['covered']:
                        budgets.append(budgets[-1])
                    else:
                        budgets.append(dict(covered=best,reservations=sorted(winners)))
                rows_by_loss.append(dict(affected=k,total=len(outages),budgets=budgets))
            for members in subsets:
                mask=sum(1<<(j-1) for j in members)
                profiles.append(dict(reserve=members,counts=by_mask[mask]))
            for cap in range(n+1):
                ranks=[(-sum(v['counts']),len(v['reserve']),v['reserve']) for v in profiles if len(v['reserve'])<=cap]
                neg,size,_=min(ranks)
                tied=[r for score,l,r in ranks if score==neg and l==size]
                informed=sum(row['budgets'][cap]['covered'] for row in rows_by_loss)
                fixed.append(dict(covered=-neg,informed=informed,gap=informed+neg,reservations=tied))
        portfolios.append(dict(low=lo,high=hi,profiles=profiles,budgets=fixed))
        coverage.append(dict(low=lo,high=hi,rows=rows_by_loss))
        safeguards.append(dict(low=lo,high=hi,blockers=blockers,plans=guarantees))
        restorations.append(dict(low=lo,high=hi,repairs=repairs))
        preparations.append(dict(low=lo,high=hi,sets=minimal,essential=essential,without=without))
        _,chosen,schedule,record=min(qualifying,default=(0,None,[],[]))
        covers.append(dict(low=lo,high=hi,shortlist=chosen,schedule=schedule,
                           profile=[dict(limit=v['limit'],worst=v['worst'],optimum=v['optimum'],
                                         margin=-v['regret'],witness=v['witness']) for v in record]))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    eligible=[]
    excluded=[]
    scores={}
    for item in portfolios:
        key=[item['low'],item['high']]
        if not item['profiles']:
            excluded.append(key)
            continue
        eligible.append(key)
        for profile in item['profiles']:
            scores.setdefault(tuple(profile['reserve']),[]).append(sum(profile['counts']))
    plans=[]
    if eligible:
        for cap in range(len(costs)+1):
            ranked=[(-sum(counts),len(ids),ids,counts) for ids,counts in scores.items() if len(ids)<=cap]
            best=min(ranked)[:2]
            winners=[dict(reserve=list(ids),counts=counts) for score,size,ids,counts in sorted(ranked)
                     if (score,size)==best]
            informed=sum(item['budgets'][cap]['covered'] for item in portfolios if item['profiles'])
            plans.append(dict(covered=-best[0],informed=informed,gap=informed+best[0],options=winners))
    shared=dict(eligible=eligible,excluded=excluded,total=len(eligible)*(1<<len(costs)),budgets=plans)
    duo=[]
    for cap,base in enumerate(plans):
        single=tuple(base['options'][0]['reserve'])
        best=(-base['covered'],1,len(single),(single,))
        if base['gap']:
            allowed=sorted(key for key in scores if len(key)<=cap)
            for x,y in combinations(allowed,2):
                amount=sum(map(max,scores[x],scores[y]))
                best=min(best,(-amount,2,len(x)+len(y),(x,y)))
        menu=best[-1]
        columns=list(zip(*(scores[r] for r in menu)))
        counts=[max(col) for col in columns]
        choices=[col.index(max(col)) for col in columns]
        duo.append(dict(menu=list(map(list,menu)),choices=choices,counts=counts,
                        covered=-best[0],gain=-best[0]-base['covered'],gap=base['informed']+best[0]))
    span=[]
    for cap in range(len(plans)):
        keys=sorted(k for k in scores if len(k)<=cap)
        target=list(map(max,zip(*(scores[k] for k in keys))))
        paths={0:(0,0,())}
        for key in keys:
            bits=sum(1<<i for i,t in enumerate(target) if scores[key][i]==t)
            for mask,(count,size,path) in list(paths.items()):
                if mask|bits==mask:continue
                rank=count+1,size+len(key),path+(key,)
                if mask|bits not in paths or rank<paths[mask|bits]:
                    paths[mask|bits]=rank
        menu=paths[(1<<len(target))-1][2]
        routes=[next(j for j,k in enumerate(menu) if scores[k][i]==t) for i,t in enumerate(target)]
        span.append(dict(menu=list(map(list,menu)),choices=routes,counts=target,covered=sum(target)))
    return dict(span=span,duo=duo,shared=shared,portfolios=portfolios,coverage=coverage,safeguards=safeguards,restorations=restorations,preparations=preparations,covers=covers,hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})


def previous_duo_request(data):
    key='charge_loss_fork_duo'
    if type(data) is not dict or key not in data:
        return previous_shared_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_duo_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_duo_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_duo(sides,allowance,cap,limit)]


def fork_duo(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    portfolios=[]
    coverage=[]
    safeguards=[]
    restorations=[]
    preparations=[]
    covers=[]
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in range(2,len(costs)+1):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        all_candidates=candidates
        candidates=[v for v in candidates if v[2]<=3]
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in all_candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min((x for x in ranking if x[2]<=3),default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        qualifying=[]
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            if max(gaps)<=0:
                qualifying.append((size,ids,steps,profile))
            if size>3:
                continue
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        minimal=[]
        for _,members,_,_ in sorted(qualifying):
            if not any(set(prior)<=set(members) for prior in minimal):
                minimal.append(members)
        essential=[j for j in range(1,len(costs)+1) if minimal and all(j in row for row in minimal)]
        without=[next((row for row in minimal if j not in row),None) for j in range(1,len(costs)+1)]
        repairs=[]
        if minimal:
            for mask in range(1<<len(costs)):
                needs={tuple(j for j in row if mask & (1<<(j-1))) for row in minimal}
                length=min(map(len,needs))
                repairs.append([list(row) for row in sorted(needs) if len(row)==length])
        blockers=[]
        guarantees=[]
        if repairs:
            n=len(costs)
            subsets=[list(c) for size in range(n+1) for c in combinations(range(1,n+1),size)]
            for subset in subsets:
                mask=sum(1<<(i-1) for i in subset)
                if repairs[mask]!=[[]] and not any(set(b)<=set(subset) for b in blockers):
                    blockers.append(subset)
            for k in range(n+1):
                ties=[]
                for reserved in subsets:
                    if ties and len(reserved)>len(ties[0]):
                        break
                    if all(not set(reserved).isdisjoint(b) for b in blockers if len(b)<=k):
                        ties.append(reserved)
                guarantees.append(dict(limit=k,reservations=ties))
        profiles=[]
        fixed=[]
        rows_by_loss=[]
        if repairs:
            buckets=[[] for _ in range(n+1)]
            for mask in range(1<<n):
                buckets[mask.bit_count()].append(mask)
            by_mask=[[] for _ in repairs]
            ready=[not entry[0] for entry in repairs]
            for k,outages in enumerate(buckets):
                budgets=[]
                best=-1
                for size,group in enumerate(buckets):
                    winners=[]
                    for reserved in group:
                        score=sum(ready[d & ~reserved] for d in outages)
                        by_mask[reserved].append(score)
                        if score>best:
                            best=score
                            winners=[]
                        if score==best:
                            winners.append([i+1 for i in range(n) if reserved>>i&1])
                    if budgets and best==budgets[-1]['covered']:
                        budgets.append(budgets[-1])
                    else:
                        budgets.append(dict(covered=best,reservations=sorted(winners)))
                rows_by_loss.append(dict(affected=k,total=len(outages),budgets=budgets))
            for members in subsets:
                mask=sum(1<<(j-1) for j in members)
                profiles.append(dict(reserve=members,counts=by_mask[mask]))
            for cap in range(n+1):
                ranks=[(-sum(v['counts']),len(v['reserve']),v['reserve']) for v in profiles if len(v['reserve'])<=cap]
                neg,size,_=min(ranks)
                tied=[r for score,l,r in ranks if score==neg and l==size]
                informed=sum(row['budgets'][cap]['covered'] for row in rows_by_loss)
                fixed.append(dict(covered=-neg,informed=informed,gap=informed+neg,reservations=tied))
        portfolios.append(dict(low=lo,high=hi,profiles=profiles,budgets=fixed))
        coverage.append(dict(low=lo,high=hi,rows=rows_by_loss))
        safeguards.append(dict(low=lo,high=hi,blockers=blockers,plans=guarantees))
        restorations.append(dict(low=lo,high=hi,repairs=repairs))
        preparations.append(dict(low=lo,high=hi,sets=minimal,essential=essential,without=without))
        _,chosen,schedule,record=min(qualifying,default=(0,None,[],[]))
        covers.append(dict(low=lo,high=hi,shortlist=chosen,schedule=schedule,
                           profile=[dict(limit=v['limit'],worst=v['worst'],optimum=v['optimum'],
                                         margin=-v['regret'],witness=v['witness']) for v in record]))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    eligible=[]
    excluded=[]
    scores={}
    for item in portfolios:
        key=[item['low'],item['high']]
        if not item['profiles']:
            excluded.append(key)
            continue
        eligible.append(key)
        for profile in item['profiles']:
            scores.setdefault(tuple(profile['reserve']),[]).append(sum(profile['counts']))
    plans=[]
    if eligible:
        for cap in range(len(costs)+1):
            ranked=[(-sum(counts),len(ids),ids,counts) for ids,counts in scores.items() if len(ids)<=cap]
            best=min(ranked)[:2]
            winners=[dict(reserve=list(ids),counts=counts) for score,size,ids,counts in sorted(ranked)
                     if (score,size)==best]
            informed=sum(item['budgets'][cap]['covered'] for item in portfolios if item['profiles'])
            plans.append(dict(covered=-best[0],informed=informed,gap=informed+best[0],options=winners))
    shared=dict(eligible=eligible,excluded=excluded,total=len(eligible)*(1<<len(costs)),budgets=plans)
    duo=[]
    for cap,base in enumerate(plans):
        single=tuple(base['options'][0]['reserve'])
        best=(-base['covered'],1,len(single),(single,))
        if base['gap']:
            allowed=sorted(key for key in scores if len(key)<=cap)
            for x,y in combinations(allowed,2):
                amount=sum(map(max,scores[x],scores[y]))
                best=min(best,(-amount,2,len(x)+len(y),(x,y)))
        menu=best[-1]
        columns=list(zip(*(scores[r] for r in menu)))
        counts=[max(col) for col in columns]
        choices=[col.index(max(col)) for col in columns]
        duo.append(dict(menu=list(map(list,menu)),choices=choices,counts=counts,
                        covered=-best[0],gain=-best[0]-base['covered'],gap=base['informed']+best[0]))
    return dict(duo=duo,shared=shared,portfolios=portfolios,coverage=coverage,safeguards=safeguards,restorations=restorations,preparations=preparations,covers=covers,hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})


def previous_shared_request(data):
    key='charge_loss_fork_shared'
    if type(data) is not dict or key not in data:
        return previous_portfolio_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_shared_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_shared_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_shared(sides,allowance,cap,limit)]


def fork_shared(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    portfolios=[]
    coverage=[]
    safeguards=[]
    restorations=[]
    preparations=[]
    covers=[]
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in range(2,len(costs)+1):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        all_candidates=candidates
        candidates=[v for v in candidates if v[2]<=3]
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in all_candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min((x for x in ranking if x[2]<=3),default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        qualifying=[]
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            if max(gaps)<=0:
                qualifying.append((size,ids,steps,profile))
            if size>3:
                continue
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        minimal=[]
        for _,members,_,_ in sorted(qualifying):
            if not any(set(prior)<=set(members) for prior in minimal):
                minimal.append(members)
        essential=[j for j in range(1,len(costs)+1) if minimal and all(j in row for row in minimal)]
        without=[next((row for row in minimal if j not in row),None) for j in range(1,len(costs)+1)]
        repairs=[]
        if minimal:
            for mask in range(1<<len(costs)):
                needs={tuple(j for j in row if mask & (1<<(j-1))) for row in minimal}
                length=min(map(len,needs))
                repairs.append([list(row) for row in sorted(needs) if len(row)==length])
        blockers=[]
        guarantees=[]
        if repairs:
            n=len(costs)
            subsets=[list(c) for size in range(n+1) for c in combinations(range(1,n+1),size)]
            for subset in subsets:
                mask=sum(1<<(i-1) for i in subset)
                if repairs[mask]!=[[]] and not any(set(b)<=set(subset) for b in blockers):
                    blockers.append(subset)
            for k in range(n+1):
                ties=[]
                for reserved in subsets:
                    if ties and len(reserved)>len(ties[0]):
                        break
                    if all(not set(reserved).isdisjoint(b) for b in blockers if len(b)<=k):
                        ties.append(reserved)
                guarantees.append(dict(limit=k,reservations=ties))
        profiles=[]
        fixed=[]
        rows_by_loss=[]
        if repairs:
            buckets=[[] for _ in range(n+1)]
            for mask in range(1<<n):
                buckets[mask.bit_count()].append(mask)
            by_mask=[[] for _ in repairs]
            ready=[not entry[0] for entry in repairs]
            for k,outages in enumerate(buckets):
                budgets=[]
                best=-1
                for size,group in enumerate(buckets):
                    winners=[]
                    for reserved in group:
                        score=sum(ready[d & ~reserved] for d in outages)
                        by_mask[reserved].append(score)
                        if score>best:
                            best=score
                            winners=[]
                        if score==best:
                            winners.append([i+1 for i in range(n) if reserved>>i&1])
                    if budgets and best==budgets[-1]['covered']:
                        budgets.append(budgets[-1])
                    else:
                        budgets.append(dict(covered=best,reservations=sorted(winners)))
                rows_by_loss.append(dict(affected=k,total=len(outages),budgets=budgets))
            for members in subsets:
                mask=sum(1<<(j-1) for j in members)
                profiles.append(dict(reserve=members,counts=by_mask[mask]))
            for cap in range(n+1):
                ranks=[(-sum(v['counts']),len(v['reserve']),v['reserve']) for v in profiles if len(v['reserve'])<=cap]
                neg,size,_=min(ranks)
                tied=[r for score,l,r in ranks if score==neg and l==size]
                informed=sum(row['budgets'][cap]['covered'] for row in rows_by_loss)
                fixed.append(dict(covered=-neg,informed=informed,gap=informed+neg,reservations=tied))
        portfolios.append(dict(low=lo,high=hi,profiles=profiles,budgets=fixed))
        coverage.append(dict(low=lo,high=hi,rows=rows_by_loss))
        safeguards.append(dict(low=lo,high=hi,blockers=blockers,plans=guarantees))
        restorations.append(dict(low=lo,high=hi,repairs=repairs))
        preparations.append(dict(low=lo,high=hi,sets=minimal,essential=essential,without=without))
        _,chosen,schedule,record=min(qualifying,default=(0,None,[],[]))
        covers.append(dict(low=lo,high=hi,shortlist=chosen,schedule=schedule,
                           profile=[dict(limit=v['limit'],worst=v['worst'],optimum=v['optimum'],
                                         margin=-v['regret'],witness=v['witness']) for v in record]))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    eligible=[]
    excluded=[]
    scores={}
    for item in portfolios:
        key=[item['low'],item['high']]
        if not item['profiles']:
            excluded.append(key)
            continue
        eligible.append(key)
        for profile in item['profiles']:
            scores.setdefault(tuple(profile['reserve']),[]).append(sum(profile['counts']))
    plans=[]
    if eligible:
        for cap in range(len(costs)+1):
            ranked=[(-sum(counts),len(ids),ids,counts) for ids,counts in scores.items() if len(ids)<=cap]
            best=min(ranked)[:2]
            winners=[dict(reserve=list(ids),counts=counts) for score,size,ids,counts in sorted(ranked)
                     if (score,size)==best]
            informed=sum(item['budgets'][cap]['covered'] for item in portfolios if item['profiles'])
            plans.append(dict(covered=-best[0],informed=informed,gap=informed+best[0],options=winners))
    shared=dict(eligible=eligible,excluded=excluded,total=len(eligible)*(1<<len(costs)),budgets=plans)
    return dict(shared=shared,portfolios=portfolios,coverage=coverage,safeguards=safeguards,restorations=restorations,preparations=preparations,covers=covers,hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})


def previous_portfolio_request(data):
    key='charge_loss_fork_portfolio'
    if type(data) is not dict or key not in data:
        return previous_coverage_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_portfolio_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_portfolio_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_portfolio(sides,allowance,cap,limit)]


def fork_portfolio(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    portfolios=[]
    coverage=[]
    safeguards=[]
    restorations=[]
    preparations=[]
    covers=[]
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in range(2,len(costs)+1):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        all_candidates=candidates
        candidates=[v for v in candidates if v[2]<=3]
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in all_candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min((x for x in ranking if x[2]<=3),default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        qualifying=[]
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            if max(gaps)<=0:
                qualifying.append((size,ids,steps,profile))
            if size>3:
                continue
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        minimal=[]
        for _,members,_,_ in sorted(qualifying):
            if not any(set(prior)<=set(members) for prior in minimal):
                minimal.append(members)
        essential=[j for j in range(1,len(costs)+1) if minimal and all(j in row for row in minimal)]
        without=[next((row for row in minimal if j not in row),None) for j in range(1,len(costs)+1)]
        repairs=[]
        if minimal:
            for mask in range(1<<len(costs)):
                needs={tuple(j for j in row if mask & (1<<(j-1))) for row in minimal}
                length=min(map(len,needs))
                repairs.append([list(row) for row in sorted(needs) if len(row)==length])
        blockers=[]
        guarantees=[]
        if repairs:
            n=len(costs)
            subsets=[list(c) for size in range(n+1) for c in combinations(range(1,n+1),size)]
            for subset in subsets:
                mask=sum(1<<(i-1) for i in subset)
                if repairs[mask]!=[[]] and not any(set(b)<=set(subset) for b in blockers):
                    blockers.append(subset)
            for k in range(n+1):
                ties=[]
                for reserved in subsets:
                    if ties and len(reserved)>len(ties[0]):
                        break
                    if all(not set(reserved).isdisjoint(b) for b in blockers if len(b)<=k):
                        ties.append(reserved)
                guarantees.append(dict(limit=k,reservations=ties))
        profiles=[]
        fixed=[]
        rows_by_loss=[]
        if repairs:
            buckets=[[] for _ in range(n+1)]
            for mask in range(1<<n):
                buckets[mask.bit_count()].append(mask)
            by_mask=[[] for _ in repairs]
            ready=[not entry[0] for entry in repairs]
            for k,outages in enumerate(buckets):
                budgets=[]
                best=-1
                for size,group in enumerate(buckets):
                    winners=[]
                    for reserved in group:
                        score=sum(ready[d & ~reserved] for d in outages)
                        by_mask[reserved].append(score)
                        if score>best:
                            best=score
                            winners=[]
                        if score==best:
                            winners.append([i+1 for i in range(n) if reserved>>i&1])
                    if budgets and best==budgets[-1]['covered']:
                        budgets.append(budgets[-1])
                    else:
                        budgets.append(dict(covered=best,reservations=sorted(winners)))
                rows_by_loss.append(dict(affected=k,total=len(outages),budgets=budgets))
            for members in subsets:
                mask=sum(1<<(j-1) for j in members)
                profiles.append(dict(reserve=members,counts=by_mask[mask]))
            for cap in range(n+1):
                ranks=[(-sum(v['counts']),len(v['reserve']),v['reserve']) for v in profiles if len(v['reserve'])<=cap]
                neg,size,_=min(ranks)
                tied=[r for score,l,r in ranks if score==neg and l==size]
                informed=sum(row['budgets'][cap]['covered'] for row in rows_by_loss)
                fixed.append(dict(covered=-neg,informed=informed,gap=informed+neg,reservations=tied))
        portfolios.append(dict(low=lo,high=hi,profiles=profiles,budgets=fixed))
        coverage.append(dict(low=lo,high=hi,rows=rows_by_loss))
        safeguards.append(dict(low=lo,high=hi,blockers=blockers,plans=guarantees))
        restorations.append(dict(low=lo,high=hi,repairs=repairs))
        preparations.append(dict(low=lo,high=hi,sets=minimal,essential=essential,without=without))
        _,chosen,schedule,record=min(qualifying,default=(0,None,[],[]))
        covers.append(dict(low=lo,high=hi,shortlist=chosen,schedule=schedule,
                           profile=[dict(limit=v['limit'],worst=v['worst'],optimum=v['optimum'],
                                         margin=-v['regret'],witness=v['witness']) for v in record]))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    return dict(portfolios=portfolios,coverage=coverage,safeguards=safeguards,restorations=restorations,preparations=preparations,covers=covers,hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})


def previous_coverage_request(data):
    key='charge_loss_fork_coverage'
    if type(data) is not dict or key not in data:
        return previous_safeguard_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_coverage_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_coverage_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_coverage(sides,allowance,cap,limit)]


def fork_coverage(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    coverage=[]
    safeguards=[]
    restorations=[]
    preparations=[]
    covers=[]
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in range(2,len(costs)+1):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        all_candidates=candidates
        candidates=[v for v in candidates if v[2]<=3]
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in all_candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min((x for x in ranking if x[2]<=3),default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        qualifying=[]
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            if max(gaps)<=0:
                qualifying.append((size,ids,steps,profile))
            if size>3:
                continue
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        minimal=[]
        for _,members,_,_ in sorted(qualifying):
            if not any(set(prior)<=set(members) for prior in minimal):
                minimal.append(members)
        essential=[j for j in range(1,len(costs)+1) if minimal and all(j in row for row in minimal)]
        without=[next((row for row in minimal if j not in row),None) for j in range(1,len(costs)+1)]
        repairs=[]
        if minimal:
            for mask in range(1<<len(costs)):
                needs={tuple(j for j in row if mask & (1<<(j-1))) for row in minimal}
                length=min(map(len,needs))
                repairs.append([list(row) for row in sorted(needs) if len(row)==length])
        blockers=[]
        guarantees=[]
        if repairs:
            n=len(costs)
            subsets=[list(c) for size in range(n+1) for c in combinations(range(1,n+1),size)]
            for subset in subsets:
                mask=sum(1<<(i-1) for i in subset)
                if repairs[mask]!=[[]] and not any(set(b)<=set(subset) for b in blockers):
                    blockers.append(subset)
            for k in range(n+1):
                ties=[]
                for reserved in subsets:
                    if ties and len(reserved)>len(ties[0]):
                        break
                    if all(not set(reserved).isdisjoint(b) for b in blockers if len(b)<=k):
                        ties.append(reserved)
                guarantees.append(dict(limit=k,reservations=ties))
        rows_by_loss=[]
        if repairs:
            buckets=[[] for _ in range(n+1)]
            for mask in range(1<<n):
                buckets[mask.bit_count()].append(mask)
            ready=[not entry[0] for entry in repairs]
            for k,outages in enumerate(buckets):
                budgets=[]
                best=-1
                for size,group in enumerate(buckets):
                    winners=[]
                    for reserved in group:
                        score=sum(ready[d & ~reserved] for d in outages)
                        if score>best:
                            best=score
                            winners=[]
                        if score==best:
                            winners.append([i+1 for i in range(n) if reserved>>i&1])
                    if budgets and best==budgets[-1]['covered']:
                        budgets.append(budgets[-1])
                    else:
                        budgets.append(dict(covered=best,reservations=sorted(winners)))
                rows_by_loss.append(dict(affected=k,total=len(outages),budgets=budgets))
        coverage.append(dict(low=lo,high=hi,rows=rows_by_loss))
        safeguards.append(dict(low=lo,high=hi,blockers=blockers,plans=guarantees))
        restorations.append(dict(low=lo,high=hi,repairs=repairs))
        preparations.append(dict(low=lo,high=hi,sets=minimal,essential=essential,without=without))
        _,chosen,schedule,record=min(qualifying,default=(0,None,[],[]))
        covers.append(dict(low=lo,high=hi,shortlist=chosen,schedule=schedule,
                           profile=[dict(limit=v['limit'],worst=v['worst'],optimum=v['optimum'],
                                         margin=-v['regret'],witness=v['witness']) for v in record]))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    return dict(coverage=coverage,safeguards=safeguards,restorations=restorations,preparations=preparations,covers=covers,hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})


def previous_safeguard_request(data):
    key='charge_loss_fork_safeguard'
    if type(data) is not dict or key not in data:
        return previous_restore_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_safeguard_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_safeguard_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_safeguard(sides,allowance,cap,limit)]


def fork_safeguard(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    safeguards=[]
    restorations=[]
    preparations=[]
    covers=[]
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in range(2,len(costs)+1):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        all_candidates=candidates
        candidates=[v for v in candidates if v[2]<=3]
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in all_candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min((x for x in ranking if x[2]<=3),default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        qualifying=[]
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            if max(gaps)<=0:
                qualifying.append((size,ids,steps,profile))
            if size>3:
                continue
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        minimal=[]
        for _,members,_,_ in sorted(qualifying):
            if not any(set(prior)<=set(members) for prior in minimal):
                minimal.append(members)
        essential=[j for j in range(1,len(costs)+1) if minimal and all(j in row for row in minimal)]
        without=[next((row for row in minimal if j not in row),None) for j in range(1,len(costs)+1)]
        repairs=[]
        if minimal:
            for mask in range(1<<len(costs)):
                needs={tuple(j for j in row if mask & (1<<(j-1))) for row in minimal}
                length=min(map(len,needs))
                repairs.append([list(row) for row in sorted(needs) if len(row)==length])
        blockers=[]
        guarantees=[]
        if repairs:
            n=len(costs)
            subsets=[list(c) for size in range(n+1) for c in combinations(range(1,n+1),size)]
            for subset in subsets:
                mask=sum(1<<(i-1) for i in subset)
                if repairs[mask]!=[[]] and not any(set(b)<=set(subset) for b in blockers):
                    blockers.append(subset)
            for k in range(n+1):
                ties=[]
                for reserved in subsets:
                    if ties and len(reserved)>len(ties[0]):
                        break
                    if all(not set(reserved).isdisjoint(b) for b in blockers if len(b)<=k):
                        ties.append(reserved)
                guarantees.append(dict(limit=k,reservations=ties))
        safeguards.append(dict(low=lo,high=hi,blockers=blockers,plans=guarantees))
        restorations.append(dict(low=lo,high=hi,repairs=repairs))
        preparations.append(dict(low=lo,high=hi,sets=minimal,essential=essential,without=without))
        _,chosen,schedule,record=min(qualifying,default=(0,None,[],[]))
        covers.append(dict(low=lo,high=hi,shortlist=chosen,schedule=schedule,
                           profile=[dict(limit=v['limit'],worst=v['worst'],optimum=v['optimum'],
                                         margin=-v['regret'],witness=v['witness']) for v in record]))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    return dict(safeguards=safeguards,restorations=restorations,preparations=preparations,covers=covers,hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})


def previous_restore_request(data):
    key='charge_loss_fork_restore'
    if type(data) is not dict or key not in data:
        return previous_options_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_restore_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_restore_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_restore(sides,allowance,cap,limit)]


def fork_restore(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    restorations=[]
    preparations=[]
    covers=[]
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in range(2,len(costs)+1):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        all_candidates=candidates
        candidates=[v for v in candidates if v[2]<=3]
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in all_candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min((x for x in ranking if x[2]<=3),default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        qualifying=[]
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            if max(gaps)<=0:
                qualifying.append((size,ids,steps,profile))
            if size>3:
                continue
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        minimal=[]
        for _,members,_,_ in sorted(qualifying):
            if not any(set(prior)<=set(members) for prior in minimal):
                minimal.append(members)
        essential=[j for j in range(1,len(costs)+1) if minimal and all(j in row for row in minimal)]
        without=[next((row for row in minimal if j not in row),None) for j in range(1,len(costs)+1)]
        repairs=[]
        if minimal:
            for mask in range(1<<len(costs)):
                needs={tuple(j for j in row if mask & (1<<(j-1))) for row in minimal}
                length=min(map(len,needs))
                repairs.append([list(row) for row in sorted(needs) if len(row)==length])
        restorations.append(dict(low=lo,high=hi,repairs=repairs))
        preparations.append(dict(low=lo,high=hi,sets=minimal,essential=essential,without=without))
        _,chosen,schedule,record=min(qualifying,default=(0,None,[],[]))
        covers.append(dict(low=lo,high=hi,shortlist=chosen,schedule=schedule,
                           profile=[dict(limit=v['limit'],worst=v['worst'],optimum=v['optimum'],
                                         margin=-v['regret'],witness=v['witness']) for v in record]))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    return dict(restorations=restorations,preparations=preparations,covers=covers,hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})


def previous_options_request(data):
    key='charge_loss_fork_options'
    if type(data) is not dict or key not in data:
        return previous_cover_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_options_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_options_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_options(sides,allowance,cap,limit)]


def fork_options(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    preparations=[]
    covers=[]
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in range(2,len(costs)+1):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        all_candidates=candidates
        candidates=[v for v in candidates if v[2]<=3]
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in all_candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min((x for x in ranking if x[2]<=3),default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        qualifying=[]
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            if max(gaps)<=0:
                qualifying.append((size,ids,steps,profile))
            if size>3:
                continue
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        minimal=[]
        for _,members,_,_ in sorted(qualifying):
            if not any(set(prior)<=set(members) for prior in minimal):
                minimal.append(members)
        essential=[j for j in range(1,len(costs)+1) if minimal and all(j in row for row in minimal)]
        without=[next((row for row in minimal if j not in row),None) for j in range(1,len(costs)+1)]
        preparations.append(dict(low=lo,high=hi,sets=minimal,essential=essential,without=without))
        _,chosen,schedule,record=min(qualifying,default=(0,None,[],[]))
        covers.append(dict(low=lo,high=hi,shortlist=chosen,schedule=schedule,
                           profile=[dict(limit=v['limit'],worst=v['worst'],optimum=v['optimum'],
                                         margin=-v['regret'],witness=v['witness']) for v in record]))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    return dict(preparations=preparations,covers=covers,hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})


def previous_cover_request(data):
    key='charge_loss_fork_cover'
    if type(data) is not dict or key not in data:
        return previous_hedge_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_cover_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_cover_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_cover(sides,allowance,cap,limit)]


def fork_cover(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    covers=[]
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in range(2,len(costs)+1):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        all_candidates=candidates
        candidates=[v for v in candidates if v[2]<=3]
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in all_candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min((x for x in ranking if x[2]<=3),default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        qualifying=[]
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            if max(gaps)<=0:
                qualifying.append((size,ids,steps,profile))
            if size>3:
                continue
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        _,chosen,schedule,record=min(qualifying,default=(0,None,[],[]))
        covers.append(dict(low=lo,high=hi,shortlist=chosen,schedule=schedule,
                           profile=[dict(limit=v['limit'],worst=v['worst'],optimum=v['optimum'],
                                         margin=-v['regret'],witness=v['witness']) for v in record]))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    return dict(covers=covers,hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})


def previous_hedge_request(data):
    key='charge_loss_fork_hedge'
    if type(data) is not dict or key not in data:
        return previous_switch_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_hedge_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_hedge_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_hedge(sides,allowance,cap,limit)]


def fork_hedge(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    hedges=[]
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in (2,3):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min(ranking,default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
        choices=[]
        for group in zip(*rankings):
            _,peak,size,ids,_,steps=group[0]
            profile=[]
            for plan,(loss,_,_,_,path,_) in zip(plans,group):
                optimum=plan['worst']
                profile.append(dict(limit=plan['limit'],worst=loss,optimum=optimum,
                                    regret=loss-optimum,witness=path))
            gaps=[v['regret'] for v in profile]
            choices.append((max(gaps),sum(gaps),peak,size,ids,steps,profile))
        maximum,total,peak,_,ids,steps,profile=min(choices,default=(None,None,None,0,None,[],[]))
        hedges.append(dict(low=lo,high=hi,shortlist=ids,max_regret=maximum,total_regret=total,
                           peak=peak,schedule=steps,profile=profile))
    return dict(hedges=hedges,switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})


def previous_switch_request(data):
    key='charge_loss_fork_switch'
    if type(data) is not dict or key not in data:
        return previous_series_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[switch_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def switch_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_switch(sides,allowance,cap,limit)]


def fork_switch(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    switches=[]
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in (2,3):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
        rankings=[[] for _ in range(hi-lo+1)]
        for peak,_,size,ids,steps in candidates:
            states={(None,0):(0,[])}
            for step in steps:
                after={}
                for (last,used),(negative,path) in states.items():
                    for blocked in [0]+ids:
                        consumed=used+int(last is not None and blocked!=last)
                        loss=step['regret'] if blocked==step['primary'] else step['normal']
                        key=(blocked,consumed)
                        candidate=(negative-loss,path+[blocked])
                        if key not in after or candidate<after[key]:
                            after[key]=candidate
                states=after
            for limit,ranking in enumerate(rankings):
                neg,path=min(value for (_,used),value in states.items() if used<=limit)
                ranking.append((-neg,peak,size,ids,path,steps))
        plans=[]
        for limit,ranking in enumerate(rankings):
            worst,peak,_,ids,path,steps=min(ranking,default=(None,None,0,None,[],[]))
            plans.append(dict(limit=limit,worst=worst,peak=peak,shortlist=ids,witness=path,schedule=steps))
        switches.append(dict(low=lo,high=hi,plans=plans))
    return dict(switches=switches,series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})


def previous_series_request(data):
    key='charge_loss_fork_series'
    if type(data) is not dict or key not in data:
        return previous_standby_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[series_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def series_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_series(sides,allowance,cap,limit)]


def fork_series(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    series=[]
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in (2,3):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
        options=[]
        for changing,changing_sum,size,ids,steps in candidates:
            penalties={j:0 for j in ids}
            base=0
            for step in steps:
                base+=step['normal']
                penalties[step['primary']]+=step['regret']-step['normal']
            maximum=base+max(penalties.values())
            scenarios=[]
            for j in [0]+ids:
                starts=[s['alternate'] if j==s['primary'] else s['primary'] for s in steps]
                scenarios.append(dict(blocked=j,starts=starts,total=base+penalties.get(j,0)))
            options.append((maximum,changing,size,ids,changing_sum,scenarios))
        fixed,peak,_,ids,changing_sum,scenarios=min(options,default=(None,None,0,None,None,[]))
        series.append(dict(low=lo,high=hi,shortlist=ids,fixed=fixed,peak=peak,
                           changing=changing_sum,scenarios=scenarios))
    return dict(series=series,standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})


def previous_standby_request(data):
    key='charge_loss_fork_standby'
    if type(data) is not dict or key not in data:
        return previous_backup_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[standby_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def standby_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_standby(sides,allowance,cap,limit)]


def fork_standby(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    standby=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        candidates=[]
        for size in (2,3):
            for group in combinations(costs,size):
                schedule=[]
                for w in range(lo,hi+1):
                    options=sorted((x['counts'][w-2]['regret'],x['source']) for x in group
                                   if x['counts'][w-2]['plan'] is not None)
                    if len(options)<2:
                        break
                    (normal,primary),(loss,alternate)=options[:2]
                    schedule.append(dict(required=w,primary=primary,alternate=alternate,
                                         normal=normal,regret=loss))
                else:
                    losses=[x['regret'] for x in schedule]
                    candidates.append((max(losses),sum(losses),size,[x['source'] for x in group],schedule))
        worst,total,_,shortlist,schedule=min(candidates,default=(None,None,0,None,[]))
        standby.append(dict(low=lo,high=hi,shortlist=shortlist,worst=worst,total=total,schedule=schedule))
    return dict(standby=standby,backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})


def previous_backup_request(data):
    key='charge_loss_fork_backup'
    if type(data) is not dict or key not in data:
        return previous_cost_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[backup_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def backup_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_backup(sides,allowance,cap,limit)]


def fork_backup(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    from itertools import combinations
    backups=[]
    for interval in ranges:
        a,b=interval['low'],interval['high']
        best_choice=None
        for size in (1,2):
            for subset in combinations(costs,size):
                schedule=[]
                for w in range(a,b+1):
                    choices=[(x['counts'][w-2]['regret'],x['source']) for x in subset
                             if x['counts'][w-2]['plan'] is not None]
                    if not choices:
                        break
                    loss,first=min(choices)
                    schedule.append(dict(required=w,source=first,regret=loss))
                else:
                    values=[step['regret'] for step in schedule]
                    rank=(max(values),sum(values),size,[x['source'] for x in subset])
                    if best_choice is None or rank<best_choice[0]:
                        best_choice=rank,schedule
        rank,steps=best_choice or ((None,None,0,None),[])
        backups.append(dict(low=a,high=b,shortlist=rank[3],worst=rank[0],total=rank[1],schedule=steps))
    return dict(backups=backups,first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})


def previous_cost_request(data):
    key='charge_loss_fork_cost'
    if type(data) is not dict or key not in data:
        return previous_bounds_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[firstcost_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def firstcost_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_cost(sides,allowance,cap,limit)]


def fork_cost(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    costs=[]
    for source in range(1,len(pools[0][0])+1):
        by_count=[]
        for original in rows:
            width=original['required']
            plan=select(width,(source,))
            regret=None if plan is None else original['guaranteed']-plan['guaranteed']
            by_count.append(dict(required=width,regret=regret,plan=plan))
        costs.append(dict(source=source,counts=by_count))
    recommendations=[]
    for interval in ranges:
        lo,hi=interval['low'],interval['high']
        scores={}
        for entry in costs:
            losses=[c['regret'] for c in entry['counts'][lo-2:hi-1]]
            if None not in losses:
                scores[entry['source']]=(max(losses),sum(losses))
        rank=min(scores.values(),default=None)
        recommendations.append(dict(low=lo,high=hi,sources=[j for j,v in scores.items() if v==rank],
                                    worst=None if rank is None else rank[0],
                                    total=None if rank is None else rank[1]))
    return dict(first_costs=costs,recommendations=recommendations,ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})


def previous_bounds_request(data):
    key='charge_loss_fork_range'
    if type(data) is not dict or key not in data:
        return previous_joint_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[bounds_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def bounds_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_range(sides,allowance,cap,limit)]


def fork_range(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    ranges=[]
    for lo in range(2,len(rows)+2):
        choices=possible[lo-2].copy()
        for hi in range(lo,len(rows)+2):
            choices.intersection_update(possible[hi-2])
            def plan_for(prior):
                initial=min((p for p in choices if p[:len(prior)]==prior),
                            key=lambda p:(-len(p),p))
                plans=[dict(required=w,**select(w,initial)) for w in range(lo,hi+1)]
                return dict(start=list(initial),aligned=plans)
            ranges.append(dict(low=lo,high=hi,fresh=plan_for(()),continued=plan_for(start)))
    return dict(ranges=ranges,start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})


def previous_joint_request(data):
    key='charge_loss_fork_start'
    if type(data) is not dict or key not in data:
        return previous_breadth_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[joint_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def joint_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_start(sides,allowance,cap,limit)]


def fork_start(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    possible=[]
    def select(width,start=None):
        candidates=[]
        for p,options in best.items():
            if len(options)<width or (start is not None and p[:len(start)]!=start):
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        if start is None:
            possible.append({q[:k] for score,_,_,q,_ in candidates if score==neg
                             for k in range(len(q)+1)})
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    start=min(set.intersection(*possible),key=lambda q:(-len(q),q))
    aligned=[dict(required=w,**select(w,start)) for w in range(2,len(rows)+2)]
    return dict(start=list(start),aligned=aligned,widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})


def previous_breadth_request(data):
    key='charge_loss_fork_width'
    if type(data) is not dict or key not in data:
        return previous_robust_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[breadth_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def breadth_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_width(sides,allowance,cap,limit)]


def fork_width(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    def select(width):
        candidates=[]
        for p,options in best.items():
            if len(options)<width:
                continue
            threshold=sorted(v[0] for v in options.values())[width-1]
            keys=sorted(j for j,v in options.items() if v[0]<=threshold)
            candidates.append((threshold,-len(p),-len(keys),p,keys))
        if not candidates:
            return None
        neg,_,_,p,keys=min(candidates)
        branches=[[],[]]
        horizons=[]
        for j in keys:
            common=best[p][j][1]
            for i,orders in enumerate(groups[p+(j,)]):
                branches[i].append([j,len(orders),list(orders[0])])
            horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                                 plans=[list(side[0]) for side in groups[common]]))
        return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)
    rows=[]
    for width in range(2,len(pools[0][0])+1):
        plan=select(width)
        if plan is None:
            break
        rows.append(dict(required=width,**plan))
    if not rows:
        return None
    return dict(widths=rows,**{k:v for k,v in rows[0].items() if k!="required"})


def previous_robust_request(data):
    key='charge_loss_fork_guarantee'
    if type(data) is not dict or key not in data:
        return previous_horizon_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[robust_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def robust_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_guarantee(sides,allowance,cap,limit)]


def fork_guarantee(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for i,pool in enumerate(pools):
        for order in pool:
            for k in range(1,len(order)+1):
                groups.setdefault(order[:k],[[],[]])[i].append(order)
    best={}
    for seq,(a,b) in groups.items():
        if a and b:
            for k,source in enumerate(seq):
                options=best.setdefault(seq[:k],{})
                rank=(-len(seq),seq)
                if source not in options or rank<options[source]:
                    options[source]=rank
    candidates=[]
    for p,options in best.items():
        if len(options)<2:
            continue
        second=sorted(v[0] for v in options.values())[1]
        keys=sorted(j for j,v in options.items() if v[0]<=second)
        candidates.append((second,-len(p),-len(keys),p,keys))
    if not candidates:
        return None
    neg,_,_,p,keys=min(candidates)
    branches=[[],[]]
    horizons=[]
    for j in keys:
        common=best[p][j][1]
        for i,orders in enumerate(groups[p+(j,)]):
            branches[i].append([j,len(orders),list(orders[0])])
        horizons.append(dict(source=j,common=list(common),additional=len(common)-len(p)-1,
                             plans=[list(side[0]) for side in groups[common]]))
    return dict(prefix=list(p),guaranteed=-neg,branches=branches,horizons=horizons)


def previous_horizon_request(data):
    key='charge_loss_fork_horizon'
    if type(data) is not dict or key not in data:
        return previous_mutual_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[horizon_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def horizon_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fork_horizon(sides,allowance,cap,limit)]


def fork_horizon(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    result=shared_fork(sides,goal,cap,allowance)
    if result is None:
        return None
    start=tuple(result["prefix"])
    k=len(start)+1
    allowed={row[0] for row in result["branches"][0]}
    witnesses={}
    for i,pool in enumerate(pools):
        for order in pool:
            if order[:k-1]!=start or order[k-1] not in allowed:
                continue
            for j in range(k,len(order)+1):
                witnesses.setdefault(order[:j],{}).setdefault(i,order)
    result["horizons"]=[]
    for source in sorted(allowed):
        common=min((p for p,w in witnesses.items() if p[k-1]==source and len(w)==2),
                   key=lambda p:(-len(p),p))
        result["horizons"].append(dict(source=source,common=list(common),
            additional=len(common)-k,plans=[list(witnesses[common][i]) for i in range(2)]))
    return result


def previous_mutual_request(data):
    key='charge_loss_shared_fork'
    if type(data) is not dict or key not in data:
        return previous_fork_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[mutual_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def mutual_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,shared_fork(sides,allowance,cap,limit)]


def shared_fork(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for model,pool in enumerate(pools):
        for order in pool:
            for k,nxt in enumerate(order):
                bucket=groups.setdefault(order[:k],[{},{}])[model]
                branch=bucket.setdefault(nxt,[nxt,0,list(order)])
                branch[1]+=1
    eligible=[]
    for p,pair in groups.items():
        keys=pair[0].keys() & pair[1].keys()
        if len(keys)>=2:
            floor=min(side[j][1] for side in pair for j in keys)
            eligible.append((-len(p),-len(keys),-floor,p))
    if not eligible:
        return None
    p=min(eligible)[-1]
    left,right=groups[p]
    keys=sorted(left.keys() & right.keys())
    return dict(prefix=list(p),branches=[[side[j] for j in keys] for side in (left,right)])


def previous_fork_request(data):
    key='charge_loss_prefix_fork'
    if type(data) is not dict or key not in data:
        return previous_path_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fork_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def fork_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,prefix_fork(sides,allowance,cap,limit)]


def prefix_fork(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for model,pool in enumerate(pools):
        for order in pool:
            for k,nxt in enumerate(order):
                bucket=groups.setdefault(order[:k],[{},{}])[model]
                branch=bucket.setdefault(nxt,[nxt,0,list(order)])
                branch[1]+=1
    eligible=[]
    for p,pair in groups.items():
        choices=min(map(len,pair))
        if choices>=2:
            count=min(sum(row[1] for row in side.values()) for side in pair)
            eligible.append((-len(p),-choices,-count,p))
    if not eligible:
        return None
    p=min(eligible)[-1]
    return dict(prefix=list(p),branches=[list(side.values()) for side in groups[p]])


def previous_path_request(data):
    key='charge_loss_prefix_path'
    if type(data) is not dict or key not in data:
        return previous_reserve_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[path_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def path_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,prefix_path(sides,allowance,cap,limit)]


def prefix_path(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    groups={}
    for model,pool in enumerate(pools):
        for order in pool:
            for k in range(len(order)+1):
                groups.setdefault(order[:k],[[],[]])[model].append(order)
    valid=[p for p,(a,b) in groups.items() if a and b]
    depth=max(map(len,valid))
    def rank(p):
        floor_sum=pair_sum=0
        for k in range(1,depth+1):
            a,b=map(len,groups[p[:k]])
            floor_sum+=min(a,b)
            pair_sum+=a*b
        return -floor_sum,-pair_sum,p
    chosen=min((p for p in valid if len(p)==depth),key=rank)
    path=[]
    for k in range(depth+1):
        p=chosen[:k]
        sizes=list(map(len,groups[p]))
        path.append(dict(prefix=list(p),counts=sizes,guaranteed=min(sizes),
                         alternatives=[[list(o) for o in side[:2]] for side in groups[p]]))
    return path


def previous_reserve_request(data):
    key='charge_loss_prefix_reserve'
    if type(data) is not dict or key not in data:
        return previous_prefix_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[reserve_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def reserve_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,prefix_reserve(sides,allowance,cap,limit)]


def prefix_reserve(sides,goal,cap,allowance):
    from fractions import Fraction as F
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if len(pools)!=2 or not all(pools):
        return None
    profile=[]
    for length in range(len(pools[0][0])+1):
        groups={}
        for model,pool in enumerate(pools):
            for order in pool:
                groups.setdefault(order[:length],[[],[]])[model].append(order)
        feasible=[p for p,(u,v) in groups.items() if u and v]
        if not feasible:
            break
        def rank(p):
            a,b=map(len,groups[p])
            return -min(a,b),-a*b,p
        chosen=min(feasible,key=rank)
        lists=groups[chosen]
        sizes=list(map(len,lists))
        profile.append(dict(prefix=list(chosen),counts=sizes,guaranteed=min(sizes),
                            alternatives=[[list(o) for o in side[:2]] for side in lists]))
    return profile


def previous_prefix_request(data):
    key='charge_loss_prefix_choice'
    if type(data) is not dict or key not in data:
        return fixed_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=10:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance,cap,limit=entry
        if (type(cap) is not int or type(masks) is not list or not 0<=cap<=len(masks)
                or type(limit) is not list or len(limit)!=2 or any(type(v) is not int or v<0 for v in limit) or not limit[1]):
            raise ValueError()
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[prefix_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance,cap,limit) for q,masks,scale,costs,events,weights,risk,allowance,cap,limit in queries]] for bad,rows in groups]]


def prefix_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance,cap,limit):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,None]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,prefix_choice(sides,allowance,cap,limit)]


def prefix_choice(sides,goal,cap,allowance):
    from fractions import Fraction as F
    if len(sides)!=2:
        return None
    target=F(*goal)
    limit=F(*allowance)
    pools=[sorted(order for order,(score,loss) in table.items()
                  if score>=target and loss<=limit and sum(i!=j for i,j in enumerate(order,1))<=cap)
           for table in sides]
    if not all(pools):
        return None
    counts=[]
    for length in range(len(pools[0][0])+1):
        index={}
        for order in pools[1]:
            row=index.setdefault(order[:length],[order,0])
            row[1]+=1
        total=0
        for order in pools[0]:
            hit=index.get(order[:length])
            if hit:
                if not total:
                    witness=(order,hit[0])
                    prefix=order[:length]
                total+=hit[1]
        counts.append(total)
    def pair(v):
        return [v.numerator,v.denominator]
    return dict(prefix=list(prefix),pairs_at_least=counts,plans=[
        dict(order=list(order),score=pair(t[order][0]),allowance=pair(t[order][1]))
        for t,order in zip(sides,witness)])


def fixed_request(data):
    key='charge_loss_fixed_order'
    if type(data) is not dict or key not in data:
        return shared_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=8:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance=entry
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[fixed_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance) for q,masks,scale,costs,events,weights,risk,allowance in queries]] for bad,rows in groups]]


def fixed_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,[]]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    sides=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        sides.append({})
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,sides[-1]) if policy['net'] is not None else []

    return [baseline,fixed_frontier(sides,allowance)]


def fixed_frontier(sides,target):
    from fractions import Fraction as F
    def ratio(q):
        return [q.numerator,q.denominator]
    if len(sides)!=2 or not sides[0] or not sides[1]:
        return []
    goal=F(*target)
    ranks=[]
    for order in sorted(sides[0].keys() & sides[1].keys()):
        pair=[side[order] for side in sides]
        score=min(v for v,a in pair)
        moves=sum(j!=i for i,j in enumerate(order,1))
        ranks.append((moves,max(F(0),goal-score),max(a for v,a in pair),-score,order,pair))
    if not ranks:
        return []
    rows=[]
    for cap in range(len(ranks[0][4])+1):
        best={}
        opts=[]
        for m,s,a,negative,order,pair in sorted(ranks,key=lambda t:(max(0,t[0]-cap),*t[1:5],t[0])):
            if any(y<=s and z<=a for y,z in best.items()):
                continue
            best[s]=a
            opts.append(dict(order=list(order),extra_moves=max(0,m-cap),score_cut=ratio(s),
                             allowance=ratio(a),scores=[ratio(v) for v,h in pair],
                             allowances=[ratio(h) for v,h in pair]))
        rows.append(dict(cap=cap,options=opts))
    return rows


def shared_request(data):
    key='charge_loss_shared_budget'
    if type(data) is not dict or key not in data:
        return previous_cap_request(data)
    if 'charge_loss_cap_repair' in data:
        raise ValueError()
    base=dict(data)
    base['charge_loss_cap_repair']=base.pop(key)
    result=previous_cap_request(base)
    for _,group in result[1]:
        for _,models in group:
            if not models: continue
            rows=shared_budget(*(model['repairs'] for model in models))
            for index,model in enumerate(models):
                model['shared_budget']=[dict(cap=cap,options=[
                    dict(extra_moves=m,score_cut=[s.numerator,s.denominator],
                         allowance=[a.numerator,a.denominator],option_index=pair[index])
                    for m,s,a,pair in options]) for cap,options in enumerate(rows)]
    return result


def shared_budget(left,right):
    from fractions import Fraction as F
    def cost(opt):
        return opt['extra_moves'],F(*opt['score_cut']),F(*opt['allowance'])
    if len(left)!=len(right):
        return []
    result=[]
    for x,y in zip(left,right):
        choices={}
        for i,u in enumerate(map(cost,x['options'])):
            for j,v in enumerate(map(cost,y['options'])):
                choices.setdefault(tuple(map(max,u,v)),(i,j))
        frontier=[]
        best={}
        for m,s,a in sorted(choices):
            if any(b<=s and c<=a for b,c in best.items()):
                continue
            best[s]=a
            frontier.append((m,s,a,choices[m,s,a]))
        result.append(frontier)
    return result


def previous_cap_request(data):
    key='charge_loss_cap_repair'
    old='charge_loss_allowance_map'
    if type(data) is not dict or key not in data:
        return soft_cap_request(data)
    if any('charge_loss_'+s in data for s in ('allowance_map','score_target','move_tradeoff','soft_cap')):
        raise ValueError()
    base=dict(data)
    entries=base[old]=base.pop(key)
    result=allowance_map_request(base)
    for bad,group in result[1]:
        for entry,(_,models) in zip(entries,group):
            for model in models:
                maps=model.pop('migrations')
                targets=score_targets(maps,entry[7])
                points=move_tradeoffs(targets)
                model.update(targets=targets,tradeoffs=points,soft_caps=soft_caps(targets,points),
                             repairs=cap_repairs(maps,entry[7]))
    return result


def cap_repairs(maps,target):
    from fractions import Fraction as F
    def pair(v):
        return [v.numerator,v.denominator]
    goal=F(*target)
    candidates=[]
    for row in maps:
        for step in row['steps']:
            plan=step['plan']
            if row['limit']!=plan['moves']:
                continue
            score=F(*plan['saving'])
            candidates.append((F(*step['start']),plan['moves'],max(F(0),goal-score),-score,plan))
    results=[]
    for cap in range(len(maps)):
        # Smaller allowance first. Within a shared allowance, smaller relaxations first.
        ranked=sorted(candidates,key=lambda x:(x[0],max(0,x[1]-cap),x[2],x[3],x[1]))
        best=[None]*len(maps)
        options=[]
        for allowance,moves,loss,negative,plan in ranked:
            extra=max(0,moves-cap)
            if best[extra] is not None and best[extra]<=loss:
                continue
            options.append(dict(extra_moves=extra,score_cut=pair(loss),allowance=pair(allowance),
                                revised_target=pair(goal-loss),plan=plan))
            for k in range(extra,len(best)):
                if best[k] is None or best[k]>loss:
                    best[k]=loss
        results.append(dict(cap=cap,options=options))
    return results


def soft_cap_request(data):
    key='charge_loss_soft_cap'
    old='charge_loss_move_tradeoff'
    if type(data) is not dict or key not in data:
        return move_tradeoff_request(data)
    if old in data:
        raise ValueError()
    base=dict(data)
    base[old]=base.pop(key)
    result=move_tradeoff_request(base)
    for bad,group in result[1]:
        for _,models in group:
            for model in models:
                model['soft_caps']=soft_caps(model['targets'],model['tradeoffs'])
    return result


def soft_caps(targets,points):
    from fractions import Fraction as F
    values=[(p['moves'],F(*p['allowance'])) for p in points]
    rows=[]
    for row in targets:
        cap=row['limit']
        if row['allowance'] is None:
            rows.append(dict(cap=cap,choice=None,penalty=None,ties=[]))
            continue
        allowance=F(*row['allowance'])
        # Later caps may tie the allowance with a different higher-score plan.
        # Use the fewest moves achieving the minimum within the cap.
        moves=min(k for k,b in values if k<=cap and b==allowance)
        rates=[((allowance-b)/(k-cap),k) for k,b in values if k>cap]
        threshold=max([F(0)]+[p for p,k in rates])
        rows.append(dict(cap=cap,choice=moves,penalty=[threshold.numerator,threshold.denominator],
                         ties=[k for p,k in rates if p==threshold]))
    return rows


def move_tradeoff_request(data):
    key='charge_loss_move_tradeoff'
    old='charge_loss_score_target'
    if type(data) is not dict or key not in data:
        return score_target_request(data)
    if old in data:
        raise ValueError()
    base=dict(data)
    base[old]=base.pop(key)
    result=score_target_request(base)
    for bad,group in result[1]:
        for _,models in group:
            for model in models:
                model['tradeoffs']=move_tradeoffs(model['targets'])
    return result


def move_tradeoffs(rows):
    from fractions import Fraction as F
    frontier=[]
    for row in rows:
        if row['allowance'] is None:
            continue
        a=F(*row['allowance'])
        if not frontier or a<frontier[-1][1]:
            frontier.append((row['limit'],a,row['plan']))
    def pair(v):
        return [v.numerator,v.denominator]
    result=[]
    for m,a,plan in frontier:
        low=max([(a-b)/(k-m) for k,b,_ in frontier if k>m]+[F(0)])
        high=min(((b-a)/(m-k) for k,b,_ in frontier if k<m),default=None)
        interval=None
        if high is None or low<=high:
            interval=dict(lower=pair(low),upper=None if high is None else pair(high))
        result.append(dict(moves=m,allowance=pair(a),plan=plan,price_interval=interval))
    return result


def score_target_request(data):
    key='charge_loss_score_target'
    old='charge_loss_allowance_map'
    if type(data) is not dict or key not in data:
        return allowance_map_request(data)
    if old in data:
        raise ValueError()
    base=dict(data)
    entries=base[old]=base.pop(key)
    result=allowance_map_request(base)
    for bad,group in result[1]:
        for entry,(_,models) in zip(entries,group):
            for model in models:
                rows=model.pop('migrations')
                model['targets']=score_targets(rows,entry[7])
    return result


def score_targets(rows,target):
    from fractions import Fraction as F
    goal=F(*target)
    def ratio(x):
        return [x.numerator,x.denominator]
    result=[]
    for row in rows:
        steps=row['steps']
        ceiling=F(*steps[-1]['plan']['saving'])
        previous=None
        match=None
        for step in steps:
            if F(*step['plan']['saving'])>=goal:
                match=step
                break
            previous=step['plan']['saving']
        result.append(dict(limit=row['limit'],target=ratio(goal),ceiling=ratio(ceiling),
                           shortfall=ratio(max(F(0),goal-ceiling)),previous=previous,
                           allowance=match['start'] if match else None,
                           plan=match['plan'] if match else None))
    return result


def allowance_map_request(data):
    key='charge_loss_allowance_map'
    if type(data) is not dict or key not in data:
        return event_guard_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=8:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance=entry
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[allowance_map_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance) for q,masks,scale,costs,events,weights,risk,allowance in queries]] for bad,rows in groups]]


def allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance,collect=None):
    from itertools import permutations
    from fractions import Fraction as F
    positions=tuple(range(1,len(masks)+1))
    # Distinct outage masks can disable the same set of positions.
    patterns={}
    for event,w in sorted(zip(events,weights)):
        disabled=tuple(j for j,m in enumerate(masks) if m & event)
        patterns.setdefault(disabled,[event,0])[1]+=w
    mass=sum(weights)
    scores={}
    for bits in range(1<<len(masks)):
        keep=[v for i,v in gains.items() if not bits & (1<<(i-1))]
        scores[bits]=max(F(0),single+sum(max([F(0)]+[v[x] for v in keep]) for x in (0,1))/2)
    original={e:scores[sum(1<<j for j in subset)] for subset,(e,w) in patterns.items()}
    tolerance=F(*allowance)
    choices=[]
    for order in permutations(positions):
        charges=[costs[i-1][j] for j,i in enumerate(order)]
        if None in charges:
            continue
        fee=F(sum(charges),scale)
        moves=sum(i!=j for i,j in zip(positions,order))
        outcomes=[(scores[sum(1<<(order[j]-1) for j in subset)],e,w)
                  for subset,(e,w) in patterns.items()]
        delta,witness=min((v-fee-original[e],e) for v,e,_ in outcomes)
        worst,failed,_=min(outcomes)
        mean=sum(v*w for v,_,w in outcomes)/mass
        value=(risk*worst+(100-risk)*mean)/100
        candidate=(fee-value,moves,fee,order,failed,worst-fee,mean-fee,delta,witness)
        choices.append((max(F(0),-delta),candidate))
    if collect is not None:
        collect.update({c[3]:(-c[0],t) for t,c in choices})
        return []
    # Equal thresholds are visited in preference order.
    choices.sort()
    curve=[]
    for limit in range(len(masks)+1):
        steps=[]
        best=None
        for threshold,candidate in choices:
            if candidate[1]>limit or (best is not None and candidate>=best):
                continue
            best=candidate
            negative,moves,fee,order,failed,worst,mean,delta,witness=best
            def ratio(x):
                return [x.numerator,x.denominator]
            step=dict(limit=limit,saving=ratio(-negative),moves=moves,order=list(order),
                      outage=failed,min_change=ratio(delta),change_event=witness,
                      worst_net=ratio(worst),mean_net=ratio(mean),cost=ratio(fee),
                      gross=ratio(fee-negative))
            steps.append(dict(start=ratio(threshold),plan=step))
            if threshold<=tolerance:
                selected=step
        curve.append(dict(selected,steps=steps))
    return curve


def allowance_map_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,[]]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    out=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        curve=allowance_map_curve(single,gains,masks,scale,costs,events,weights,risk,allowance) if policy['net'] is not None else []

        out.append(dict(available_policy=policy,migrations=curve))
    return [baseline,out]


def event_guard_request(data):
    key='charge_loss_event_guard'
    if type(data) is not dict or key not in data:
        return risk_mix_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=8:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk,allowance=entry
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        if (type(allowance) is not list or len(allowance)!=2 or
                any(type(x) is not int or x<0 for x in allowance) or not allowance[1]):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[event_guard_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk,allowance) for q,masks,scale,costs,events,weights,risk,allowance in queries]] for bad,rows in groups]]


def event_guard_curve(single,gains,masks,scale,costs,events,weights,risk,allowance):
    from itertools import permutations
    from fractions import Fraction as F
    positions=tuple(range(1,len(masks)+1))
    # Distinct outage masks can disable the same set of positions.
    patterns={}
    for event,w in sorted(zip(events,weights)):
        disabled=tuple(j for j,m in enumerate(masks) if m & event)
        patterns.setdefault(disabled,[event,0])[1]+=w
    mass=sum(weights)
    scores={}
    for bits in range(1<<len(masks)):
        keep=[v for i,v in gains.items() if not bits & (1<<(i-1))]
        scores[bits]=max(F(0),single+sum(max([F(0)]+[v[x] for v in keep]) for x in (0,1))/2)
    original={e:scores[sum(1<<j for j in subset)] for subset,(e,w) in patterns.items()}
    tolerance=F(*allowance)
    winners=[None]*(len(masks)+1)
    for order in permutations(positions):
        charges=[costs[i-1][j] for j,i in enumerate(order)]
        if None in charges:
            continue
        fee=F(sum(charges),scale)
        moves=sum(i!=j for i,j in zip(positions,order))
        outcomes=[(scores[sum(1<<(order[j]-1) for j in subset)],e,w)
                  for subset,(e,w) in patterns.items()]
        delta,witness=min((v-fee-original[e],e) for v,e,_ in outcomes)
        if delta < -tolerance:
            continue
        worst,failed,_=min(outcomes)
        mean=sum(v*w for v,_,w in outcomes)/mass
        value=(risk*worst+(100-risk)*mean)/100
        candidate=(fee-value,moves,fee,order,failed,worst-fee,mean-fee,delta,witness)
        if winners[moves] is None or candidate<winners[moves]:
            winners[moves]=candidate
    curve=[]
    best=winners[0]
    for limit,candidate in enumerate(winners):
        if candidate is not None:
            best=min(best,candidate)
        negative,moves,fee,order,failed,worst,mean,delta,witness=best
        curve.append(dict(limit=limit,saving=[-negative.numerator,negative.denominator],
                          moves=moves,order=list(order),outage=failed,
                          min_change=[delta.numerator,delta.denominator],change_event=witness,
                          worst_net=[worst.numerator,worst.denominator],
                          mean_net=[mean.numerator,mean.denominator],
                          cost=[fee.numerator,fee.denominator],gross=[(fee-negative).numerator,(fee-negative).denominator]))
    return curve


def event_guard_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk,allowance):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,[]]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    out=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        curve=event_guard_curve(single,gains,masks,scale,costs,events,weights,risk,allowance) if policy['net'] is not None else []

        out.append(dict(available_policy=policy,migrations=curve))
    return [baseline,out]


def risk_mix_request(data):
    key='charge_loss_risk_mix'
    if type(data) is not dict or key not in data:
        return joint_failure_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=7:
            raise ValueError()
        q,masks,scale,costs,events,weights,risk=entry
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        if (type(weights) is not list or len(weights)!=len(events)
                or any(type(w) is not int or w<1 for w in weights)
                or type(risk) is not int or not 0<=risk<=100):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[risk_mix_budget(rows,total-bad,bad,q,masks,scale,costs,events,weights,risk) for q,masks,scale,costs,events,weights,risk in queries]] for bad,rows in groups]]


def risk_mix_curve(single,gains,masks,scale,costs,events,weights,risk):
    from itertools import permutations
    from fractions import Fraction as F
    positions=tuple(range(1,len(masks)+1))
    # Distinct outage masks can disable the same set of positions.
    patterns={}
    for event,w in sorted(zip(events,weights)):
        disabled=tuple(j for j,m in enumerate(masks) if m & event)
        patterns.setdefault(disabled,[event,0])[1]+=w
    mass=sum(weights)
    scores={}
    for bits in range(1<<len(masks)):
        keep=[v for i,v in gains.items() if not bits & (1<<(i-1))]
        scores[bits]=max(F(0),single+sum(max([F(0)]+[v[x] for v in keep]) for x in (0,1))/2)
    winners=[None]*(len(masks)+1)
    for order in permutations(positions):
        charges=[costs[i-1][j] for j,i in enumerate(order)]
        if None in charges:
            continue
        fee=F(sum(charges),scale)
        moves=sum(i!=j for i,j in zip(positions,order))
        outcomes=[(scores[sum(1<<(order[j]-1) for j in subset)],e,w)
                  for subset,(e,w) in patterns.items()]
        worst,failed,_=min(outcomes)
        mean=sum(v*w for v,_,w in outcomes)/mass
        value=(risk*worst+(100-risk)*mean)/100
        candidate=(fee-value,moves,fee,order,failed,worst-fee,mean-fee)
        if winners[moves] is None or candidate<winners[moves]:
            winners[moves]=candidate
    curve=[]
    best=winners[0]
    for limit,candidate in enumerate(winners):
        if candidate is not None:
            best=min(best,candidate)
        negative,moves,fee,order,failed,worst,mean=best
        curve.append(dict(limit=limit,saving=[-negative.numerator,negative.denominator],
                          moves=moves,order=list(order),outage=failed,
                          worst_net=[worst.numerator,worst.denominator],
                          mean_net=[mean.numerator,mean.denominator],
                          cost=[fee.numerator,fee.denominator],gross=[(fee-negative).numerator,(fee-negative).denominator]))
    return curve


def risk_mix_budget(rows,weight,missing,q,masks,scale,costs,events,weights,risk):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,[]]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    out=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        curve=risk_mix_curve(single,gains,masks,scale,costs,events,weights,risk) if policy['net'] is not None else []

        out.append(dict(available_policy=policy,migrations=curve))
    return [baseline,out]


def joint_failure_request(data):
    key='charge_loss_joint_failure'
    if type(data) is not dict or key not in data:
        return migration_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=5:
            raise ValueError()
        q,masks,scale,costs,events=entry
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        if (type(events) is not list or not 1<=len(events)<=32 or
                any(type(e) is not int or not 0<=e<=255 for e in events) or len(set(events))!=len(events)):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[joint_failure_budget(rows,total-bad,bad,q,masks,scale,costs,events) for q,masks,scale,costs,events in queries]] for bad,rows in groups]]


def joint_failure_curve(single,gains,masks,scale,costs,events):
    from itertools import permutations
    from fractions import Fraction as F
    positions=tuple(range(1,len(masks)+1))
    # Distinct outage masks can disable the same set of positions.
    patterns={}
    for event in sorted(events):
        disabled=tuple(j for j,m in enumerate(masks) if m & event)
        patterns.setdefault(disabled,event)
    scores={}
    for bits in range(1<<len(masks)):
        keep=[v for i,v in gains.items() if not bits & (1<<(i-1))]
        scores[bits]=max(F(0),single+sum(max([F(0)]+[v[x] for v in keep]) for x in (0,1))/2)
    winners=[None]*(len(masks)+1)
    for order in permutations(positions):
        charges=[costs[i-1][j] for j,i in enumerate(order)]
        if None in charges:
            continue
        fee=F(sum(charges),scale)
        moves=sum(i!=j for i,j in zip(positions,order))
        value,failed=min((scores[sum(1<<(order[j]-1) for j in subset)],e) for subset,e in patterns.items())
        candidate=(fee-value,moves,fee,order,failed)
        if winners[moves] is None or candidate<winners[moves]:
            winners[moves]=candidate
    curve=[]
    best=winners[0]
    for limit,candidate in enumerate(winners):
        if candidate is not None:
            best=min(best,candidate)
        negative,moves,fee,order,failed=best
        curve.append(dict(limit=limit,saving=[-negative.numerator,negative.denominator],
                          moves=moves,order=list(order),outage=failed,
                          cost=[fee.numerator,fee.denominator],gross=[(fee-negative).numerator,(fee-negative).denominator]))
    return curve


def joint_failure_budget(rows,weight,missing,q,masks,scale,costs,events):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,[]]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    out=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        curve=joint_failure_curve(single,gains,masks,scale,costs,events) if policy['net'] is not None else []

        out.append(dict(available_policy=policy,migrations=curve))
    return [baseline,out]


def migration_request(data):
    key='charge_loss_migration'
    if type(data) is not dict or key not in data:
        return placement_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=4:
            raise ValueError()
        q,masks,scale,costs=entry
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
        n=len(masks)
        if (type(scale) is not int or scale<1 or type(costs) is not list or len(costs)!=n
                or any(type(row) is not list or len(row)!=n or row[i]!=0
                       or any(x is not None and (type(x) is not int or x<0) for x in row)
                       for i,row in enumerate(costs))):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[migration_budget(rows,total-bad,bad,q,masks,scale,costs) for q,masks,scale,costs in queries]] for bad,rows in groups]]


def migrate(single,gains,masks,scale,costs):
    from itertools import permutations
    from fractions import Fraction as F
    positions=tuple(range(1,len(masks)+1))
    domains=[b for b in range(8) if any(mask & (1<<b) for mask in masks)]
    scores={}
    for bits in range(1<<len(masks)):
        keep=[v for i,v in gains.items() if not bits & (1<<(i-1))]
        scores[bits]=max(F(0),single+sum(max([F(0)]+[v[x] for v in keep]) for x in (0,1))/2)
    winners=[None]*(len(masks)+1)
    for order in permutations(positions):
        charges=[costs[i-1][j] for j,i in enumerate(order)]
        if None in charges:
            continue
        fee=F(sum(charges),scale)
        moves=sum(i!=j for i,j in zip(positions,order))
        value,failed=min((scores[sum(1<<(i-1) for i,m in zip(order,masks) if m & (1<<b))],b+1) for b in domains)
        candidate=(fee-value,moves,fee,order,failed)
        if winners[moves] is None or candidate<winners[moves]:
            winners[moves]=candidate
    curve=[]
    best=winners[0]
    for limit,candidate in enumerate(winners):
        if candidate is not None:
            best=min(best,candidate)
        negative,moves,fee,order,failed=best
        curve.append(dict(limit=limit,saving=[-negative.numerator,negative.denominator],
                          moves=moves,order=list(order),failure=failed,
                          cost=[fee.numerator,fee.denominator],gross=[(fee-negative).numerator,(fee-negative).denominator]))
    return curve


def migration_budget(rows,weight,missing,q,masks,scale,costs):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,[]]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    out=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        curve=migrate(single,gains,masks,scale,costs) if policy['net'] is not None else []

        out.append(dict(available_policy=policy,placements=curve))
    return [baseline,out]


def placement_request(data):
    key='charge_loss_placement'
    if type(data) is not dict or key not in data:
        return dependency_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=16:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=2:
            raise ValueError()
        q,masks=entry
        if (type(q) is not list or not 28<=len(q)<=58 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[placement_budget(rows,total-bad,bad,q,masks) for q,masks in queries]] for bad,rows in groups]]


def place(single,gains,masks):
    from itertools import permutations
    from fractions import Fraction as F
    positions=tuple(range(1,len(masks)+1))
    domains=[b for b in range(8) if any(mask & (1<<b) for mask in masks)]
    scores={}
    for bits in range(1<<len(masks)):
        keep=[v for i,v in gains.items() if not bits & (1<<(i-1))]
        scores[bits]=max(F(0),single+sum(max([F(0)]+[v[x] for v in keep]) for x in (0,1))/2)
    winners=[None]*(len(masks)+1)
    for order in permutations(positions):
        moves=sum(i!=j for i,j in zip(positions,order))
        value,failed=min((scores[sum(1<<(i-1) for i,m in zip(order,masks) if m & (1<<b))],b+1) for b in domains)
        candidate=(-value,moves,order,failed)
        if winners[moves] is None or candidate<winners[moves]:
            winners[moves]=candidate
    curve=[]
    best=winners[0]
    for limit,candidate in enumerate(winners):
        if candidate is not None:
            best=min(best,candidate)
        negative,moves,order,failed=best
        curve.append(dict(limit=limit,saving=[-negative.numerator,negative.denominator],
                          moves=moves,order=list(order),failure=failed))
    return curve


def placement_budget(rows,weight,missing,q,masks):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,[]]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    out=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        curve=place(single,gains,masks) if policy['net'] is not None else []

        out.append(dict(available_policy=policy,placements=curve))
    return [baseline,out]


def dependency_request(data):
    key='charge_loss_dependencies'
    if type(data) is not dict or key not in data:
        return outage_request(data)
    base=dict(data)
    queries=base.pop(key)
    if 'charge_mass' not in base or type(queries) is not list or not 1<=len(queries)<=256:
        raise ValueError()
    for entry in queries:
        if type(entry) is not list or len(entry)!=2:
            raise ValueError()
        q,masks=entry
        if (type(q) is not list or not 28<=len(q)<=118 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]
                or type(masks) is not list or len(masks)!=(len(q)-22)//6 or any(type(v) is not int or not 1<=v<=255 for v in masks)):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[dependency_budget(rows,total-bad,bad,q,masks) for q,masks in queries]] for bad,rows in groups]]


def dependency_curve(single,gains,masks):
    from fractions import Fraction as F
    from itertools import combinations
    domains=[j for j in range(1,9) if any(masks[i-1] & (1<<(j-1)) for i in gains)]
    best=None
    result=[]
    for k in range(len(domains)+1):
        for failed in combinations(domains,k):
            bits=sum(1<<(j-1) for j in failed)
            lost=sorted(i for i in gains if masks[i-1]&bits)
            survivors=[v for i,v in gains.items() if i not in lost]
            gain=sum(max([F(0)]+[v[x] for v in survivors]) for x in (0,1))
            candidate=(max(F(0),single+gain/2),k,failed,lost)
            if best is None or candidate<best:
                best=candidate
        value,_,failures,slots=best
        result.append(dict(limit=k,saving=[value.numerator,value.denominator],
                           failed=list(failures),unavailable=slots))
    return result


def dependency_budget(rows,weight,missing,q,masks):
    from fractions import Fraction as F
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    if not plans:
        return [baseline,[]]
    args=q[16:]
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    out=[]
    for j,policy in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[F(*r[0][-1][j][x]) for x in (1,2)] for i,r in options.items()}
        curve=dependency_curve(single,gains,masks) if policy['net'] is not None else []
        zero=next((r['limit'] for r in curve if not r['saving'][0]),None)
        out.append(dict(available_policy=policy,guarantees=curve,first_zero=zero))
    return [baseline,out]


def outage_request(data):
    field='charge_loss_outage'
    if type(data) is not dict or field not in data:
        return menu_request(data)
    base=dict(data)
    if 'charge_loss_source_menu' in base:
        raise ValueError()
    qs=base.pop(field)
    if type(qs) is not list or not 1<=len(qs)<=256 or 'charge_mass' not in base:
        raise ValueError()
    for q in qs:
        if (type(q) is not list or not 28<=len(q)<=118 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[outage_budget(rows,total-bad,bad,q) for q in qs]] for bad,rows in groups]]


def outage_budget(rows,weight,missing,q):
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    return [baseline,outage_rows(plans,q[16:])]


def outage_curve(single, gains):
    from fractions import Fraction as F
    # Threshold pairs cover every possible pair of surviving maxima.
    levels=[sorted({F(0)}|{v[j] for v in gains.values()}) for j in (0,1)]
    best=[None]*(len(gains)+1)
    for low in levels[0]:
        for high in levels[1]:
            cut=sorted(i for i,(l,h) in gains.items() if l>low or h>high)
            n=len(cut)
            candidate=(max(F(0),single+(low+high)/2),n,cut)
            if best[n] is None or candidate<best[n]:
                best[n]=candidate
    curve=[]
    worst=best[0]
    for k,candidate in enumerate(best):
        if candidate is not None:
            worst=min(worst,candidate)
        value,_,lost=worst
        curve.append(dict(limit=k,saving=[value.numerator,value.denominator],unavailable=lost))
    return curve


def outage_rows(plans,args):
    from fractions import Fraction as F
    if not plans:
        return []
    menu=menu_rows(plans,args)
    options={i:opinion_rows(plans,args[:4]+args[6*i:6*i+6]) for i in menu[0]['eligible']}
    out=[]
    for j,decision in enumerate(menu):
        single=F(*plans[0][10][j][1])
        gains={i:[max(F(0),F(*r[0][-1][j][x])) for x in (1,2)] for i,r in options.items()}
        curve=outage_curve(single,gains) if decision['net'] is not None else []
        zero=next((r['limit'] for r in curve if r['saving'][0]==0),None)
        out.append(dict(available_policy=decision,guarantees=curve,first_zero=zero))
    return out


def menu_request(data):
    if type(data) is not dict or 'charge_loss_source_menu' not in data:
        return opinion_request(data)
    base=dict(data)
    qs=base.pop('charge_loss_source_menu')
    blocked=('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient','loss_budget','loss_window','loss_share','loss_tolerance','loss_tariff','loss_hedge','loss_regret','loss_ratio','loss_frontier','loss_weights','loss_mix','loss_value','loss_signal','loss_accuracy','loss_bid','loss_recheck','loss_copy_risk','loss_second_opinion')
    if (type(qs) is not list or not 1<=len(qs)<=256 or 'charge_mass' not in base
            or any('charge_'+s in base for s in blocked)):
        raise ValueError()
    for q in qs:
        if (type(q) is not list or not 28<=len(q)<=118 or (len(q)-22)%6 or any(type(v) is not int or v<0 for v in q)
                or not q[21] or any(q[i]>q[i+1] or not q[i+1] or not q[i+3] or not q[i+5] or not q[i+2]<=q[i+3]<=2*q[i+2] for i in range(22,len(q),6)) or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[menu_budget(rows,total-bad,bad,q) for q in qs]] for bad,rows in groups]]


def menu_budget(rows,weight,missing,q):
    baseline,plans=bid_budget(rows,weight,missing,q[:20])
    return [baseline,menu_rows(plans,q[16:])]


def menu_rows(plans,args):
    from fractions import Fraction as F
    if not plans:
        return []
    def pair(v):
        return [v.numerator,v.denominator]
    fee=F(*args[2:4])
    cap=F(*args[4:6])
    options={}
    for i in range(6,len(args),6):
        if fee+F(*args[i+4:i+6])<=cap:
            options[i//6]=opinion_rows(plans,args[:4]+args[i:i+6])
    result=[]
    for j in range(2):
        single=F(*plans[0][10][j][1])
        fixed=[row[:4] for row in plans if row[0]+row[1]==min(r[0]+r[1] for r in plans)]
        if fee>cap:
            result.append(dict(start=False,net=None,preselected=[0,1],eligible=[],branches=[],immediate=fixed))
            continue
        branches=[]
        net=single
        for x in (0,1):
            gains={i:F(*rows[0][-1][j][1+x]) for i,rows in options.items()}
            gain=max([F(0)]+list(gains.values()))
            ids=[i for i,v in gains.items() if gain>0 and v==gain]
            net+=gain/2
            follow=[]
            for i in ids:
                choices=[[row[:4] for row in options[i] if row[-1][j][3+2*x+y]] for y in (0,1)]
                follow.append([i,choices])
            stop=[row[:4] for row in plans if row[10][j][3+x]]
            branches.append(dict(gain=pair(gain),follow=follow,stop=stop))
        prior=max([F(0),single]+[F(*rows[0][-1][j][0]) for rows in options.values()])
        result.append(dict(start=net>0,net=pair(net),preselected=pair(prior),eligible=list(options),branches=branches,immediate=fixed))
    return result


def opinion_request(data):
    if type(data) is not dict or 'charge_loss_second_opinion' not in data:
        return copy_request(data)
    base=dict(data)
    qs=base.pop('charge_loss_second_opinion')
    blocked=('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient','loss_budget','loss_window','loss_share','loss_tolerance','loss_tariff','loss_hedge','loss_regret','loss_ratio','loss_frontier','loss_weights','loss_mix','loss_value','loss_signal','loss_accuracy','loss_bid','loss_recheck','loss_copy_risk')
    if (type(qs) is not list or not 1<=len(qs)<=256 or 'charge_mass' not in base
            or any('charge_'+s in base for s in blocked)):
        raise ValueError()
    for q in qs:
        if (type(q) is not list or len(q)!=26 or any(type(v) is not int or v<0 for v in q)
                or q[20]>q[21] or not q[21] or not q[23] or not q[25] or not q[22]<=q[23]<=2*q[22] or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[opinion_budget(rows,total-bad,bad,q) for q in qs]] for bad,rows in groups]]


def opinion_budget(rows,weight,missing,q):
    baseline,plans=copy_budget(rows,weight,missing,q[:22])
    return [baseline,opinion_rows(plans,q[16:])]


def opinion_rows(plans,args):
    from fractions import Fraction as F
    if not plans:
        return []
    p,first,c,r,second=[F(*args[i:i+2]) for i in range(0,10,2)]
    fixed=F(*plans[0][7][0])
    extra=[[] for _ in plans]
    def pair(x):
        return [x.numerator,x.denominator]
    for scale in (2,3):
        savings=[]
        flags=[]
        for sign in (-1,1):
            def prices(prob):
                w=F(1,2)+sign*(prob-F(1,2))/scale
                return [a*w+b*(1-w) for a,b,*_ in plans]
            stop=min(prices(p))
            cost=second
            for matches in (sign==-1,sign==1):
                # Conditional mass of the observed pair given the first report.
                correct=p*(c+(1-c)*r) if matches else p*(1-c)*(1-r)
                wrong=(1-p)*(c+(1-c)*(1-r)) if matches else (1-p)*(1-c)*r
                mass=correct+wrong
                if not mass:
                    flags.append([False]*len(plans))
                    continue
                values=prices(correct/mass)
                best=min(values)
                cost+=mass*best
                flags.append([x==best for x in values])
            savings.append(stop-cost)
        net=F(*plans[0][10][scale-2][0])-first+sum(max(F(0),g) for g in savings)/2
        for i,row in enumerate(plans):
            extra[i].append([pair(net),pair(savings[0]),pair(savings[1])]+[v[i] for v in flags])
    return [row+[data] for row,data in zip(plans,extra)]


def copy_request(data):
    if type(data) is not dict or 'charge_loss_copy_risk' not in data:
        return recheck_request(data)
    base=dict(data)
    qs=base.pop('charge_loss_copy_risk')
    blocked=('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient','loss_budget','loss_window','loss_share','loss_tolerance','loss_tariff','loss_hedge','loss_regret','loss_ratio','loss_frontier','loss_weights','loss_mix','loss_value','loss_signal','loss_accuracy','loss_bid','loss_recheck')
    if (type(qs) is not list or not 1<=len(qs)<=256 or 'charge_mass' not in base
            or any('charge_'+s in base for s in blocked)):
        raise ValueError()
    for q in qs:
        if (type(q) is not list or len(q)!=22 or q[20]>q[21] or not q[21] or any(type(v) is not int or v<0 for v in q)
                or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[copy_budget(rows,total-bad,bad,q) for q in qs]] for bad,rows in groups]]


def copy_budget(rows,weight,missing,q):
    baseline,plans=recheck_budget(rows,weight,missing,q[:20])
    return [baseline,copy_rows(plans,q[16:])]


def copy_rows(plans,args):
    from fractions import Fraction as F
    if not plans:
        return []
    p=F(*args[:2])
    fee=F(*args[2:4])
    copy=F(*args[4:])
    same=copy+(1-copy)*(p*p+(1-p)**2)
    fixed=F(*plans[0][7][0])
    def pair(n):
        return [n.numerator,n.denominator]
    extras=[[] for _ in plans]
    for scale in (2,3):
        gains=[]
        flags=[]
        for direction in (-1,1):
            def costs(prob):
                w=F(1,2)+direction*(prob-F(1,2))/scale
                return [a*w+b*(1-w) for a,b,*_ in plans]
            now=min(costs(p))
            confirm=costs((copy*p+(1-copy)*p*p)/same)
            best=min(confirm)
            gains.append(now-same*best-(1-same)*fixed-fee)
            flags.append([v==best for v in confirm])
        net=F(*plans[0][10][scale-2][1])+sum(max(F(0),g) for g in gains)/2
        for i,row in enumerate(plans):
            extras[i].append([pair(net),pair(gains[0]),pair(gains[1]),flags[0][i],flags[1][i],F(row[0]+row[1],2)==fixed])
    return [r+[e] for r,e in zip(plans,extras)]


def recheck_request(data):
    if type(data) is not dict or 'charge_loss_recheck' not in data:
        return bid_request(data)
    base=dict(data)
    qs=base.pop('charge_loss_recheck')
    blocked=('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient','loss_budget','loss_window','loss_share','loss_tolerance','loss_tariff','loss_hedge','loss_regret','loss_ratio','loss_frontier','loss_weights','loss_mix','loss_value','loss_signal','loss_accuracy','loss_bid')
    if (type(qs) is not list or not 1<=len(qs)<=256 or 'charge_mass' not in base
            or any('charge_'+s in base for s in blocked)):
        raise ValueError()
    for q in qs:
        if (type(q) is not list or len(q)!=20 or any(type(v) is not int or v<0 for v in q)
                or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[recheck_budget(rows,total-bad,bad,q) for q in qs]] for bad,rows in groups]]


def recheck_budget(rows,weight,missing,q):
    baseline,plans=bid_budget(rows,weight,missing,q)
    return [baseline,recheck_rows(plans,q[16:])]


def recheck_rows(plans,args):
    from fractions import Fraction as F
    if not plans:
        return []
    p=F(*args[:2])
    fee=F(*args[2:])
    same=p*p+(1-p)**2
    fixed=F(*plans[0][7][0])
    def pair(n):
        return [n.numerator,n.denominator]
    extras=[[] for _ in plans]
    for scale in (2,3):
        gains=[]
        flags=[]
        for direction in (-1,1):
            def costs(prob):
                w=F(1,2)+direction*(prob-F(1,2))/scale
                return [a*w+b*(1-w) for a,b,*_ in plans]
            now=min(costs(p))
            confirm=costs(p*p/same)
            best=min(confirm)
            gains.append(now-same*best-(1-same)*fixed-fee)
            flags.append([v==best for v in confirm])
        net=F(*plans[0][10][scale-2][1])+sum(max(F(0),g) for g in gains)/2
        for i,row in enumerate(plans):
            extras[i].append([pair(net),pair(gains[0]),pair(gains[1]),flags[0][i],flags[1][i],F(row[0]+row[1],2)==fixed])
    return [r+[e] for r,e in zip(plans,extras)]


def bid_request(data):
    if type(data) is not dict or 'charge_loss_bid' not in data:
        return accuracy_request(data)
    base=dict(data)
    qs=base.pop('charge_loss_bid')
    blocked=('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient','loss_budget','loss_window','loss_share','loss_tolerance','loss_tariff','loss_hedge','loss_regret','loss_ratio','loss_frontier','loss_weights','loss_mix','loss_value','loss_signal','loss_accuracy')
    if (type(qs) is not list or not 1<=len(qs)<=256 or 'charge_mass' not in base
            or any('charge_'+s in base for s in blocked)):
        raise ValueError()
    for q in qs:
        if (type(q) is not list or len(q)!=20 or any(type(v) is not int or v<0 for v in q)
                or q[11]>256 or not all(q[12:16]) or not q[17] or not q[19] or not q[16]<=q[17]<=2*q[16] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[bid_budget(rows,total-bad,bad,q) for q in qs]] for bad,rows in groups]]


def bid_budget(rows,weight,missing,q):
    baseline,plans=accuracy_budget(rows,weight,missing,q[:16])
    return [baseline,bid_rows(plans,q[16:])]


def bid_rows(plans,args):
    from fractions import Fraction as F
    if not plans:
        return []
    p=F(*args[:2])
    fee=F(*args[2:])
    fixed=F(*plans[0][7][0])
    out=[[] for _ in plans]
    for scale in (2,3):
        w=F(1,2)+(p-F(1,2))/scale
        low=[a*(1-w)+b*w for a,b,*_ in plans]
        high=[a*w+b*(1-w) for a,b,*_ in plans]
        l,h=min(low),min(high)
        savings=fixed-(l+h)/2
        net=savings-fee
        decision="buy" if net>0 else "skip" if net<0 else "tie"
        for dest,x,y in zip(out,low,high):
            dest.append([[savings.numerator,savings.denominator],[net.numerator,net.denominator],decision,x==l,y==h])
    return [row+[info] for row,info in zip(plans,out)]


def accuracy_request(data):
    if type(data) is not dict or 'charge_loss_accuracy' not in data:
        return signal_request(data)
    base=dict(data)
    qs=base.pop('charge_loss_accuracy')
    blocked=('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient','loss_budget','loss_window','loss_share','loss_tolerance','loss_tariff','loss_hedge','loss_regret','loss_ratio','loss_frontier','loss_weights','loss_mix','loss_value','loss_signal')
    if (type(qs) is not list or not 1<=len(qs)<=256 or 'charge_mass' not in base
            or any('charge_'+s in base for s in blocked)):
        raise ValueError()
    for q in qs:
        if (type(q) is not list or len(q)!=16 or any(type(v) is not int or v<0 for v in q)
                or q[11]>256 or not all(q[12:]) or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[accuracy_budget(rows,total-bad,bad,q) for q in qs]] for bad,rows in groups]]


def accuracy_budget(rows,weight,missing,q):
    baseline,plans=signal_budget(rows,weight,missing,q)
    return [baseline,accuracy_rows(plans)]


def accuracy_rows(plans):
    from fractions import Fraction as F
    half=F(1,2)
    def interval(bounds,scale,sign):
        if bounds is None:
            return None
        x,y=sorted(half+sign*scale*(F(*v)-half) for v in bounds)
        l,h=max(half,x),min(F(1),y)
        return [[v.numerator,v.denominator] for v in (l,h)] if l<=h else None
    return [row+[[[interval(row[5],scale,d) for d in (-1,1)] for scale in (2,3)]] for row in plans]


def signal_request(data):
    if type(data) is not dict or 'charge_loss_signal' not in data:
        return value_request(data)
    base=dict(data)
    qs=base.pop('charge_loss_signal')
    blocked=('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient','loss_budget','loss_window','loss_share','loss_tolerance','loss_tariff','loss_hedge','loss_regret','loss_ratio','loss_frontier','loss_weights','loss_mix','loss_value')
    if (type(qs) is not list or not 1<=len(qs)<=256 or 'charge_mass' not in base
            or any('charge_'+s in base for s in blocked)):
        raise ValueError()
    for q in qs:
        if (type(q) is not list or len(q)!=16 or any(type(v) is not int or v<0 for v in q)
                or q[11]>256 or not all(q[12:]) or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[signal_budget(rows,total-bad,bad,q) for q in qs]] for bad,rows in groups]]


def signal_budget(rows,weight,missing,q):
    baseline,plans=value_budget(rows,weight,missing,q)
    return [baseline,signal_rows(plans)]


def signal_rows(plans):
    from fractions import Fraction
    if not plans:
        return []
    fixed=Fraction(*plans[0][7][0])
    extra=[[] for _ in plans]
    for d in (4,3):
        low=[a+(d-1)*b for a,b,*_ in plans]
        high=[(d-1)*a+b for a,b,*_ in plans]
        l,h=min(low),min(high)
        gain=fixed-Fraction(l+h,2*d)
        for dest,x,y in zip(extra,low,high):
            dest.append([[gain.numerator,gain.denominator],x==l,y==h])
    return [row+[info] for row,info in zip(plans,extra)]


def value_request(data):
    if type(data) is not dict or 'charge_loss_value' not in data:
        return mix_request(data)
    base=dict(data)
    qs=base.pop('charge_loss_value')
    blocked=('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient','loss_budget','loss_window','loss_share','loss_tolerance','loss_tariff','loss_hedge','loss_regret','loss_ratio','loss_frontier','loss_weights','loss_mix')
    if (type(qs) is not list or not 1<=len(qs)<=256 or 'charge_mass' not in base
            or any('charge_'+s in base for s in blocked)):
        raise ValueError()
    for q in qs:
        if (type(q) is not list or len(q)!=16 or any(type(v) is not int or v<0 for v in q)
                or q[11]>256 or not all(q[12:]) or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[value_budget(rows,total-bad,bad,q) for q in qs]] for bad,rows in groups]]


def value_budget(rows,weight,missing,q):
    baseline,plans=mix_budget(rows,weight,missing,q)
    return [baseline,value_rows(plans)]


def value_rows(plans):
    from fractions import Fraction as F
    if not plans:
        return []
    fixed=F(min(a+b for a,b,*_ in plans),2)
    def moment(x):
        return 4*x**3/3 if 2*x<=1 else 2*x*x-4*x**3/3-F(1,6)
    def pair(x):
        return [x.numerator,x.denominator]
    costs=[F(0),F(0)]
    for a,b,_,_,_,interval,shares in plans:
        if not interval:
            continue
        l,h=(F(*p) for p in interval)
        for i,m in enumerate(((h*h-l*l)/2,moment(h)-moment(l))):
            costs[i]+=b*F(*shares[i])+(a-b)*m
    summary=[pair(fixed)]+[pair(fixed-c) for c in costs]
    return [row+[summary] for row in plans]


def mix_request(data):
    if type(data) is not dict or 'charge_loss_mix' not in data:
        return weights_request(data)
    base=dict(data)
    qs=base.pop('charge_loss_mix')
    blocked=('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient','loss_budget','loss_window','loss_share','loss_tolerance','loss_tariff','loss_hedge','loss_regret','loss_ratio','loss_frontier','loss_weights')
    if (type(qs) is not list or not 1<=len(qs)<=256 or 'charge_mass' not in base
            or any('charge_'+s in base for s in blocked)):
        raise ValueError()
    for q in qs:
        if (type(q) is not list or len(q)!=16 or any(type(v) is not int or v<0 for v in q)
                or q[11]>256 or not all(q[12:]) or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[mix_budget(rows,total-bad,bad,q) for q in qs]] for bad,rows in groups]]


def mix_budget(rows,weight,missing,q):
    baseline,plans=weights_budget(rows,weight,missing,q)
    return [baseline,mix_shares(plans)]


def mix_shares(plans):
    from fractions import Fraction
    def cumulative(x):
        return 2*x*x if 2*x<=1 else 1-2*(1-x)**2
    def pair(x):
        return [x.numerator,x.denominator]
    result=[]
    for row in plans:
        lo,hi=(Fraction(*v) for v in row[5]) if row[5] else (0,0)
        result.append(row+[[pair(hi-lo),pair(cumulative(hi)-cumulative(lo))]])
    return result


def weights_request(data):
    if type(data) is not dict or 'charge_loss_weights' not in data:
        return frontier_request(data)
    base=dict(data)
    qs=base.pop('charge_loss_weights')
    blocked=('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient','loss_budget','loss_window','loss_share','loss_tolerance','loss_tariff','loss_hedge','loss_regret','loss_ratio','loss_frontier')
    if (type(qs) is not list or not 1<=len(qs)<=256 or 'charge_mass' not in base
            or any('charge_'+s in base for s in blocked)):
        raise ValueError()
    for q in qs:
        if (type(q) is not list or len(q)!=16 or any(type(v) is not int or v<0 for v in q)
                or q[11]>256 or not all(q[12:]) or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[weights_budget(rows,total-bad,bad,q) for q in qs]] for bad,rows in groups]]


def weights_budget(rows,weight,missing,q):
    baseline,plans=frontier_budget(rows,weight,missing,q)
    return [baseline,weight_ranges(plans)]


def weight_ranges(plans):
    from math import gcd
    def crossing(i,j):
        a,b=plans[i][:2]
        c,d=plans[j][:2]
        n=b-d
        m=n+c-a
        g=gcd(n,m)
        return [n//g,m//g]
    hull=[]
    for j in range(len(plans)):
        while len(hull)>=2:
            n,m=crossing(hull[-2],hull[-1])
            p,q=crossing(hull[-1],j)
            if n*q>=p*m:
                break
            hull.pop()
        hull.append(j)
    bounds=[None]*len(plans)
    upper=[1,1]
    for pos,i in enumerate(hull):
        lower=crossing(i,hull[pos+1]) if pos+1<len(hull) else [0,1]
        bounds[i]=[lower,upper]
        upper=lower
    return [row+[bound] for row,bound in zip(plans,bounds)]


def frontier_request(data):
    if type(data) is not dict or 'charge_loss_frontier' not in data:
        return ratio_request(data)
    base=dict(data)
    qs=base.pop('charge_loss_frontier')
    blocked=('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient','loss_budget','loss_window','loss_share','loss_tolerance','loss_tariff','loss_hedge','loss_regret','loss_ratio')
    if (type(qs) is not list or not 1<=len(qs)<=256 or 'charge_mass' not in base
            or any('charge_'+s in base for s in blocked)):
        raise ValueError()
    for q in qs:
        if (type(q) is not list or len(q)!=16 or any(type(v) is not int or v<0 for v in q)
                or q[11]>256 or not all(q[12:]) or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[frontier_budget(rows,total-bad,bad,q) for q in qs]] for bad,rows in groups]]


def frontier_budget(rows,weight,missing,q):
    n,b,p,d,limit,u,v,x,y=q[7:]
    def counts(a,r):
        spec=q[:9]
        spec[3]+=a
        spec[4]+=r
        return loss_share(n,b,loss_window(rows,weight,missing,spec))
    def meets(pair):
        return pair[0]*d>=pair[1]*p
    base=counts(0,0)
    if meets(base):
        return [base,[[0,0,0,0,base]]]
    candidates=[]
    r=limit//max(v,y)
    for a in range(limit//max(u,x)+1):
        r=min(r,(limit-u*a)//v,(limit-x*a)//y)
        while r>=0:
            pair=counts(a,r)
            if not meets(pair):
                break
            candidates.append([u*a+v*r,x*a+y*r,a,r,pair])
            r-=1
        if r<0:
            break
    plans=[]
    for row in sorted(candidates):
        if not plans or row[1]<plans[-1][1]:
            plans.append(row)
    return [base,plans]


def ratio_request(data):
    if type(data) is not dict or 'charge_loss_ratio' not in data:
        return regret_request(data)
    base=dict(data)
    qs=base.pop('charge_loss_ratio')
    blocked=('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient','loss_budget','loss_window','loss_share','loss_tolerance','loss_tariff','loss_hedge','loss_regret')
    if (type(qs) is not list or not 1<=len(qs)<=256 or 'charge_mass' not in base
            or any('charge_'+s in base for s in blocked)):
        raise ValueError()
    for q in qs:
        if (type(q) is not list or len(q)!=16 or any(type(v) is not int or v<0 for v in q)
                or q[11]>256 or not all(q[12:]) or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[ratio_budget(rows,total-bad,bad,q) for q in qs]] for bad,rows in groups]]


def ratio_budget(rows,weight,missing,q):
    n,b,p,d,limit,u,v,x,y=q[7:]
    def counts(a,r):
        spec=q[:9]
        spec[3]+=a
        spec[4]+=r
        return loss_share(n,b,loss_window(rows,weight,missing,spec))
    def meets(pair):
        return pair[0]*d>=pair[1]*p
    base=counts(0,0)
    if meets(base):
        return [base,[0,0,base]]
    best=None
    left=tariff_budget(rows,weight,missing,q[:14])[1]
    right=tariff_budget(rows,weight,missing,q[:12]+[x,y])[1]
    if left is None or right is None:
        return [base,None]
    low=u*left[0]+v*left[1]
    high=x*right[0]+y*right[1]
    def cost(a,r):
        first,second=u*a+v*r,x*a+y*r
        return (max(first*high,second*low),max(first,second),a)
    r=limit//max(v,y)
    for a in range(limit//max(u,x)+1):
        r=min(r,(limit-u*a)//v,(limit-x*a)//y)
        while r>=0:
            pair=counts(a,r)
            if not meets(pair):
                break
            if best is None or cost(a,r)<cost(*best[:2]):
                best=[a,r,pair]
            r-=1
        if r<0:
            break
    return [base,best]


def regret_request(data):
    if type(data) is not dict or 'charge_loss_regret' not in data:
        return hedge_request(data)
    base=dict(data)
    qs=base.pop('charge_loss_regret')
    blocked=('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient','loss_budget','loss_window','loss_share','loss_tolerance','loss_tariff','loss_hedge')
    if (type(qs) is not list or not 1<=len(qs)<=256 or 'charge_mass' not in base
            or any('charge_'+s in base for s in blocked)):
        raise ValueError()
    for q in qs:
        if (type(q) is not list or len(q)!=16 or any(type(v) is not int or v<0 for v in q)
                or q[11]>256 or not all(q[12:]) or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[regret_budget(rows,total-bad,bad,q) for q in qs]] for bad,rows in groups]]


def regret_budget(rows,weight,missing,q):
    n,b,p,d,limit,u,v,x,y=q[7:]
    def counts(a,r):
        spec=q[:9]
        spec[3]+=a
        spec[4]+=r
        return loss_share(n,b,loss_window(rows,weight,missing,spec))
    def meets(pair):
        return pair[0]*d>=pair[1]*p
    base=counts(0,0)
    if meets(base):
        return [base,[0,0,base]]
    best=None
    left=tariff_budget(rows,weight,missing,q[:14])[1]
    right=tariff_budget(rows,weight,missing,q[:12]+[x,y])[1]
    if left is None or right is None:
        return [base,None]
    low=u*left[0]+v*left[1]
    high=x*right[0]+y*right[1]
    def cost(a,r):
        first,second=u*a+v*r,x*a+y*r
        return (max(first-low,second-high),max(first,second),a)
    r=limit//max(v,y)
    for a in range(limit//max(u,x)+1):
        r=min(r,(limit-u*a)//v,(limit-x*a)//y)
        while r>=0:
            pair=counts(a,r)
            if not meets(pair):
                break
            if best is None or cost(a,r)<cost(*best[:2]):
                best=[a,r,pair]
            r-=1
        if r<0:
            break
    return [base,best]


def hedge_request(data):
    if type(data) is not dict or 'charge_loss_hedge' not in data:
        return tariff_request(data)
    base=dict(data)
    qs=base.pop('charge_loss_hedge')
    blocked=('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient','loss_budget','loss_window','loss_share','loss_tolerance','loss_tariff')
    if (type(qs) is not list or not 1<=len(qs)<=256 or 'charge_mass' not in base
            or any('charge_'+s in base for s in blocked)):
        raise ValueError()
    for q in qs:
        if (type(q) is not list or len(q)!=16 or any(type(v) is not int or v<0 for v in q)
                or q[11]>256 or not all(q[12:]) or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[hedge_budget(rows,total-bad,bad,q) for q in qs]] for bad,rows in groups]]


def hedge_budget(rows,weight,missing,q):
    n,b,p,d,limit,u,v,x,y=q[7:]
    def counts(a,r):
        spec=q[:9]
        spec[3]+=a
        spec[4]+=r
        return loss_share(n,b,loss_window(rows,weight,missing,spec))
    def meets(pair):
        return pair[0]*d>=pair[1]*p
    base=counts(0,0)
    if meets(base):
        return [base,[0,0,base]]
    best=None
    cost=lambda a,r:max(u*a+v*r,x*a+y*r)
    r=limit//max(v,y)
    for a in range(limit//max(u,x)+1):
        r=min(r,(limit-u*a)//v,(limit-x*a)//y)
        while r>=0:
            pair=counts(a,r)
            if not meets(pair):
                break
            if best is None or cost(a,r)<cost(*best[:2]):
                best=[a,r,pair]
            r-=1
        if r<0:
            break
    return [base,best]


def tariff_request(data):
    if type(data) is not dict or 'charge_loss_tariff' not in data:
        return split_request(data)
    base=dict(data)
    qs=base.pop('charge_loss_tariff')
    blocked=('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient','loss_budget','loss_window','loss_share','loss_tolerance','loss_split')
    if (type(qs) is not list or not 1<=len(qs)<=256 or 'charge_mass' not in base
            or any('charge_'+s in base for s in blocked)):
        raise ValueError()
    for q in qs:
        if (type(q) is not list or len(q)!=14 or any(type(v) is not int or v<0 for v in q)
                or q[11]>256 or not q[12] or not q[13] or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[tariff_budget(rows,total-bad,bad,q) for q in qs]] for bad,rows in groups]]


def tariff_budget(rows,weight,missing,q):
    n,b,p,d,limit,u,v=q[7:]
    def counts(a,r):
        spec=q[:9]
        spec[3]+=a
        spec[4]+=r
        return loss_share(n,b,loss_window(rows,weight,missing,spec))
    def meets(pair):
        return pair[0]*d>=pair[1]*p
    base=counts(0,0)
    if meets(base):
        return [base,[0,0,base]]
    best=None
    r=limit//v
    for a in range(limit//u+1):
        r=min(r,(limit-u*a)//v)
        while r>=0:
            pair=counts(a,r)
            if not meets(pair):
                break
            if best is None or u*a+v*r<u*best[0]+v*best[1]:
                best=[a,r,pair]
            r-=1
        if r<0:
            break
    return [base,best]


def split_request(data):
    if type(data) is not dict or 'charge_loss_split' not in data:
        return kit_request(data)
    base=dict(data)
    qs=base.pop('charge_loss_split')
    blocked=('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient','loss_budget','loss_window','loss_share','loss_tolerance','loss_joint')
    if (type(qs) is not list or not 1<=len(qs)<=256 or 'charge_mass' not in base
            or any('charge_'+s in base for s in blocked)):
        raise ValueError()
    for q in qs:
        if (type(q) is not list or len(q)!=12 or q[11]>256 or any(type(v) is not int or v<0 for v in q)
                or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[split_budget(rows,total-bad,bad,q) for q in qs]] for bad,rows in groups]]


def split_budget(rows,weight,missing,q):
    n,b,p,d,limit=q[7:]
    def counts(a,r):
        spec=q[:9]
        spec[3]+=a
        spec[4]+=r
        return loss_share(n,b,loss_window(rows,weight,missing,spec))
    def meets(pair):
        return pair[0]*d>=pair[1]*p
    base=counts(0,0)
    if meets(base):
        return [base,[0,0,base]]
    best=None
    r=limit
    for a in range(limit+1):
        r=min(r,limit-a)
        while r>=0:
            pair=counts(a,r)
            if not meets(pair):
                break
            if best is None or a+r<best[0]+best[1]:
                best=[a,r,pair]
            r-=1
        if r<0:
            break
    return [base,best]


def kit_request(data):
    if type(data) is not dict or 'charge_loss_joint' not in data:
        return single_request(data)
    base=dict(data)
    qs=base.pop('charge_loss_joint')
    blocked=('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient','loss_budget','loss_window','loss_share','loss_tolerance','loss_topup')
    if (type(qs) is not list or not 1<=len(qs)<=256 or 'charge_mass' not in base
            or any('charge_'+s in base for s in blocked)):
        raise ValueError()
    for q in qs:
        if (type(q) is not list or len(q)!=11 or any(type(v) is not int or v<0 for v in q)
                or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[joint(rows,total-bad,bad,q) for q in qs]] for bad,rows in groups]]


def joint(rows,weight,missing,q):
    n,b,p,d=q[7:]
    def counts(extra):
        spec=q[:9]
        spec[3]+=extra
        spec[4]+=extra
        return loss_share(n,b,loss_window(rows,weight,missing,spec))
    def meets(pair):
        return pair[0]*d>=pair[1]*p
    base=counts(0)
    if meets(base):
        return [base,0,None,base]
    def minimum():
        low,high=0,max(0,weight-min(q[3:5]))
        failed=base
        passed=counts(high)
        if not meets(passed):
            return [None,passed,None]
        while high-low>1:
            mid=(low+high)//2
            pair=counts(mid)
            if meets(pair):
                high,passed=mid,pair
            else:
                low,failed=mid,pair
        return [high,failed,passed]
    return [base]+minimum()


def single_request(data):
    if type(data) is not dict or 'charge_loss_topup' not in data:
        return deadline_request(data)
    base=dict(data)
    qs=base.pop('charge_loss_topup')
    blocked=('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient','loss_budget','loss_window','loss_share','loss_tolerance','loss_deadline')
    if (type(qs) is not list or not 1<=len(qs)<=256 or 'charge_mass' not in base
            or any('charge_'+s in base for s in blocked)):
        raise ValueError()
    for q in qs:
        if (type(q) is not list or len(q)!=11 or any(type(v) is not int or v<0 for v in q)
                or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[topup(rows,total-bad,bad,q) for q in qs]] for bad,rows in groups]]


def topup(rows,weight,missing,q):
    n,b,p,d=q[7:]
    def counts(axis,extra):
        spec=q[:9]
        spec[axis]+=extra
        return loss_share(n,b,loss_window(rows,weight,missing,spec))
    def meets(pair):
        return pair[0]*d>=pair[1]*p
    base=counts(3,0)
    if meets(base):
        return [base,[0,None,base],[0,None,base]]
    def minimum(axis):
        low,high=0,max(0,weight-q[axis])
        failed=base
        passed=counts(axis,high)
        if not meets(passed):
            return [None,passed,None]
        while high-low>1:
            mid=(low+high)//2
            pair=counts(axis,mid)
            if meets(pair):
                high,passed=mid,pair
            else:
                low,failed=mid,pair
        return [high,failed,passed]
    return [base,minimum(3),minimum(4)]


def deadline_request(data):
    if type(data) is not dict or 'charge_loss_deadline' not in data:
        return tolerance_request(data)
    base=dict(data)
    qs=base.pop('charge_loss_deadline')
    blocked=('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient','loss_budget','loss_window','loss_share','loss_tolerance')
    if (type(qs) is not list or not 1<=len(qs)<=256 or 'charge_mass' not in base
            or any('charge_'+s in base for s in blocked)):
        raise ValueError()
    for q in qs:
        if (type(q) is not list or len(q)!=11 or any(type(v) is not int or v<0 for v in q)
                or q[7]>2048 or q[8]>2*q[7] or not 0<q[9]<=q[10]):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[deadline(rows,total-bad,bad,q) for q in qs]] for bad,rows in groups]]


def deadline(rows,weight,missing,q):
    cap,b,p,d=q[-4:]
    low,high=(b+1)//2-1,cap+1
    failed=passed=None
    while high-low>1:
        n=(low+high)//2
        pair=loss_share(n,b,loss_window(rows,weight,missing,q[:7]+[n,b]))
        if pair[0]*d>=pair[1]*p:
            high,passed=n,pair
        else:
            low,failed=n,pair
    return [high if passed is not None else None,failed,passed]


def tolerance_request(data):
    if type(data) is not dict or 'charge_loss_tolerance' not in data:
        return share_request(data)
    base=dict(data)
    qs=base.pop('charge_loss_tolerance')
    blocked=('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient','loss_budget','loss_window','loss_share')
    if (type(qs) is not list or not 1<=len(qs)<=256 or 'charge_mass' not in base
            or any('charge_'+s in base for s in blocked)):
        raise ValueError()
    for q in qs:
        if (type(q) is not list or len(q)!=10 or any(type(v) is not int or v<0 for v in q)
                or q[7]>2048 or not 0<q[8]<=q[9]):
            raise ValueError()
    total,groups=distribution(base)
    return [total,[[bad,[tolerance(rows,total-bad,bad,q) for q in qs]] for bad,rows in groups]]


def tolerance(rows,weight,missing,q):
    n,p,d=q[-3:]
    lo,hi=-1,2*n+1
    passed=failed=None
    while hi-lo>1:
        b=(lo+hi)//2
        interval=loss_window(rows,weight,missing,q[:8]+[b])
        pair=loss_share(n,b,interval)
        if pair[0]*d>=pair[1]*p:
            lo,passed=b,pair
        else:
            hi,failed=b,pair
    return [lo,passed,failed]


def share_request(data):
    if type(data) is not dict or 'charge_loss_share' not in data:
        return window_request(data)
    request=dict(data)
    qs=request.pop('charge_loss_share')
    if 'charge_loss_window' in request or type(qs) is not list or len(qs)>256:
        raise ValueError()
    for q in qs:
        if type(q) is not list or len(q)!=9 or type(q[7]) is not int or q[7]>2048:
            raise ValueError()
    request['charge_loss_window']=qs
    total,groups=window_request(request)
    return [total,[[bad,[loss_share(*q[-2:],w) for q,w in zip(qs,windows)]] for bad,windows in groups]]


def loss_share(n,b,window):
    from math import comb
    denominator=comb(2*n,b)
    if window is None:
        return [0,denominator]
    lo,hi=window
    term=comb(n,lo)*comb(n,b-lo)
    count=term
    for x in range(lo,hi):
        term=term*(n-x)*(b-x)//((x+1)*(n-b+x+1))
        count+=term
    return [count,denominator]


def window_request(data):
    if type(data) is not dict or 'charge_loss_window' not in data:
        return loss_request(data)
    base=dict(data)
    queries=base.pop('charge_loss_window')
    if (type(queries) is not list or not queries or 'charge_mass' not in base
            or any('charge_'+k in base for k in ('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient','loss_budget'))):
        raise ValueError()
    for q in queries:
        if type(q) is not list or len(q)!=9 or any(type(x) is not int or x<0 for x in q) or q[8]>2*q[7]:
            raise ValueError()
    total,reports=distribution(base)
    return [total,[[missing,[loss_window(rows,total-missing,missing,q) for q in queries]] for missing,rows in reports]]


def loss_window(rows,weight,missing,q):
    t,f,e,k,r,dk,dr,n,b=q
    left,right=max(0,b-n),min(n,b)
    def cost(x):
        u,v=budget_gap(rows,weight,missing,[t,f,e,k+(n-x)*dk,r+(n-b+x)*dr])[2:]
        return u+v
    lo,hi=left,right
    while lo<hi:
        mid=(lo+hi)//2
        if cost(mid)<=cost(mid+1):
            hi=mid
        else:
            lo=mid+1
    if cost(lo):
        return None
    first=lo
    hi=right
    while lo<hi:
        mid=(lo+hi+1)//2
        if cost(mid):
            hi=mid-1
        else:
            lo=mid
    return [first,lo]


def loss_request(data):
    if type(data) is not dict or 'charge_loss_budget' not in data:
        return resilient_request(data)
    base=dict(data)
    queries=base.pop('charge_loss_budget')
    if (type(queries) is not list or not queries or 'charge_mass' not in base
            or any('charge_'+k in base for k in ('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds','resilient'))):
        raise ValueError()
    for q in queries:
        if type(q) is not list or len(q)!=8 or any(type(x) is not int or x<0 for x in q):
            raise ValueError()
    total,reports=distribution(base)
    return [total,[[missing,[loss_budget(rows,total-missing,missing,q) for q in queries]] for missing,rows in reports]]


def loss_budget(rows,weight,missing,q):
    t,f,e,k,r,dk,dr,n=q
    def failure(b):
        a=min(n,b)
        for x,y in ((a,b-a),(b-a,a)):
            u,v=budget_gap(rows,weight,missing,[t,f,e,k+(n-x)*dk,r+(n-y)*dr])[2:]
            if u or v:
                return [x,y,u,v]
        return None
    if failure(0):
        return None
    if not failure(2*n):
        return [2*n,None]
    lo,hi=0,2*n
    while hi-lo>1:
        mid=(hi+lo)//2
        if failure(mid):
            hi=mid
        else:
            lo=mid
    return [lo,failure(hi)]


def resilient_request(data):
    if type(data) is not dict or 'charge_resilient' not in data:
        return rounds_request(data)
    base=dict(data)
    queries=base.pop('charge_resilient')
    if (type(queries) is not list or not queries or 'charge_mass' not in base
            or any('charge_'+k in base for k in ('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares','rounds'))):
        raise ValueError()
    for q in queries:
        if type(q) is not list or len(q)!=8 or any(type(x) is not int or x<0 for x in q):
            raise ValueError()
    total,reports=distribution(base)
    return [total,[[missing,[resilient(rows,total-missing,missing,q) for q in queries]] for missing,rows in reports]]


def resilient(rows,weight,missing,q):
    t,f,e,k,r,dk,dr,b=q
    def worst(n):
        a=min(b,n)
        c=min(n,b-a)
        def gaps(x,y):
            return budget_gap(rows,weight,missing,[t,f,e,k+(n-x)*dk,r+(n-y)*dr])[2:]
        return list(map(max,gaps(a,c),gaps(c,a)))
    if not any(worst(0)):
        return [0,None]
    lo,hi=1,weight+b
    if any(worst(hi)):
        return None
    while lo<hi:
        mid=(lo+hi)//2
        if any(worst(mid)):
            lo=mid+1
        else:
            hi=mid
    return [lo,worst(lo-1)]


def rounds_request(data):
    if type(data) is not dict or 'charge_rounds' not in data:
        return shares_request(data)
    base=dict(data)
    queries=base.pop('charge_rounds')
    if (type(queries) is not list or not queries or 'charge_mass' not in base
            or any('charge_'+k in base for k in ('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap','shares'))):
        raise ValueError()
    for q in queries:
        if type(q) is not list or len(q)!=7 or any(type(x) is not int or x<0 for x in q):
            raise ValueError()
    total,reports=distribution(base)
    return [total,[[missing,[upgrade_rounds(rows,total-missing,missing,q) for q in queries]] for missing,rows in reports]]


def upgrade_rounds(rows,weight,missing,q):
    limit,f,e,k,r,dk,dr=q
    def gaps(n):
        return budget_gap(rows,weight,missing,[limit,f,e,k+n*dk,r+n*dr])[2:]
    lo,hi=0,weight
    if any(gaps(hi)):
        return None
    while lo<hi:
        mid=(lo+hi)//2
        if any(gaps(mid)):
            lo=mid+1
        else:
            hi=mid
    return [lo,k+lo*dk,r+lo*dr,gaps(lo-1) if lo else None]


def shares_request(data):
    if type(data) is not dict or 'charge_shares' not in data:
        return gap_request(data)
    base=dict(data)
    queries=base.pop('charge_shares')
    if (type(queries) is not list or not queries or 'charge_mass' not in base
            or any('charge_'+k in base for k in ('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan','gap'))):
        raise ValueError()
    for q in queries:
        if type(q) is not list or len(q)!=5 or any(type(x) is not int or x<0 for x in q):
            raise ValueError()
    total,reports=distribution(base)
    return [total,[[missing,[gap_shares(rows,total-missing,missing,q) for q in queries]] for missing,rows in reports]]


def gap_shares(rows,weight,missing,q):
    limit,f,e,k,r=q
    def gaps(moves,space):
        return budget_gap(rows,weight,missing,[limit,f,e,moves,space])[2:]
    base=gaps(k,r)
    move=gaps(weight,r)
    receive=gaps(k,weight)
    free=gaps(weight,weight)
    return [[a,b,c,d,a-b+c-d,a-c+b-d] for a,b,c,d in zip(base,move,receive,free)]


def gap_request(data):
    if type(data) is not dict or 'charge_gap' not in data:
        return plan_request(data)
    base=dict(data)
    queries=base.pop('charge_gap')
    if (type(queries) is not list or not queries or 'charge_mass' not in base
            or any('charge_'+k in base for k in ('overrun','quantiles','tail','fit','shift','margin','repair','capped','room','plan'))):
        raise ValueError()
    for q in queries:
        if type(q) is not list or len(q)!=5 or any(type(x) is not int or x<0 for x in q):
            raise ValueError()
    total,reports=distribution(base)
    return [total,[[missing,[budget_gap(rows,total-missing,missing,q) for q in queries]] for missing,rows in reports]]


def budget_gap(rows,remaining,missing,q):
    limit,allowed,cap,movable,room=q
    slots=excess=0
    last=limit
    failed=missing
    for value,w in rows:
        if value>limit:
            tail=max(0,remaining-min(slots,movable))
            if last==limit:
                failed+=tail
            excess+=(value-last)*tail
            last=value
        remaining-=w
        slots+=room
    return [failed,excess,max(0,failed-allowed),max(0,excess-cap)]


def plan_request(data):
    if type(data) is not dict or 'charge_plan' not in data:
        return room_request(data)
    base=dict(data)
    queries=base.pop('charge_plan')
    if (type(queries) is not list or not queries or 'charge_mass' not in base
            or any('charge_'+k in base for k in ('overrun','quantiles','tail','fit','shift','margin','repair','capped','room'))):
        raise ValueError()
    for q in queries:
        if type(q) is not list or len(q)!=4 or any(type(x) is not int or x<0 for x in q):
            raise ValueError()
    total,reports=distribution(base)
    return [total,[[missing,[room_plan(rows,missing,q) for q in queries]] for missing,rows in reports]]


def room_plan(rows,missing,query):
    floor=room_minimum(rows,missing,query)
    if floor is None:
        return None
    room=floor[0]
    limit,allowed,cap,budget=query
    failed=missing+sum(w for x,w in rows if x>limit)
    excess=sum(w*max(0,x-limit) for x,w in rows)
    i,j=0,len(rows)-1
    supply=rows[j][1] if rows else 0
    space=room
    moved=0
    moves=[]
    while failed>allowed or excess>cap:
        if i>=j or not space or moved>=budget:
            raise ArithmeticError('capacity certificate disagreement')
        low,high=rows[i][0],rows[j][0]
        gain=high-max(low,limit)
        if gain<=0 or (failed>allowed and low>limit):
            raise ArithmeticError('unreachable budget')
        take=min(supply,space,budget-moved,max(failed-allowed,(excess-cap+gain-1)//gain))
        moves.append([high,low,take])
        if low<=limit:failed-=take
        excess-=gain*take
        moved+=take
        supply-=take
        space-=take
        if supply==0:
            j-=1
            supply=rows[j][1]
        if space==0:
            i+=1
            space=room
    return [room,moved,failed,excess,moves]




def room_minimum(rows,missing,query):
    def valid(x):
        return type(x) is int and x>=0
    if not (type(rows) is list and valid(missing) and type(query) is list and len(query)==4 and all(map(valid,query))):
        raise ValueError
    prev=-1
    total=0
    for row in rows:
        if not (type(row) is list and len(row)==2 and all(map(valid,row)) and row[0]>prev and row[1]>0):
            raise ValueError
        prev=row[0]
        total+=row[1]
    if total+missing==0:
        raise ValueError
    limit,allowed,cap,k=query
    d=0
    tail=total
    for x,w in rows:
        if x>limit:break
        d+=1
        tail-=w
    need=max(0,missing+tail-allowed)
    if need>min(k,tail) or (need and not d):
        return None
    room=(need+d-1)//d if d else 0
    def segments():
        last=limit
        remaining=tail
        for j in range(d,len(rows)):
            x,w=rows[j]
            yield x-last,remaining,j
            remaining-=w
            last=x
    base=sum(width*max(0,t-k) for width,t,j in segments())
    if base>cap:return None
    numerator=base-cap
    denominator=0
    for width,t,j in segments():
        numerator+=width*min(t,k)
        denominator+=width*j
        if numerator>0:
            if not denominator:return None
            room=max(room,(numerator+denominator-1)//denominator)
    return [room,missing+max(0,tail-min(k,d*room)),
            sum(width*max(0,t-min(k,j*room)) for width,t,j in segments())]


def room_request(data):
    if type(data) is not dict or 'charge_room' not in data:
        return capped_request(data)
    base=dict(data)
    queries=base.pop('charge_room')
    if (type(queries) is not list or not queries or 'charge_mass' not in base
            or any('charge_'+k in base for k in ('overrun','quantiles','tail','fit','shift','margin','repair','capped'))):
        raise ValueError()
    for q in queries:
        if type(q) is not list or len(q)!=4 or any(type(x) is not int or x<0 for x in q):
            raise ValueError()
    total,reports=distribution(base)
    results=[]
    for missing,rows in reports:
        def floor(limit,allowed,cap,movable):
            weight=total-missing
            def evaluate(room):
                remaining=weight
                slots=loss=0
                prev=limit
                failure=None
                for value,w in rows:
                    if value>limit:
                        tail=max(0,remaining-min(movable,slots))
                        if failure is None:
                            failure=missing+tail
                        loss+=(value-prev)*tail
                        prev=value
                    remaining-=w
                    slots+=room
                if failure is None:
                    failure=missing
                if failure<=allowed and loss<=cap:
                    return [room,failure,loss]
                return None
            lo,hi=0,min(weight,movable)
            if evaluate(hi) is None:
                return None
            while lo<hi:
                mid=(lo+hi)//2
                if evaluate(mid) is None:
                    lo=mid+1
                else:
                    hi=mid
            return evaluate(lo)
        results.append([missing,[floor(*q) for q in queries]])
    return [total,results]


def capped_request(data):
    if type(data) is not dict or 'charge_capped' not in data:
        return repair_request(data)
    base=dict(data)
    queries=base.pop('charge_capped')
    if (type(queries) is not list or not queries or 'charge_mass' not in base
            or any('charge_'+k in base for k in ('overrun','quantiles','tail','fit','shift','margin','repair'))):
        raise ValueError()
    for args in queries:
        if type(args) is not list or len(args)!=4 or any(type(t) is not int or t<0 for t in args):
            raise ValueError()
    total,reports=distribution(base)
    results=[]
    for missing,rows in reports:
        def plan(limit,allowed,cap,room):
            failed=missing+sum(w for v,w in rows if v>limit)
            loss=sum(max(0,v-limit)*w for v,w in rows)
            moves=[]
            moved=left=0
            right=len(rows)-1
            available=rows[right][1] if rows else 0
            space=room
            while failed>allowed or loss>cap:
                if not room or left>=right:
                    return None
                low=rows[left][0]
                high=rows[right][0]
                saving=high-max(low,limit)
                if saving<=0 or (failed>allowed and low>limit):
                    return None
                need=max(failed-allowed,(loss-cap+saving-1)//saving)
                take=min(available,space,need)
                moves.append([high,low,take])
                moved+=take
                if low<=limit:
                    failed-=take
                loss-=take*saving
                available-=take
                space-=take
                if not available:
                    right-=1
                    available=rows[right][1]
                if not space:
                    left+=1
                    space=room
            return [moved,failed,loss,moves]
        results.append([missing,[plan(*args) for args in queries]])
    return [total,results]


def repair_request(data):
    if type(data) is not dict or 'charge_repair' not in data:
        return margin_request(data)
    base=dict(data)
    queries=base.pop('charge_repair')
    if (type(queries) is not list or not queries or 'charge_mass' not in base
            or any('charge_'+k in base for k in ('overrun','quantiles','tail','fit','shift','margin'))):
        raise ValueError()
    for args in queries:
        if type(args) is not list or len(args)!=3 or any(type(t) is not int or t<0 for t in args):
            raise ValueError()
    total,reports=distribution(base)
    results=[]
    for missing,rows in reports:
        def plan(limit,allowed,cap):
            failed=missing+sum(w for v,w in rows if v>limit)
            loss=sum(max(0,v-limit)*w for v,w in rows)
            low=rows[0][0] if rows else 0
            if missing>allowed or (low>limit and total>allowed):
                return None
            moves=[]
            moved=0
            for value,weight in reversed(rows):
                if failed<=allowed and loss<=cap:
                    break
                saving=value-max(low,limit)
                if saving<=0:
                    break
                take=min(weight,max(failed-allowed,(loss-cap+saving-1)//saving))
                if low<=limit:
                    failed-=take
                loss-=take*saving
                moved+=take
                moves.append([value,low,take])
            if failed>allowed or loss>cap:
                return None
            return [moved,failed,loss,moves]
        results.append([missing,[plan(*args) for args in queries]])
    return [total,results]


def margin_request(data):
    if type(data) is not dict or 'charge_margin' not in data:
        return shift_request(data)
    base=dict(data)
    queries=base.pop('charge_margin')
    if (type(queries) is not list or not queries or 'charge_mass' not in base
            or any('charge_'+k in base for k in ('overrun','quantiles','tail','fit','shift'))):
        raise ValueError()
    for pair in queries:
        if type(pair) is not list or len(pair)!=2 or any(type(t) is not int or t<0 for t in pair):
            raise ValueError()
    total,reports=distribution(base)
    results=[]
    for missing,rows in reports:
        def margin(limit,cap):
            loss=sum(max(0,v-limit)*w for v,w in rows)
            if loss>cap:
                return [0,None,loss]
            peak=max(0,rows[-1][0]-limit) if rows else 0
            moved=0
            for v,w in rows:
                gain=peak-max(0,v-limit)
                if gain<=0:
                    break
                if loss+w*gain>cap:
                    steps=(cap-loss)//gain+1
                    after=loss+steps*gain
                    return [moved+steps,after-gain,after]
                moved+=w
                loss+=w*gain
            return [None,loss,None]
        results.append([missing,[margin(*pair) for pair in queries]])
    return [total,results]


def shift_request(data):
    if type(data) is not dict or 'charge_shift' not in data:
        return fit_request(data)
    base=dict(data)
    queries=base.pop('charge_shift')
    if (type(queries) is not list or not queries or 'charge_mass' not in base
            or any('charge_'+k in base for k in ('overrun','quantiles','tail','fit'))):
        raise ValueError()
    for pair in queries:
        if type(pair) is not list or len(pair)!=2 or any(type(t) is not int or t<0 for t in pair):
            raise ValueError()
    total,reports=distribution(base)
    results=[]
    for missing,rows in reports:
        answers=[]
        for limit,budget in queries:
            highest=rows[-1][0] if rows else 0
            failed=missing
            excess=0
            remaining=budget
            for value,weight in rows:
                move=min(weight,remaining) if value<highest else 0
                remaining-=move
                if value>limit:
                    failed+=weight-move
                    excess+=(weight-move)*(value-limit)
                if highest>limit:
                    failed+=move
                    excess+=move*(highest-limit)
            answers.append([failed,excess,budget-remaining])
        results.append([missing,answers])
    return [total,results]


def fit_request(data):
    if type(data) is not dict or 'charge_fit' not in data:
        return overrun(data)
    base=dict(data)
    budgets=base.pop('charge_fit')
    if (type(budgets) is not list or not budgets or 'charge_mass' not in base
            or any('charge_'+k in base for k in ('overrun','quantiles','tail'))):
        raise ValueError()
    for pair in budgets:
        if type(pair) is not list or len(pair)!=2 or any(type(t) is not int or t<0 for t in pair):
            raise ValueError()
    total,reports=distribution(base)
    results=[]
    for missing,rows in reports:
        knots=[0]+[v for v,w in rows if v>0]
        mass=[0]*len(knots)
        excess=[0]*len(knots)
        for j in range(len(knots)-2,-1,-1):
            mass[j]=mass[j+1]+rows[j-len(knots)+1][1]
            excess[j]=excess[j+1]+(knots[j+1]-knots[j])*mass[j]
        def fit(count,loss):
            if count<missing:
                return None
            lo,hi=-1,len(knots)-1
            while hi-lo>1:
                mid=(lo+hi)//2
                if missing+mass[mid]<=count and excess[mid]<=loss:
                    hi=mid
                else:
                    lo=mid
            if lo<0 or missing+mass[lo]>count:
                return knots[hi]
            return knots[lo]+(excess[lo]-loss+mass[lo]-1)//mass[lo]
        results.append([missing,[fit(*pair) for pair in budgets]])
    return [total,results]


def overrun(data):
    if type(data) is not dict or 'charge_overrun' not in data:
        return tail_mean(data)
    from bisect import bisect_right
    base=dict(data)
    limits=base.pop('charge_overrun')
    if (type(limits) is not list or not limits or any(type(t) is not int or t<0 for t in limits)
            or 'charge_mass' not in base or 'charge_quantiles' in base or 'charge_tail' in base):
        raise ValueError()
    total,reports=distribution(base)
    results=[]
    for missing,rows in reports:
        values=[v for v,w in rows]
        mass=[0]*(len(rows)+1)
        cost=[0]*(len(rows)+1)
        for j in range(len(rows)-1,-1,-1):
            v,w=rows[j]
            mass[j]=mass[j+1]+w
            cost[j]=cost[j+1]+v*w
        answers=[]
        for t in limits:
            j=bisect_right(values,t)
            answers.append([missing+mass[j],mass[j],cost[j]-t*mass[j]])
        results.append([missing,answers])
    return [total,results]


def tail_mean(data):
    if type(data) is not dict or 'charge_tail' not in data:
        return quantiles(data)
    from math import gcd
    base=dict(data)
    levels=base.pop('charge_tail')
    if type(levels) is not list or not levels or 'charge_mass' not in base or 'charge_quantiles' in base:
        raise ValueError()
    for pair in levels:
        if (type(pair) is not list or len(pair)!=2 or any(type(v) is not int for v in pair)
                or not 0<pair[0]<=pair[1]):
            raise ValueError()
    total,reports=distribution(base)
    results=[]
    for missing,rows in reports:
        observed=total-missing
        def mean(p,q):
            if not observed:
                return None
            needed=remaining=observed*p
            cost=0
            for value,w in reversed(rows):
                take=min(remaining,w*q)
                cost+=take*value
                remaining-=take
                if not remaining:
                    break
            factor=gcd(cost,needed)
            return [cost//factor,needed//factor]
        pairs=[]
        for p,q in levels:
            result=mean(p,q)
            pairs.append([None if missing else result,result])
        results.append([missing,pairs])
    return [total,results]


def quantiles(data):
    if type(data) is not dict or 'charge_quantiles' not in data:
        return distribution(data)
    from bisect import bisect_left
    base=dict(data)
    levels=base.pop('charge_quantiles')
    if type(levels) is not list or not levels or 'charge_mass' not in base:
        raise ValueError()
    for pair in levels:
        if (type(pair) is not list or len(pair)!=2 or any(type(v) is not int for v in pair)
                or not 0<pair[0]<=pair[1]):
            raise ValueError()
    total,reports=distribution(base)
    results=[]
    for missing,rows in reports:
        cumulative=[]
        observed=0
        for value,w in rows:
            observed+=w
            cumulative.append(observed)
        def quantile(n,p,q):
            if not n:
                return None
            rank=(n*p+q-1)//q
            pos=bisect_left(cumulative,rank)
            return rows[pos][0] if pos<len(rows) else None
        results.append([missing,[[quantile(total,p,q),quantile(observed,p,q)] for p,q in levels]])
    return [total,results]


def distribution(data):
    if type(data) is not dict or 'charge_mass' not in data:
        return partition(data)
    from bisect import bisect_right
    base=dict(data)
    bands=base.pop('charge_mass')
    top=base.get('charge_limit')
    if base.get('charge_curve') is not True or type(top) is not int or type(bands) is not list or not bands:
        raise ValueError()
    changes={}
    for band in bands:
        if (type(band) is not list or len(band)!=3 or any(type(v) is not int for v in band)
                or not 0<=band[0]<=band[1]<=top or band[2]<1):
            raise ValueError()
        lo,hi,w=band
        changes[lo]=changes.get(lo,0)+w
        changes[hi+1]=changes.get(hi+1,0)-w
    ticks=sorted(changes)
    prefix=[]
    weight=total=last=0
    for tick in ticks:
        total+=(tick-last)*weight
        weight+=changes[tick]
        prefix.append((total,weight))
        last=tick
    def before(x):
        j=bisect_right(ticks,x)-1
        if j<0:
            return 0
        area,height=prefix[j]
        return area+(x-ticks[j])*height
    rows=partition(base)
    hist=[{} for _ in range(1)]
    missing=[0]*len(hist)
    for lo,hi,plan in rows:
        mass=before(hi+1)-before(lo)
        if not mass:
            continue
        for j,item in enumerate([plan]):
            if item is None:
                missing[j]+=mass
            else:
                value=item[1]
                hist[j][value]=hist[j].get(value,0)+mass
    return [total,[[bad,[[v,h[v]] for v in sorted(h)]] for bad,h in zip(missing,hist)]]


def partition(data):
    if type(data) is not dict or 'charge_curve' not in data:
        return point(data)
    base=dict(data)
    if base.pop('charge_curve') is not True or 'motion_price' not in base or 'quality_first' not in base:
        raise ValueError()
    high=base.get('charge_limit')
    if type(high) is not int or high<0:
        raise ValueError()
    def at(value):
        return point(dict(base, charge_limit=value))
    left=at(0)
    pending=[(0,high,left,at(high) if high else left)]
    result=[]
    while pending:
        lo,hi,a,b=pending.pop()
        if a==b:
            if result and result[-1][2]==a:
                result[-1][1]=hi
            else:
                result.append([lo,hi,a])
        else:
            mid=(lo+hi)//2
            pending.append((mid+1,hi,b if mid+1==hi else at(mid+1),b))
            pending.append((lo,mid,a,a if mid==lo else at(mid)))
    return result


def point(data):
    if type(data) is not dict or 'loss_price' not in data:
        return priced(data)
    fee=data['loss_price']
    if type(fee) is not int or fee<1 or 'pace_cost' not in data:
        raise ValueError()
    base={k:v for k,v in data.items() if k!='loss_price'}
    ceiling=base.pop('charge_limit',-1)
    if 'charge_limit' in data and (type(ceiling) is not int or ceiling<0 or 'crop' not in base):
        raise ValueError()
    step=base.pop('width_step',0)
    if type(step) is not int or step<0 or ('width_step' in data and 'charge_limit' not in data):
        raise ValueError()
    motion_price=base.pop('motion_price',[0,0])
    if type(motion_price) is not list or len(motion_price)!=2 or any(type(v) is not int or v<0 for v in motion_price):
        raise ValueError()
    if motion_price!=[0,0] and 'quality_first' not in base:
        raise ValueError()
    quality='quality_first' in base
    if quality and (base.pop('quality_first') is not True or ceiling<0):
        raise ValueError()
    initial=priced(base)
    if initial is None:
        return None
    maximum,speed,loss=base['slack']
    a,b=base['pace_cost']
    source={k:v for k,v in base.items() if k not in ('pace_cost','pace_limit','slack')}
    best=None
    levels={0}
    if 'crop' in source:
        for frame,strip in zip(source['crop'][3],source['corridors']):
            if strip is None:
                continue
            u,v,low,high=strip
            for y,line in enumerate(frame):
                for x in range(len(line)):
                    point=u*x+v*y
                    needed=max(0,low-point,point-high)
                    if needed<=maximum:
                        levels.add(needed)
    result=None
    for width in sorted(levels) if 'crop' in source else range(maximum+1):
        if best is not None and width*b+step*width*(width-1)//2>(ceiling if quality else best[0]):
            break
        strips=[None if r is None else [r[0],r[1],r[2]-width,r[3]+width] for r in source['corridors']]
        for row in frontier(dict(source,corridors=strips)):
            rate,cost,path=row
            if rate<=min(speed,base['pace_limit']) and cost<=loss:
                key=(a*rate+b*width+fee*cost+step*width*(width-1)//2,rate,width,cost)
                charge=key[0]
                if quality:
                    if charge>ceiling:
                        continue
                    key=(cost+motion_price[0]*rate+motion_price[1]*rate*rate,cost,charge,rate,width)
                if best is None or key<best:
                    best=key
                    result=[charge,rate,[width,row]]
        if all(r is None for r in strips):
            break
    return result if result is not None and (ceiling<0 or result[0]<=ceiling) else None


def priced(data):
    if type(data) is not dict or 'pace_cost' not in data:
        return cheapest_speed(data)
    prices=data['pace_cost']
    if type(prices) is not list or len(prices)!=2 or any(type(v) is not int or v<1 for v in prices):
        raise ValueError()
    base={k:v for k,v in data.items() if k!='pace_cost'}
    if 'pace_limit' not in base:
        raise ValueError()
    start=cheapest_speed(base)
    if start is None:
        return None
    width,limit,loss=base['slack']
    rest={k:v for k,v in base.items() if k!='pace_limit'}
    best=None
    for speed in range(start[0],min(limit,base['pace_limit'])+1):
        if best is not None and prices[0]*speed>=best[0]:
            break
        row=previous(dict(rest,slack=[width,speed,loss]))
        if row is None:
            continue
        cost=speed*prices[0]+row[0]*prices[1]
        if best is None or cost<best[0]:
            best=[cost,speed,row]
    return best


def cheapest_speed(data):
    if type(data) is not dict or 'pace_limit' not in data:
        return previous(data)
    target=data['pace_limit']
    if type(target) is not int or target<0:
        raise ValueError()
    base={k:v for k,v in data.items() if k!='pace_limit'}
    if 'slack' not in base:
        raise ValueError()
    previous(base)
    width,speed,loss=base['slack']
    def check(amount):
        return previous(dict(base,slack=[width,amount,loss]))
    return first(0,min(speed,target),check)


def first(low,high,check):
    best=None
    while low<=high:
        mid=(low+high)//2
        result=check(mid)
        if result is None:
            low=mid+1
        else:
            high=mid-1
            best=[mid,result]
    return best


def previous(data):
    if type(data) is not dict or 'slack' not in data:
        return frontier(data)
    if 'corridors' not in data:
        raise ValueError()
    request=data['slack']
    if type(request) is not list or len(request)!=3 or any(type(v) is not int or v<0 for v in request):
        raise ValueError()
    maximum,speed,loss=request
    base={k:v for k,v in data.items() if k!='slack'}
    zero=frontier(base)
    def pick(rows):
        possible=[r for r in rows if r[0]<=speed and r[1]<=loss]
        return possible[-1] if possible else None
    exact=pick(zero)
    if exact is not None:
        return [0,exact]
    low,high=1,maximum
    best=None
    while low<=high:
        mid=(low+high)//2
        strips=[None if r is None else [r[0],r[1],r[2]-mid,r[3]+mid] for r in base['corridors']]
        found=pick(frontier(dict(base,corridors=strips)))
        if found is None:
            low=mid+1
        else:
            best=[mid,found]
            high=mid-1
    return best


from collections import deque


def minima(line, radius):
    result = []
    queue = deque()
    right = 0
    for center in range(len(line)):
        while right < len(line) and right <= center + radius:
            while queue and line[queue[-1]] >= line[right]:
                queue.pop()
            queue.append(right)
            right += 1
        while queue[0] < center - radius:
            queue.popleft()
        result.append(line[queue[0]])
    return result


def travel(line,radius,fee):
    if not fee:
        return minima(line,radius)
    def sweep(values):
        q=deque()
        out=[]
        for i,(cost,point) in enumerate(values):
            candidate=(cost-fee*i,point,i)
            while q and q[-1]>=candidate:
                q.pop()
            q.append(candidate)
            while q[0][2]<i-radius:
                q.popleft()
            out.append((q[0][0]+fee*i,q[0][1]))
        return out
    return [min(a,b) for a,b in zip(sweep(line),reversed(sweep(reversed(line))))]


def route(data, limits, weights, maps, motion, guides, fences, islands, corridors):
    if type(data) is not list or len(data) != 10:
        raise ValueError()
    width, height, dx, dy, caps, frames, exclusions, grids, ticks, cuts = data
    if any(type(v) is not int or v < 0 for v in (width, height, dx, dy)):
        raise ValueError()
    if min(width,height) < 1 or type(frames) is not list or not frames:
        raise ValueError()
    parents = []
    costs = {}
    if type(exclusions) is not list or len(exclusions) != len(frames):
        raise ValueError()
    for frame_index, (frame, rules, (sx,sy,ox,oy), cap) in enumerate(zip(frames, exclusions, grids, caps)):
        if type(frame) is not list or len(frame) < height or len(frame) != len(frames[0]):
            raise ValueError()
        sums = []
        for row in frame:
            if type(row) is not list or len(row) < width or len(row) != len(frames[0][0]):
                raise ValueError()
            if any(type(x) is not int or x < 0 for x in row):
                raise ValueError()
            if not sums:
                sums.append([0]*(len(row)+1))
            line = [0]
            for i, value in enumerate(row, 1):
                line.append(line[-1] + sums[-1][i] - sums[-1][i-1] + (value == 0))
            sums.append(line)
        salience=None
        if maps is not None:
            image=maps[frame_index]
            if type(image) is not list or len(image)!=len(frame):
                raise ValueError()
            salience=[[0]*(len(frame[0])+1)]
            for values in image:
                if type(values) is not list or len(values)!=len(frame[0]) or any(type(v) is not int or v<0 for v in values):
                    raise ValueError()
                line=[0]
                for i,v in enumerate(values,1):
                    line.append(v+line[-1]+salience[-1][i]-salience[-1][i-1])
                salience.append(line)
        if type(rules) is not list or len(rules)!=2:
            raise ValueError()
        keep, zones = rules
        if type(keep) is not list or type(zones) is not list:
            raise ValueError()
        nx, ny = len(frame[0])-width+1, len(frame)-height+1
        blocked = [[0]*(nx+1) for _ in range(ny+1)]
        xmin, xmax, ymin, ymax = 0, nx-1, 0, ny-1
        for index, point in enumerate(keep + zones):
            if type(point) is not list or len(point)!=4 or any(type(i) is not int for i in point):
                raise ValueError()
            if not (0<=point[0]<point[2]<=len(frame[0]) and 0<=point[1]<point[3]<=len(frame)):
                raise ValueError()
            left, top, right, bottom = point
            if index < len(keep):
                xmin, xmax = max(xmin,right-width), min(xmax,left)
                ymin, ymax = max(ymin,bottom-height), min(ymax,top)
                continue
            a, b = max(0,left-width+1), min(nx,right)
            c, d = max(0,top-height+1), min(ny,bottom)
            blocked[c][a] += 1
            blocked[c][b] -= 1
            blocked[d][a] -= 1
            blocked[d][b] += 1
        for y in range(ny):
            row = 0
            for x in range(nx):
                row += blocked[y][x]
                blocked[y][x] = row + (blocked[y-1][x] if y else 0)
        xs = range(nx)
        ys = range(len(frame)-height+1)
        if costs:
            delta = ticks[len(parents)+1]-ticks[len(parents)]
            cut = cuts[len(parents)]
            if cut is None:
                delta = 0
            rx, ry = (len(xs),len(ys)) if cut else (dx*delta,dy*delta)
            if limits is not None:
                lx,ly = limits[len(parents)]
                rx,ry = min(rx,lx),min(ry,ly)
            rows = [travel([(costs[x,y], (x,y)) for x in xs], rx, motion[0]) for y in ys]
            columns = [travel([rows[y][x] for y in ys], ry, motion[1]) for x in xs]
            parents.append({(x,y):columns[x][y][1] for x in xs for y in ys})
        for x in xs:
            for y in ys:
                holes = sums[y+height][x+width] - sums[y][x+width] - sums[y+height][x] + sums[y][x]
                allowed = x % sx == ox and y % sy == oy and xmin <= x <= xmax and ymin <= y <= ymax and blocked[y][x] == 0
                if fences is not None and fences[frame_index] is not None:
                    x0,y0,x1,y1=fences[frame_index]
                    allowed=allowed and x0<=x<=x1 and y0<=y<=y1
                if islands is not None and islands[frame_index] is not None:
                    allowed=allowed and any(a<=x<=c and b<=y<=d for a,b,c,d in islands[frame_index])
                if corridors is not None and corridors[frame_index] is not None:
                    ca,cb,low,high=corridors[frame_index]
                    allowed=allowed and low<=ca*x+cb*y<=high
                outside=0
                if salience is not None:
                    inside=salience[y+height][x+width]-salience[y][x+width]-salience[y+height][x]+salience[y][x]
                    outside=salience[-1][-1]-inside
                if guides is not None and guides[frame_index] is not None:
                    gx,gy,px,py,*radius=guides[frame_index]
                    tolx,toly=radius or (0,0)
                    outside+=px*max(0,abs(gx-x)-tolx)+py*max(0,abs(gy-y)-toly)
                costs[x,y] = (outside+holes*weights[len(parents)] if allowed and holes <= cap else float("inf")) + (columns[x][y][0] if parents else 0)
    total, position = min((cost, point) for point, cost in costs.items())
    if total == float("inf"):
        return []
    path = [position]
    for links in reversed(parents):
        path.append(links[path[-1]])
    return [total, [list(point) for point in reversed(path)]]


def frontier(data):
    corridors=None
    if type(data) is dict and 'corridors' in data:
        corridors=data['corridors']
        if type(corridors) is not list:
            raise ValueError()
        for strip in corridors:
            if strip is None:
                continue
            if type(strip) is not list or len(strip)!=4 or any(type(v) is not int for v in strip):
                raise ValueError()
            a,b,low,high=strip
            if (a==0 and b==0) or low>high:
                raise ValueError()
        data={k:v for k,v in data.items() if k!='corridors'}
    islands=None
    if type(data) is dict and 'islands' in data:
        islands=data['islands']
        if type(islands) is not list:
            raise ValueError()
        for group in islands:
            if group is None:
                continue
            if type(group) is not list:
                raise ValueError()
            for box in group:
                if type(box) is not list or len(box)!=4 or any(type(v) is not int or v<0 for v in box):
                    raise ValueError()
                if box[0]>box[2] or box[1]>box[3]:
                    raise ValueError()
        data={k:v for k,v in data.items() if k!='islands'}
    fences=None
    if type(data) is dict and 'fences' in data:
        fences=data['fences']
        if type(fences) is not list:
            raise ValueError()
        for box in fences:
            if box is None:
                continue
            if type(box) is not list or len(box)!=4 or any(type(v) is not int or v<0 for v in box):
                raise ValueError()
            if box[0]>box[2] or box[1]>box[3]:
                raise ValueError()
        data={k:v for k,v in data.items() if k!='fences'}
    guides=None
    if type(data) is dict and 'guides' in data:
        guides=data['guides']
        if type(guides) is not list:
            raise ValueError()
        for guide in guides:
            if guide is not None and (type(guide) is not list or len(guide) not in (4,6) or any(type(v) is not int or v<0 for v in guide)):
                raise ValueError()
        data={k:v for k,v in data.items() if k!='guides'}
    motion=[0,0]
    if type(data) is dict:
        if set(data)!={'crop','motion'}:
            raise ValueError()
        data,motion=data['crop'],data['motion']
        if type(motion) is not list or len(motion)!=2 or any(type(v) is not int or v<0 for v in motion):
            raise ValueError()
    maps = None
    if type(data) is list and len(data)==14:
        data,maps=data[:13],data[13]
        if type(maps) is not list or type(data[3]) is not list or len(maps)!=len(data[3]):
            raise ValueError()
    weights = None
    if type(data) is list and len(data)==13:
        data,weights=data[:12],data[12]
        if type(weights) is not list or any(type(x) is not int or x<1 for x in weights):
            raise ValueError()
    limits = None
    if type(data) is list and len(data)==12:
        data,limits=data[:11],data[11]
        if type(limits) is not list or type(data[9]) is not list or len(limits)!=len(data[9]):
            raise ValueError()
        for pair in limits:
            if type(pair) is not list or len(pair)!=2 or any(type(x) is not int or x<0 for x in pair):
                raise ValueError()
    if type(data) is list and len(data)==11:
        data, holds = data[:10], data[10]
        cuts = data[-1]
        if type(holds) is not list or type(cuts) is not list or len(holds)!=len(cuts):
            raise ValueError()
        if any(type(h) is not bool or type(c) is not bool or (h and c) for h,c in zip(holds,cuts)):
            raise ValueError()
        data[-1] = [None if h else c for h,c in zip(holds,cuts)]
    elif type(data) is list and len(data)==10 and type(data[-1]) is list and any(type(c) is not bool for c in data[-1]):
        raise ValueError()
    if type(data) is not list or len(data) != 10:
        raise ValueError()
    w, h, caps, frames, exclusions, grids, ticks, horizontal, vertical, cuts = data
    if type(frames) is not list or type(cuts) is not list or len(cuts)!=len(frames)-1 or any(x is not None and type(x) is not bool for x in cuts):
        raise ValueError()
    if any(type(v) is not int or v<1 for v in (horizontal,vertical)):
        raise ValueError()
    if type(frames) is not list or type(grids) is not list or len(grids)!=len(frames):
        raise ValueError()
    if type(caps) is not list or len(caps)!=len(frames) or any(type(c) is not int or c<0 for c in caps):
        raise ValueError()
    if type(ticks) is not list or len(ticks)!=len(frames) or any(type(v) is not int or v<0 for v in ticks):
        raise ValueError()
    if any(a>=b for a,b in zip(ticks,ticks[1:])):
        raise ValueError()
    for grid in grids:
        if type(grid) is not list or len(grid)!=4 or any(type(x) is not int for x in grid):
            raise ValueError()
        sx,sy,ox,oy=grid
        if not (0<=ox<sx and 0<=oy<sy):
            raise ValueError()
    if weights is None:
        weights=[1]*len(frames)
    if len(weights)!=len(frames):
        raise ValueError()
    if guides is not None and len(guides)!=len(frames):
        raise ValueError()
    if fences is not None and len(fences)!=len(frames):
        raise ValueError()
    if islands is not None and len(islands)!=len(frames):
        raise ValueError()
    if corridors is not None and len(corridors)!=len(frames):
        raise ValueError()
    def query(r):
        return route([w, h, r*horizontal, r*vertical, caps, frames, exclusions, grids, ticks, cuts], limits, weights, maps, motion, guides, fences, islands, corridors)
    zero = query(0)
    maximum = max(len(frames[0])-h, len(frames[0][0])-w)
    last = query(maximum) if maximum else zero
    if not last:
        return []
    rows = [[0, *zero]] if zero else []
    while not rows or rows[-1][1] > last[0]:
        lo = rows[-1][0]+1 if rows else 1
        hi = maximum
        while lo < hi:
            mid = (lo+hi)//2
            candidate = query(mid)
            if candidate and (not rows or candidate[0] < rows[-1][1]):
                hi = mid
            else:
                lo = mid+1
        rows.append([lo, *query(lo)])
    return rows


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap | https://github.com/mitty93-lang/NULLIFY", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)
