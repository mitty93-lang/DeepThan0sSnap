"""ChromaLens local visual question answering. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC."""
import argparse
import base64
import contextlib
import hashlib
import json
import os
import re
import secrets
import socket
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zlib
from pathlib import Path

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
BUILD="b12977"
REV="b9e4379657e1450d04d02eec8e345667265b0a00"
PIN={
 "runtime":"fda6b60b616156b6a8c8b1c151de6388121932b241bbd18f47e2fcfdbd9de141",
 "model":"2a31195d3769c0b0fd0a4906201666108834848db768af11de1d2cef7cd35e65",
 "projector":"7e943f7c53f0382a6fc41b6ee0c2def63ba4fded9ab8ed039cc9e2ab905e0edd"}
MAX_IMAGE=4*1024*1024
ID=re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}\Z")
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


PROXYLESS=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())


class InputError(ValueError):
    pass


def verify(path,kind):
    if not path.is_file():
        raise InputError(f"Missing {kind}")
    with path.open("rb") as f:
        value=hashlib.file_digest(f,"sha256").hexdigest()
    if value!=PIN[kind]:
        raise InputError(f"{kind} SHA-256 mismatch")


def image(candidate,root):
    if not isinstance(candidate,str) or not candidate or len(candidate)>512 or "\\" in candidate:
        raise InputError("Image must be a relative path inside the image root")
    p=Path(candidate)
    if p.is_absolute() or ".." in p.parts or any(x in candidate for x in (":","\x00")):
        raise InputError("Image must be a relative path inside the image root")
    try:
        resolved=(root/p).resolve()
        if not resolved.is_relative_to(root) or not resolved.is_file():
            raise InputError("Image absent or outside the image root")
        with resolved.open("rb") as f:
            blob=f.read(MAX_IMAGE+1)
    except (OSError,RuntimeError) as e:
        raise InputError("Image could not be read") from e
    if len(blob)>MAX_IMAGE:
        raise InputError("Image exceeds 4 MiB")
    mime,w,h=dimensions(blob)
    if not 1<=w<=2048 or not 1<=h<=2048 or w*h>4_194_304:
        raise InputError("Image dimensions exceed 2048 x 2048")
    return blob,mime,w,h


def dimensions(b):
    if b.startswith(b"\x89PNG\r\n\x1a\n"):
        if (len(b)<45 or b[8:16]!=b"\x00\x00\x00\rIHDR" or
                struct.unpack_from(">I",b,29)[0]!=zlib.crc32(b[12:29]) or
                b[-12:]!=b"\x00\x00\x00\x00IEND\xaeB\x60\x82"):
            raise InputError("Invalid PNG framing")
        w,h=struct.unpack_from(">II",b,16)
        return "image/png",w,h
    if b.startswith(b"\xff\xd8") and b.endswith(b"\xff\xd9"):
        i=2
        while i+4<=len(b):
            if b[i]!=255:
                break
            while i<len(b) and b[i]==255:
                i+=1
            if i+3>len(b):
                break
            mark=b[i]; size=int.from_bytes(b[i+1:i+3],"big")
            if size<2 or i+1+size>len(b) or mark in (0,0xda,0xd9):
                break
            if mark in (0xc0,0xc1,0xc2) and size>=8:
                h,w=struct.unpack_from(">HH",b,i+4)
                return "image/jpeg",w,h
            i+=1+size
        raise InputError("JPEG lacks a supported frame header")
    raise InputError("Expected a framed PNG or JPEG file")


def decode_line(line):
    def unique(items):
        d={}
        for k,v in items:
            if k in d:
                raise InputError("Duplicate JSON key")
            d[k]=v
        return d
    return json.loads(line,object_pairs_hook=unique)


def read_jobs(path):
    with path.open("rb") as f:
        content=f.read(524289)
    if len(content)>524288:
        raise InputError("Job file exceeds 512 KiB")
    lines=content.decode("utf-8").splitlines()
    if not 1<=len(lines)<=100:
        raise InputError("Use 1–100 JSONL jobs")
    ids=set();out=[]
    for i,line in enumerate(lines,1):
        try:
            r=decode_line(line)
            if not isinstance(r,dict) or set(r)!={"id","image","question"}:
                raise InputError("Each job requires id, image and question")
            id_,q=r["id"],r["question"]
            if not isinstance(id_,str) or not ID.fullmatch(id_) or id_ in ids:
                raise InputError("Invalid or duplicate job ID")
            if (not isinstance(q,str) or not q.strip() or len(q.encode("utf-8"))>2048 or
                    "<__media__>" in q or any(ord(c)<32 and c not in "\n\t\r" for c in q)):
                raise InputError("Invalid question or reserved media marker")
            ids.add(id_);out.append(r)
        except (ValueError,RecursionError) as e:
            raise InputError(f"Job line {i}: {e}") from e
    return out


def request(port,key,path,body=None,timeout=4):
    h={"Authorization":"Bearer "+key}
    data=None
    if body is not None:
        h["Content-Type"]="application/json"
        data=json.dumps(body).encode()
    u=urllib.request.Request(f"http://127.0.0.1:{port}{path}",data=data,headers=h)
    with PROXYLESS.open(u,timeout=timeout) as r:
        raw=r.read(1_048_577)
    if len(raw)>1_048_576:
        raise RuntimeError("Runtime response exceeds 1 MiB")
    return json.loads(raw)


@contextlib.contextmanager
def runtime(binary,model,projector,threads):
    for k,p in (("runtime",binary),("model",model),("projector",projector)):
        verify(p,k)
    key=secrets.token_hex(24)
    with socket.socket() as s:
        s.bind(("127.0.0.1",0));port=s.getsockname()[1]
    env={"LD_LIBRARY_PATH":str(binary.parent),"PATH":"/usr/bin:/bin","LANG":"C.UTF-8",
         "LC_ALL":"C.UTF-8","NO_PROXY":"*"}
    cmd=[str(binary),"--host","127.0.0.1","--port",str(port),
         "--model",str(model),"--mmproj",str(projector),"--ctx-size","4096","--parallel","1",
         "--n-gpu-layers","0","--threads",str(threads),"--alias","chromalens","--api-key",key]
    with subprocess.Popen(cmd,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) as p:
        try:
            until=time.monotonic()+35
            while time.monotonic()<until:
                if p.poll() is not None:
                    raise RuntimeError("The local model runtime exited at startup")
                try:
                    models=request(port,key,"/v1/models",timeout=.6)
                    if any(m.get("id")=="chromalens" for m in models.get("data",[])):
                        break
                except (ValueError,OSError):
                    pass
                time.sleep(.15)
            else:
                raise RuntimeError("The local runtime did not become ready")
            yield port,key
        finally:
            if p.poll() is None:
                p.terminate()
                try:p.wait(4)
                except subprocess.TimeoutExpired:p.kill();p.wait()


def answer(port,key,job,root,tokens,timeout):
    b,mime,w,h=image(job["image"],root)
    uri="data:"+mime+";base64,"+base64.b64encode(b).decode()
    body={"model":"chromalens","messages":[{"role":"user","content":[
            {"type":"text","text":job["question"]},{"type":"image_url","image_url":{"url":uri}}]}],
            "temperature":0,"seed":1,"max_tokens":tokens,"cache_prompt":False}
    result=request(port,key,"/v1/chat/completions",body,timeout)
    first=result["choices"][0]
    reply=first["message"]["content"]
    if not isinstance(reply,str) or not reply.strip() or first.get("finish_reason") not in ("stop","length"):
        raise RuntimeError("Model produced no readable answer")
    return {"id":job["id"],"status":"complete" if first["finish_reason"]=="stop" else "truncated",
            "answer":reply.strip(),"image_sha256":hashlib.sha256(b).hexdigest(),
            "format":mime,"width":w,"height":h,"runtime":BUILD,"model_revision":REV,"attribution":ATTR}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("jobs",type=Path);p.add_argument("--root",type=Path,required=True)
    for k in ("runtime","model","projector"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--max-tokens",type=int,default=64);p.add_argument("--threads",type=int,default=3)
    p.add_argument("--timeout",type=int,default=45)
    a=p.parse_args()
    if not 1<=a.max_tokens<=256 or not 1<=a.threads<=16 or not 2<=a.timeout<=180:
        p.error("Use 1–256 tokens, 1–16 threads and 2–180 seconds")
    print(ATTR,file=sys.stderr)
    try:
        jobs=read_jobs(a.jobs)
        root=a.root.resolve(strict=True)
        if not root.is_dir():
            raise InputError("Image root must be a directory")
        n=0
        with runtime(a.runtime.resolve(),a.model.resolve(),a.projector.resolve(),a.threads) as (port,key):
            for job in jobs:
                try:
                    row=answer(port,key,job,root,a.max_tokens,a.timeout)
                except InputError as e:
                    row={"id":job["id"],"status":"error","reason":str(e)}
                except urllib.error.HTTPError:
                    row={"id":job["id"],"status":"error","reason":"Local model rejected the image or question"}
                except (OSError,ValueError,KeyError,IndexError,TypeError,RuntimeError):
                    row={"id":job["id"],"status":"error","reason":"No answer received from the local model"}
                n+=row["status"]!="complete"
                print(json.dumps(row,sort_keys=True,ensure_ascii=True),flush=True)
        return 1 if n else 0
    except (OSError,ValueError,RuntimeError) as e:
        p.exit(2,f"chromalens: {e}\n")

if __name__=="__main__":
    sys.exit(main())
