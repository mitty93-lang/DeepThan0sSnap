"""Validate a captured Alibaba Model Studio text SSE stream without network access."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

REGIONS=("cn-beijing","us-east-1","ap-southeast-1","eu-central-1","ap-northeast-1","cn-hongkong")
HOST=re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.("+"|".join(REGIONS)+r")\.maas\.aliyuncs\.com")
MODEL=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}")
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate key")
        d[k]=v
    return d
def stamp(data):
    return hashlib.sha256(data).hexdigest()
def events(raw):
    if len(raw)>4<<20:raise ValueError("capture exceeds 4 MiB")
    lines=raw.decode('utf-8-sig').replace('\r\n','\n').replace('\r','\n').split('\n')
    buf=[]
    for line in lines:
        if not line:
            if buf:
                yield '\n'.join(buf);buf=[]
            continue
        if line.startswith(':'):continue
        field,sep,value=line.partition(':')
        if field=='data':
            buf.append(value[1:] if value.startswith(' ') else value)
    if buf:raise ValueError("unterminated SSE event")
def validate(raw,metadata_raw):
    if len(metadata_raw)>16384:raise ValueError("metadata exceeds 16 KiB")
    m=json.loads(metadata_raw.decode('utf-8'),object_pairs_hook=unique)
    if not isinstance(m,dict) or set(m)!={'region','host','model'} or any(not isinstance(v,str) for v in m.values()):
        raise ValueError("expected region, host, model metadata")
    match=HOST.fullmatch(m['host'])
    if not match or match.group(1)!=m['region'] or not MODEL.fullmatch(m['model']):
        raise ValueError("region, captured host and model declarations are inconsistent")
    parts=[];finish=None;usage=None;done=False;n=0;stream=None
    for event in events(raw):
        if done:raise ValueError("unexpected event after completion marker")
        if event=='[DONE]':
            if not finish:raise ValueError("completion marker without prior finish")
            done=True;continue
        n+=1
        if n>10000:raise ValueError("capture has more than 10,000 events")
        row=json.loads(event,object_pairs_hook=unique)
        if not isinstance(row,dict) or row.get('object')!='chat.completion.chunk' or row.get('model')!=m['model']:
            raise ValueError("chunk shape or model mismatch")
        sid=row.get('id')
        if not isinstance(sid,str) or not sid or len(sid)>128 or (stream is not None and stream!=sid):
            raise ValueError("inconsistent capture ID")
        stream=sid
        choices=row.get('choices')
        if not isinstance(choices,list) or len(choices)>1:raise ValueError("expected a single text-only choice")
        consumed=row.get('usage')
        if consumed is not None:
            names=('prompt_tokens','completion_tokens','total_tokens')
            if choices or not finish or usage or not isinstance(consumed,dict) or any(type(consumed.get(k)) is not int or consumed[k]<0 for k in names):
                raise ValueError("invalid usage event")
            usage={k:consumed[k] for k in names}
            if usage['prompt_tokens']+usage['completion_tokens']!=usage['total_tokens']:
                raise ValueError("usage totals do not add up")
        elif not choices:
            raise ValueError("missing content in non-usage event")
        if choices:
            c=choices[0]
            if finish or not isinstance(c,dict) or type(c.get('index')) is not int or c['index']!=0 or not isinstance(c.get('delta'),dict):
                raise ValueError("invalid text-only choice or choice after finish")
            delta=c['delta']
            if set(delta)-{'content','role','reasoning_content'} or delta.get('role') not in {None,'assistant'}:
                raise ValueError("only plain assistant text is supported")
            for k in ('content','reasoning_content'):
                if k in delta and delta[k] is not None and not isinstance(delta[k],str):
                    raise ValueError("invalid text fragment")
            if delta.get('content'):parts.append(delta['content'])
            f=c.get('finish_reason')
            if f is not None:
                if f not in ('stop','length','content_filter'):raise ValueError("unsupported finish reason")
                finish=f
    if not done:raise ValueError("capture lacks terminal marker")
    encoded=''.join(parts).encode('utf-8')
    return dict(schema='deepthan0ssnap.delta-receipt.v1',declared_region=m['region'],declared_model=m['model'],
                sse_sha256=stamp(raw),metadata_sha256=stamp(metadata_raw),completion_utf8_bytes=len(encoded),
                completion_sha256=stamp(encoded),finish_reason=finish,data_events=n,usage=usage)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('capture',type=Path);p.add_argument('metadata',type=Path);a=p.parse_args()
    try:
        with a.capture.open('rb') as f:raw=f.read((4<<20)+1)
        with a.metadata.open('rb') as f:meta=f.read(16385)
        r=validate(raw,meta)
    except (ValueError,OSError,RecursionError,TypeError) as exc:
        print(f"Capture rejected: {exc}",file=sys.stderr);return 2
    print(json.dumps(r,sort_keys=True,indent=2))
    return 0
if __name__=='__main__':sys.exit(main())
