#!/usr/bin/env python3
"""Run a prompt against explicit local Qwen3 thinking budgets."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import time
from runtime_support import runtime, request, InputError

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
PRESETS={"off":("off",0),"brief":("on",32),"extended":("on",128)}
THINK=re.compile(r"</?think\b",re.I)


def tuning(profile,override,max_output):
    mode,budget=PRESETS[profile]
    if override is not None:
        if mode=="off" or not 1<=override<=512:
            raise ValueError("custom budget requires brief or extended and 1–512 tokens")
        budget=override
    if not budget+16<=max_output<=768:
        raise ValueError("output cap must reserve at least 16 tokens beyond the thinking budget and not exceed 768")
    return mode,budget


def text_prompt(path):
    with path.open("rb") as f:
        raw=f.read(12_001)
    if len(raw)>12_000:
        raise ValueError("prompt exceeds 12,000 UTF-8 bytes")
    text=raw.decode("utf-8")
    if not text.strip() or any(ord(c)<32 and c not in "\t\n\r" for c in text):
        raise ValueError("prompt file must be nonempty UTF-8 text")
    return text,hashlib.sha256(raw).hexdigest()


def compose(reply,profile,budget,elapsed,prompt_sha,trace_tokens):
    try:
        choice=reply["choices"][0]
        usage=reply["usage"]
        content=choice["message"].get("content")
        if content is None:
            content=""
        if not isinstance(content,str) or THINK.search(content):
            raise ValueError("model returned unseparated thinking text")
        pt,ct=usage["prompt_tokens"],usage["completion_tokens"]
        if type(pt)!=int or type(ct)!=int or pt<0 or ct<0:
            raise ValueError("runtime returned invalid token usage")
        finish=choice["finish_reason"]
        if finish not in ("stop","length"):
            raise ValueError("runtime returned an unsupported finish reason")
    except (KeyError,TypeError,IndexError,AttributeError) as exc:
        raise ValueError("runtime returned an invalid response") from exc
    if profile=="off" and trace_tokens:
        raise ValueError("runtime returned nonempty thinking output in off mode")
    return {"schema":"thought-dial.observation/v1","profile":profile,"configured_thinking_budget":budget,
            "observed_reasoning_tokens_retokenized":trace_tokens,"prompt_sha256":prompt_sha,
            "prompt_tokens":pt,"completion_tokens":ct,"model_latency_ms":round(elapsed*1000),
            "finish_reason":finish,"answer":content}


def run(binary,model,threads,profile,override,output,prompt,sha):
    mode,budget=tuning(profile,override,output)
    with runtime(binary,model,threads,mode,budget) as (port,key):
        # Enforce an input bound before producing a response. The extra room is reserved for the template.
        tok=request(port,key,"/tokenize",{"content":prompt,"add_special":False})
        if len(tok.get("tokens",[]))>2800:
            raise ValueError("prompt exceeds the 2,800-token bound for this runtime")
        body={"model":"thoughtdial","messages":[{"role":"user","content":prompt}],
              "temperature":0,"max_tokens":output,"stream":False,"seed":123,
              "chat_template_kwargs":{"enable_thinking":mode=="on"}}
        start=time.monotonic()
        response=request(port,key,"/v1/chat/completions",body,timeout=110)
        elapsed=time.monotonic()-start
        choice=response["choices"][0]["message"]
        trace=choice.get("reasoning_content") or ""
        if not isinstance(trace,str):
            raise ValueError("runtime returned invalid thinking metadata")
        n=0 if not trace else len(request(port,key,"/tokenize",{"content":trace,"add_special":False})["tokens"])
        return compose(response,profile,budget,elapsed,sha,n)


def main():
    print(ATTR,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("prompt",type=Path,help="UTF-8 prompt file")
    p.add_argument("--llama-server",type=Path,required=True)
    p.add_argument("--model",type=Path,required=True)
    p.add_argument("--mode",choices=(*PRESETS,"compare"),default="brief")
    p.add_argument("--thinking-tokens",type=int)
    p.add_argument("--max-output",type=int,default=256)
    p.add_argument("--threads",type=int,default=2)
    a=p.parse_args()
    try:
        if not 1<=a.threads<=32:
            raise ValueError("choose 1–32 CPU threads")
        if a.mode=="compare" and a.thinking_tokens is not None:
            raise ValueError("compare uses the fixed preset budgets")
        prompt,sha=text_prompt(a.prompt)
        modes=tuple(PRESETS) if a.mode=="compare" else (a.mode,)
        for profile in modes:
            tuning(profile,a.thinking_tokens,a.max_output)
        observations=[run(a.llama_server.resolve(),a.model.resolve(),a.threads,m,a.thinking_tokens,a.max_output,prompt,sha) for m in modes]
        print(json.dumps({"model":"Qwen3-0.6B-Q8_0","observations":observations},ensure_ascii=True,indent=2))
        return 0
    except (OSError,ValueError,RuntimeError,KeyError,IndexError,TypeError) as exc:
        print(f"ThoughtDial: {exc}",file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(main())
