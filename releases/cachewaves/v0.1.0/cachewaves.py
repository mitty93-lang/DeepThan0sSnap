"""Plan bounded request waves against a declared single-device dense KV cache."""
import argparse,csv,hashlib,io,json,sys
from pathlib import Path
from pagebudget import plan,integer,fields,unique

def allocate(raw):
    doc=json.loads(raw,object_pairs_hook=unique)
    fields(doc,"layout requests max_parallel max_waves")
    max_parallel=integer(doc["max_parallel"],1,1024)
    max_waves=integer(doc["max_waves"],1,256)
    layout,requests=doc["layout"],doc["requests"]
    if type(requests) is not list or not 1<=len(requests)<=2000:
        raise ValueError("expected 1–2000 request records")
    baseline=plan({"layout":layout,"requests":requests})
    pages=baseline["capacity_blocks"]; page=baseline["bytes_per_block_all_layers"]
    details={r["id"]:r for r in requests}; waves=[]; held=[]
    def hold(r,reason):
        held.append({"id":r["id"],"reason":reason,"required_pages":r["pages"]})
    for r in sorted(baseline["requests"],key=lambda q:(-q["pages"],q["id"])):
        if r["outcome"]=="context_limit_exceeded":
            hold(r,"context_limit_exceeded");continue
        if r["pages"]>pages:
            hold(r,"cannot_fit_single_wave");continue
        selected=next((w for w in waves if len(w["requests"])<max_parallel and w["reserved_pages"]+r["pages"]<=pages),None)
        if selected is None:
            if len(waves)==max_waves:
                hold(r,"declared_wave_limit_reached");continue
            selected={"wave":len(waves)+1,"reserved_pages":0,"requests":[]};waves.append(selected)
        selected["reserved_pages"]+=r["pages"]
        selected["requests"].append({"id":r["id"],"pages":r["pages"],"reserved_tokens":r["tokens"]})
    for w in waves:
        actual=plan({"layout":layout,"requests":[details[r["id"]] for r in w["requests"]]})
        if actual["admitted_blocks"]!=w["reserved_pages"] or any(r["outcome"]!="admitted" for r in actual["requests"]):
            raise RuntimeError("internal wave check failed")
        w["reservation_bytes"]=w["reserved_pages"]*page
        w["remaining_cache_bytes"]=layout["cache_bytes"]-w["reservation_bytes"]
    total=sum(len(w["requests"]) for w in waves)
    if total+len(held)!=len(requests):
        raise RuntimeError("request accounting mismatch")
    return {"schema":"deepthan0ssnap.cachewaves.v1","input_sha256":hashlib.sha256(raw).hexdigest(),"algorithm":"first_fit_decreasing_pages_then_id","page_bytes":page,"per_wave_cache_pages":pages,"wave_count":len(waves),"planned_requests":total,"held_requests":sorted(held,key=lambda q:q["id"]),"waves":waves}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("scenario",type=Path);p.add_argument("--csv",action="store_true");a=p.parse_args()
    try:
        with a.scenario.open("rb") as f:b=f.read(2**20+1)
        if len(b)>2**20:raise ValueError("input exceeds 2 MiB")
        o=allocate(b)
        if a.csv:
            s=io.StringIO(newline="");w=csv.writer(s);w.writerow(("request_id","wave","pages","status"))
            for v in o["waves"]:w.writerows((r["id"],v["wave"],r["pages"],"planned") for r in v["requests"])
            w.writerows((r["id"],"",r["required_pages"],r["reason"]) for r in o["held_requests"])
            sys.stdout.write(s.getvalue())
        else:print(json.dumps(o,indent=2))
        return int(bool(o["held_requests"]))
    except (OSError,ValueError,RecursionError) as e:
        print("invalid cache scenario: "+str(e),file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
