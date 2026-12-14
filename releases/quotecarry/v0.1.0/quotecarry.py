"""Propose a new quotation lock after independently reviewed revision mapping."""
import argparse
from pathlib import Path
import json
from quotetrace import bounded, digest,loads,parse_packet,pin,verify,integer

def fields(x,k):
    if type(x) is not dict or set(x)!=set(k.split()):raise ValueError("expected fields: "+k)
def carry(old_raw,old_manifest,new_raw,policy_raw):
    p=loads(policy_raw);fields(p,"old_manifest_sha256 candidate_packet_sha256 revision_map")
    if p["old_manifest_sha256"]!=digest(old_manifest) or p["candidate_packet_sha256"]!=digest(new_raw):
        raise ValueError("a reviewed input digest does not match")
    old_m=loads(old_manifest);status=verify(old_raw,old_m)
    if not status["valid"]:raise ValueError("old QuoteTrace lock did not verify")
    old,_=parse_packet(old_raw);new,failed=parse_packet(new_raw)
    moves=p["revision_map"]
    if type(moves) is not dict or set(moves)!={j["id"] for j in old_m["quotes"]}:
        raise ValueError("one explicit candidate revision is required for every prior selection")
    rows=[]; proposed=[]
    for r in old_m["quotes"]:
        i=r["id"]; candidate=moves[i]
        if not integer(candidate) or candidate not in new:raise ValueError("a mapped revision is missing from the candidate packet")
        prev=r["revision"]
        piece=old[prev]["text"][r["start_byte"]:r["end_byte"]]
        data=new[candidate]["text"];a=data.find(piece)
        reason=None
        if a<0:reason="no_exact_match"
        elif data.find(piece,a+1)>=0:reason="multiple_exact_matches"
        elif old[prev]["stage"]!=new[candidate]["stage"]:reason="retrieval_stage_changed"
        if reason is None:
            proposed.append(dict(id=i,revision=candidate,start_byte=a,end_byte=a+len(piece)))
        rows.append(dict(id=i,previous_revision=prev,mapped_revision=candidate,hold=reason,
            proposed_span=[a,a+len(piece)] if reason is None else None))
    ready=len(proposed)==len(rows)
    fresh=pin(new_raw,{"quotes":proposed}) if ready else None
    if fresh is not None and not verify(new_raw,fresh)["valid"]:raise ValueError("candidate lock did not reverify")
    return dict(schema="deepthan0ssnap.quote-carry.v1",all_matches_unique=ready,policy_sha256=digest(policy_raw),
                candidate_capture_failures=failed,quotes=rows,proposed_manifest=fresh)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("previous_packet","previous_manifest","candidate_packet","policy"):p.add_argument(k,type=Path)
    a=p.parse_args()
    try:r=carry(*(bounded(getattr(a,k)) for k in ("previous_packet","previous_manifest","candidate_packet","policy")))
    except (OSError,ValueError,TypeError,RecursionError) as e:p.exit(2,"QuoteCarry: "+str(e)+"\n")
    print(json.dumps(r,indent=2,sort_keys=True));return int(not r["all_matches_unique"])
if __name__=="__main__":raise SystemExit(main())
