"""Validate an already local safetensors checkpoint before a distribution handoff."""
import argparse,hashlib,json,sys
from pathlib import Path
from archmatch import evaluate
from tensormanifest import inspect,load_index
MAX_BYTES=64*2**30
def sha(b):return hashlib.sha256(b).hexdigest()
def regular(path):
    if path.is_symlink() or not path.is_file():raise ValueError("expected a regular local file, without a symlink")
    return path
def read(path,n):
    with regular(path).open("rb") as f:b=f.read(n+1)
    if len(b)>n:raise ValueError("local metadata exceeds limits")
    return b
def preflight(root,evidence):
    if root.is_symlink() or not root.is_dir():raise ValueError("expected a local checkpoint directory")
    cb=read(root/"config.json",1<<20); eb=read(evidence,1<<20); ib=read(root/"index.json",16<<20)
    ar=evaluate(cb,eb)
    idx,_=load_index(root/"index.json")
    named=sorted(set(idx.values()))
    actual=sorted(p.name for p in root.glob("*.safetensors"))
    if actual!=named:raise ValueError("checkpoint shard filenames do not exactly match the index")
    if sum(regular(root/n).stat().st_size for n in named)>MAX_BYTES:raise ValueError("checkpoint exceeds 64 GiB")
    inventory=inspect(root,root/"index.json",True)
    source_files={"config.json":sha(cb),"index.json":sha(ib)}
    source_files.update((s["file"],s["sha256"]) for s in inventory["shards"])
    if read(root/"config.json",1<<20)!=cb or read(root/"index.json",16<<20)!=ib:
        raise ValueError("config or index changed during preflight")
    lock={"format":"modelintake.artifact-lock.v1","evidence_sha256":sha(eb),"files_sha256":source_files}
    reasons=[]
    if not inventory["matches"]:reasons.append("index_disagrees_with_tensor_structure")
    if ar["decision"]!="native_architecture_evidence_found":reasons.append("architecture_not_uniquely_evidenced")
    if any(r["native_evidence_url"] is None for r in ar["architectures"]):reasons.append("unmatched_architecture_declaration")
    if ar["review_flags"]["auto_map_declared"]:reasons.append("custom_code_declared")
    if ar["review_flags"]["quantization_declared"]:reasons.append("quantization_review_needed")
    return {"ready_for_handoff":not reasons,"reasons":reasons,"tensors":inventory["tensor_count"],"payload_bytes":inventory["payload_bytes"],"architecture":ar,"index_findings":inventory["problems"],"candidate_lock":lock}
def verify(root,evidence,baseline):
    output=preflight(root,evidence)
    actual=output["candidate_lock"]
    want=json.loads(read(baseline,65536))
    if type(want) is not dict or set(want)!=set(actual) or want.get("format")!="modelintake.artifact-lock.v1" or type(want.get("files_sha256")) is not dict:
        raise ValueError("invalid expected lock")
    mismatches=sorted(k for k in want["files_sha256"].keys()|actual["files_sha256"].keys() if want["files_sha256"].get(k)!=actual["files_sha256"].get(k))
    if want["evidence_sha256"]!=actual["evidence_sha256"]:mismatches.append("architecture-evidence")
    output["lock_mismatches"]=mismatches
    if mismatches:
        output["reasons"].append("baseline_digest_mismatch");output["ready_for_handoff"]=False
    return output
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("preflight","lock","verify"));p.add_argument("checkpoint",type=Path);p.add_argument("evidence",type=Path)
    p.add_argument("--expected-lock",type=Path);a=p.parse_args()
    try:
        if (a.mode=="verify")!=(a.expected_lock is not None):
            raise ValueError("use --expected-lock exactly in verify mode")
        x=verify(a.checkpoint,a.evidence,a.expected_lock) if a.mode=="verify" else preflight(a.checkpoint,a.evidence)
        # A failed validation never generates an apparently clean standalone lock.
        detail=x["candidate_lock"] if a.mode=="lock" and x["ready_for_handoff"] else x
        print(json.dumps(detail,indent=2,sort_keys=True))
        return int(not x["ready_for_handoff"])
    except (OSError,ValueError,RecursionError) as e:
        print("checkpoint intake invalid: "+str(e),file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
