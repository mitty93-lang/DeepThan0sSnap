"""GapFill: local non-thinking fill-in-the-middle candidate generation."""
import argparse
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
GGUF_SHA="ba550bff0dffde915a7c591f9ce2dcc502b39a21073dc24c30f9d408c9829cdc"
BIN_SHA="7119bef261611b26f326f7c4da4dc3fdeb7bb28e2faf1ec392bda7b21215ef52"
BUILD="b12977"
EOS=" [end of text]\n\n\n"
MAX_CONTEXT_BYTES=4096
MAX_REQUEST_BYTES=32768


def hash_file(path,limit):
    p=Path(path)
    if p.is_symlink() or not p.is_file() or p.stat().st_size>limit:
        raise ValueError("Unexpected runtime or model file type or size.")
    h=sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()


def unique(rows):
    d={}
    for key,value in rows:
        if key in d:raise ValueError("Duplicate JSON member.")
        d[key]=value
    return d


def parts(data):
    if not isinstance(data,dict) or set(data)!={"prefix","suffix","format"}:
        raise ValueError("Request needs prefix, suffix and format.")
    a,b,m=(data[k] for k in ("prefix","suffix","format"))
    if m not in ("text","python") or not isinstance(a,str) or not isinstance(b,str) or not a or not b:
        raise ValueError("Use two nonempty UTF-8 strings and text or python.")
    for s in (a,b):
        if "<|" in s or "\0" in s or any(0xd800<=ord(c)<=0xdfff for c in s):
            raise ValueError("Input contains reserved control markup or invalid text.")
    if len(a.encode())+len(b.encode())>MAX_CONTEXT_BYTES:
        raise ValueError("Combined context is over 4,096 UTF-8 bytes.")
    return a,b,m


def prompt(a,b):
    return "<|fim_prefix|>"+a+"<|fim_suffix|>"+b+"<|fim_middle|>"


def completion(out):
    if len(out)>8192:raise ValueError("Completion exceeds output byte limit.")
    text=out.decode("utf-8")
    if not text.endswith(EOS):raise ValueError("Model did not produce a completed gap within the token budget.")
    value=text.removesuffix(EOS)
    if not value or "<|" in value or "\0" in value or any(ord(c)<32 and c not in "\n\r\t" for c in value):
        raise ValueError("Model produced empty or unsupported text for the gap.")
    return value


def build(runtime,model,request,budget=32):
    a,b,fmt=parts(request)
    if not 1<=budget<=128:raise ValueError("Output budget must be 1–128 tokens.")
    if hash_file(runtime,8_000_000)!=BIN_SHA:
        raise ValueError("Runtime does not match the pinned Linux x86-64 build.")
    if hash_file(model,355466464)!=GGUF_SHA:
        raise ValueError("Model does not match the pinned open-weight checkpoint.")
    with tempfile.TemporaryDirectory(prefix="gapfill-") as tmp:
        file=Path(tmp)/"request.txt";file.write_bytes(prompt(a,b).encode())
        env={"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","HOME":tmp,"OMP_NUM_THREADS":"2"}
        args=[str(Path(runtime).resolve()),"-m",str(Path(model).resolve()),"-f",str(file),
              "--no-conversation","--no-display-prompt","--no-escape","--simple-io","--no-warmup",
              "-n",str(budget),"--temp","0","--seed","1","-ngl","0","-c","4608","-t","2"]
        try:r=subprocess.run(args,cwd=tmp,env=env,capture_output=True,timeout=45)
        except subprocess.TimeoutExpired:raise ValueError("Model did not finish within 45 seconds.") from None
        if r.returncode:raise ValueError("Local decoder failed; verify the runtime installation and checkpoint.")
    middle=completion(r.stdout)
    candidate=a+middle+b
    if fmt=="python":
        try:ast.parse(candidate)
        except (SyntaxError,ValueError):raise ValueError("Candidate is not valid Python syntax.") from None
    return {"attribution":ATTR,"runtime":BUILD,"model_sha256":GGUF_SHA,"format":fmt,
            "prefix_sha256":sha256(a.encode()).hexdigest(),"suffix_sha256":sha256(b.encode()).hexdigest(),
            "middle":middle,"candidate_sha256":sha256(candidate.encode()).hexdigest()},candidate


def write_new(path,text):
    out=Path(path).absolute()
    with tempfile.TemporaryDirectory(prefix=".gapfill-",dir=out.parent) as tmp:
        p=Path(tmp)/"candidate"
        fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"wb") as f:f.write(text.encode())
        os.link(p,out)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("request");p.add_argument("--runtime",required=True);p.add_argument("--model",required=True)
    p.add_argument("--max-tokens",type=int,default=32);p.add_argument("--output")
    a=p.parse_args()
    try:
        with Path(a.request).open("rb") as f:raw=f.read(MAX_REQUEST_BYTES+1)
        if len(raw)>MAX_REQUEST_BYTES:raise ValueError("Request exceeds 32 KiB.")
        r,d=build(a.runtime,a.model,json.loads(raw.decode(),object_pairs_hook=unique),a.max_tokens)
        if a.output:write_new(a.output,d)
    except (OSError,ValueError,KeyError,TypeError,RecursionError) as e:p.exit(2,"gapfill: "+str(e)+"\n")
    print(json.dumps(r,sort_keys=True,ensure_ascii=False,indent=2))


if __name__=="__main__":main()
