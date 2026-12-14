"""Audit a local Anthropic Messages-compatible text event stream."""
import argparse
import hashlib
import json
from pathlib import Path
import re

LIMIT=2**21
SAFE=re.compile(r"[A-Za-z0-9][A-Za-z0-9_:@./-]{0,159}\Z")
COUNTERS={"input_tokens","output_tokens","cache_creation_input_tokens","cache_read_input_tokens"}


def pairs(raw):
    result={}
    for k,v in raw:
        if k in result:
            raise ValueError("duplicate event object key")
        result[k]=v
    return result


def valid_id(value):
    return isinstance(value,str) and SAFE.fullmatch(value) is not None


def events(b):
    if len(b)>LIMIT:
        raise ValueError("capture exceeds 2 MiB")
    text=b.decode("utf-8-sig").replace("\r\n","\n").replace("\r","\n")
    if text and not text.endswith("\n"):
        raise ValueError("capture has an unterminated trailing line")
    data=[]
    event=None
    rows=0
    for line in text.split("\n")[:-1]:
        if not line:
            if data or event is not None:
                rows+=1
                if rows>20000 or not event or not data:
                    raise ValueError("event missing data/type or event limit exceeded")
                try:
                    obj=json.loads("\n".join(data),object_pairs_hook=pairs)
                except ValueError as e:
                    raise ValueError(f"event {rows}: malformed JSON") from e
                if not isinstance(obj,dict) or obj.get("type")!=event:
                    raise ValueError(f"event {rows}: SSE type and JSON type disagree")
                yield rows,event,obj
                event=None
                data=[]
            continue
        if line.startswith(":"): continue
        k,_,v=line.partition(":")
        v=v.removeprefix(" ")
        if k=="event":
            if event is not None:
                raise ValueError("duplicate SSE event line")
            event=v
        elif k=="data":
            data.append(v)
    if data or event is not None:
        raise ValueError("capture ends before the last event separator")


def audit(b, include=False):
    meta=None
    usage={}
    active=None
    blocks=[]
    stopped=False
    stop_reason=None
    count=0
    def fail(n,reason):
        raise ValueError(f"event {n}: {reason}")
    def meter(n,u):
        if not isinstance(u,dict):
            fail(n,"expected usage object")
        for k in COUNTERS & u.keys():
            v=u[k]
            if type(v)!=int or not 0<=v<=10**10 or v<usage.get(k,0):
                fail(n,"invalid or decreasing cumulative usage")
            usage[k]=v
    for n,t,x in events(b):
        count=n
        if t=="ping": continue
        if t=="error": fail(n,"provider reported an error")
        if stopped: fail(n,"additional event after message_stop")
        if t=="message_start":
            m=x.get("message")
            if meta is not None or not isinstance(m,dict) or m.get("type")!="message" or m.get("role")!="assistant" or m.get("content")!=[] or not valid_id(m.get("id")) or not valid_id(m.get("model")):
                fail(n,"invalid or repeated message_start")
            meta={k:m[k] for k in ("id","model")}
            meter(n,m.get("usage"))
            if "input_tokens" not in usage:
                fail(n,"missing initial input token count")
            continue
        if meta is None:
            fail(n,"event precedes message_start")
        if t=="content_block_start":
            index,block=x.get("index"),x.get("content_block")
            if stop_reason is not None or active is not None or type(index)!=int or index!=len(blocks) or not isinstance(block,dict) or block.get("type")!="text" or not isinstance(block.get("text"),str):
                fail(n,"invalid, overlapping or unsupported content block")
            active=[block["text"]]
        elif t=="content_block_delta":
            d=x.get("delta")
            if active is None or type(x.get("index"))!=int or x["index"]!=len(blocks) or not isinstance(d,dict) or d.get("type")!="text_delta" or not isinstance(d.get("text"),str):
                fail(n,"unexpected or unsupported content delta")
            active.append(d["text"])
        elif t=="content_block_stop":
            if active is None or type(x.get("index"))!=int or x["index"]!=len(blocks):
                fail(n,"unexpected content block stop")
            blocks.append("".join(active))
            active=None
        elif t=="message_delta":
            d=x.get("delta")
            if active is not None or not isinstance(d,dict):
                fail(n,"message_delta precedes closed content or is malformed")
            reason=d.get("stop_reason")
            if reason is not None:
                if not valid_id(reason) or reason in ("tool_use","pause_turn") or (stop_reason is not None and reason!=stop_reason):
                    fail(n,"unexpected, conflicting or unsupported stop reason")
                stop_reason=reason
            meter(n,x.get("usage"))
        elif t=="message_stop":
            if active is not None or not stop_reason or "output_tokens" not in usage:
                fail(n,"message_stop lacks closed content, terminal reason or token count")
            stopped=True
        else:
            fail(n,"unsupported event type")
    if not stopped:
        raise ValueError("capture has no complete message_stop")
    report={"message":meta,"events_seen":count,"capture_sha256":hashlib.sha256(b).hexdigest(),
            "usage":usage,"stop_reason":stop_reason,"blocks":[]}
    for i,s in enumerate(blocks):
        raw=s.encode("utf-8")
        row={"index":i,"utf8_bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
        if include:
            row["text"]=s
        report["blocks"].append(row)
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture",type=Path)
    p.add_argument("--include-text",action="store_true")
    a=p.parse_args()
    try:
        with a.capture.open("rb") as f:
            b=f.read(LIMIT+1)
        print(json.dumps(audit(b,a.include_text),indent=2,sort_keys=True))
    except (OSError,ValueError,RecursionError) as e:
        p.exit(2,f"stream error: {e}\n")


if __name__=="__main__":
    main()
