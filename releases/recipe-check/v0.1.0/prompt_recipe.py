"""RecipeCheck: version-pinned text-only prompt encoding and token budgets."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
REPO="deepseek-ai/DeepSeek-V4.1-Flash-1017"
REV="08c8657f02291e11b6f6b63e0e16014f8e748518"
TOKEN_SHA="c90dfa01249db1be4245780a052ede752e1361c612ac6d08e2bdada7d599476b"
BOS="<｜begin▁of▁sentence｜>"
EOS="<｜end▁of▁sentence｜>"
SYSTEM="<｜System｜>"
USER="<｜User｜>"
ASSIST="<｜Assistant｜>"
CHAT="</think>"
MARKER=re.compile(r"<[｜|]|[｜|]DSML[｜|]|</?think>|</?image>|</?tool_result>",re.IGNORECASE)
CAP=1024*1024


def reject(pairs):
    obj={}
    for k,v in pairs:
        if k in obj:raise ValueError("Duplicate JSON member.")
        obj[k]=v
    return obj


def safe(s):
    return isinstance(s,str) and bool(s.strip()) and not MARKER.search(s) and not any(0xd800<=ord(c)<=0xdfff for c in s)


def render(messages):
    if not isinstance(messages,list) or not 1<=len(messages)<=256:
        raise ValueError("Supply 1–256 text-only messages.")
    parts=[BOS]
    required="user"
    for i,row in enumerate(messages):
        if not isinstance(row,dict) or set(row)!={"role","content"} or not safe(row["content"]):
            raise ValueError(f"Message {i+1} has invalid text, fields or a reserved marker.")
        role=row["role"];text=row["content"]
        if role=="system" and i==0:
            parts.extend((SYSTEM,text))
            continue
        if role!=required:
            raise ValueError("Use one optional initial system message, then alternating user and assistant messages.")
        if role=="user":
            parts.extend((USER,text,ASSIST,CHAT));required="assistant"
        else:
            parts.extend((text,EOS));required="user"
    if required!="assistant":
        raise ValueError("A generation prompt must end with a user turn.")
    return "".join(parts)


def decode(completion):
    if not isinstance(completion,str):raise ValueError("Completion must be a JSON string.")
    if not completion.endswith(EOS):raise ValueError("Missing completion end marker.")
    answer=completion[:-len(EOS)]
    if not safe(answer):raise ValueError("Completion contains a reserved marker or has no display text.")
    return {"role":"assistant","content":answer,"finish_reason":"stop"}


def bounded(file,n):
    with Path(file).open("rb") as f:b=f.read(n+1)
    if len(b)>n:raise ValueError("Input exceeds size limit.")
    return b


def parse(file):
    return json.loads(bounded(file,CAP).decode("utf-8"),object_pairs_hook=reject)


def encode(tokfile,messages,context,generate,emit=False):
    from tokenizers import Tokenizer
    raw=bounded(tokfile,16*1024*1024)
    if sha256(raw).hexdigest()!=TOKEN_SHA:
        raise ValueError("Unexpected tokenizer SHA-256 for the pinned model revision.")
    if not 1<=context<=1_000_000 or not 0<=generate<=384_000:
        raise ValueError("Context or generation budget outside supported bounds.")
    tok=Tokenizer.from_str(raw.decode("utf-8"))
    prompt=render(messages)
    tokens=tok.encode(prompt,add_special_tokens=False).ids
    allowed={tok.token_to_id(BOS),tok.token_to_id(EOS)}
    special={i for i,t in tok.get_added_tokens_decoder().items() if t.special}
    if not tokens or tokens[0]!=tok.token_to_id(BOS) or any(i in special-allowed for i in tokens):
        raise ValueError("Unexpected special IDs in rendered prompt.")
    if tokens.count(tok.token_to_id(BOS))!=1 or tokens.count(tok.token_to_id(EOS))!=sum(m["role"]=="assistant" for m in messages):
        raise ValueError("Unexpected start or end token count.")
    total=len(tokens)+generate
    out={"attribution":ATTR,"model":REPO,"revision":REV,"tokenizer_sha256":TOKEN_SHA,
         "prompt_sha256":sha256(prompt.encode()).hexdigest(),"prompt_tokens":len(tokens),
         "reserved_output_tokens":generate,"context_tokens":context,"fits":total<=context,
         "excess_tokens":max(total-context,0)}
    if emit:out.update(prompt=prompt,token_ids=tokens)
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="mode",required=True)
    a=sub.add_parser("encode");a.add_argument("tokenizer");a.add_argument("messages")
    a.add_argument("--context-tokens",type=int,required=True);a.add_argument("--output-tokens",type=int,required=True)
    a.add_argument("--emit",action="store_true")
    b=sub.add_parser("decode");b.add_argument("completion")
    a=p.parse_args()
    try:
        if a.mode=="encode":
            out=encode(a.tokenizer,parse(a.messages),a.context_tokens,a.output_tokens,a.emit)
        else:out=decode(parse(a.completion))
    except (OSError,ValueError,ImportError,TypeError,RecursionError) as e:
        p.exit(2,"recipe-check: "+str(e)+"\n")
    print(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2))
    return int(not out.get("fits",True))


if __name__=="__main__":
    raise SystemExit(main())
