"""ReplyLoom implements local Messages APIs. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC."""
import argparse
from http.server import BaseHTTPRequestHandler,HTTPServer
import json
from pathlib import Path
import secrets
import signal
import sys

from runtime_support import runtime,request

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
MODEL="replyloom"
VERSION="2023-06-01"
MAX_BODY=32768


def unique(items):
    r={}
    for k,v in items:
        if k in r:
            raise ValueError("Duplicate JSON key")
        r[k]=v
    return r


def block(x):
    if isinstance(x,list) and 1<=len(x)<=12:
        if any(not isinstance(i,dict) or set(i)!={"type","text"} or i["type"]!="text" or not isinstance(i["text"],str) for i in x):
            raise ValueError("Only plain text content blocks are supported")
        x="\n".join(i["text"] for i in x)
    if not isinstance(x,str) or not x.strip() or "<|" in x or any(ord(t)<32 and t not in "\r\n\t" for t in x):
        raise ValueError("Plain text is required without reserved markers")
    x.encode()
    return x


def parse(obj,count=False):
    keys={"messages","model","system"}
    if not count:
        keys|={"max_tokens","stream","temperature"}
    if not isinstance(obj,dict) or set(obj)-keys or obj.get("model")!=MODEL:
        raise ValueError("Use the replyloom model and supported text fields")
    ms=obj.get("messages")
    if not isinstance(ms,list) or not 1<=len(ms)<=40:
        raise ValueError("Provide 1 to 40 user and assistant messages")
    chain=[]
    if "system" in obj:
        chain.append({"role":"system","content":block(obj["system"])})
    next_role="user"
    for row in ms:
        if not isinstance(row,dict) or set(row)!={"role","content"} or row["role"]!=next_role:
            raise ValueError("Messages must alternate user and assistant")
        chain.append({"role":next_role,"content":block(row["content"])})
        next_role="assistant" if next_role=="user" else "user"
    if next_role!="assistant" or sum(len(r["content"].encode()) for r in chain)>4096:
        raise ValueError("End with a user message and keep the content within 4096 UTF-8 bytes")
    budget=obj.get("max_tokens")
    if not count and (type(budget) is not int or not 1<=budget<=128 or
            obj.get("stream",False) is not False or type(obj.get("temperature",0)) not in (int,float)
            or not 0<=obj.get("temperature",0)<=1):
        raise ValueError("Use a max_tokens integer from 1 to 128, temperature from 0 to 1, and non-streaming mode")
    return chain,budget,obj.get("temperature",0)


def use_backend(port,key,chain,budget,temp):
    if budget is None:
        t=request(port,key,"/apply-template",{"messages":chain},10)
        tok=request(port,key,"/tokenize",{"content":t["prompt"],"add_special":True,"parse_special":True},10)
        return {"input_tokens":len(tok["tokens"])}
    p=request(port,key,"/v1/chat/completions",{"model":MODEL,"messages":chain,"max_tokens":budget,
       "temperature":temp,"seed":1,"cache_prompt":False},30)
    choice=p["choices"][0];reply=choice["message"]["content"]
    reason={"stop":"end_turn","length":"max_tokens"}.get(choice.get("finish_reason"))
    u=p["usage"]
    if not isinstance(reply,str) or reason is None or any(type(u.get(k)) is not int or u[k]<0 for k in ("prompt_tokens","completion_tokens")):
        raise RuntimeError("Unexpected local model response")
    return {"id":"msg_"+secrets.token_hex(12),"type":"message","role":"assistant","model":MODEL,
            "content":[{"type":"text","text":reply}],"stop_reason":reason,"stop_sequence":None,
            "usage":{"input_tokens":u["prompt_tokens"],"output_tokens":u["completion_tokens"]}}


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(8)
        super().setup()

    def log_message(self,*_):
        pass

    def out(self,code,obj):
        b=json.dumps(obj,ensure_ascii=True,allow_nan=False).encode()
        self.send_response(code)
        self.send_header("Content-Type","application/json")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(b)))
        self.send_header("Connection","close")
        self.end_headers()
        self.wfile.write(b)

    def fail(self,code,kind,text):
        self.out(code,{"type":"error","error":{"type":kind,"message":text},
                       "request_id":"req_"+secrets.token_hex(8)})

    def allowed(self):
        return self.headers.get_all("Host") in ([f"127.0.0.1:{self.server.server_port}"],
             [f"localhost:{self.server.server_port}"]) and self.headers.get("Origin") is None

    def do_GET(self):
        if not self.allowed():
            self.fail(403,"permission_error","Use a direct loopback client")
        elif self.path=="/health":
            self.out(200,{"service":"ReplyLoom","model":MODEL,"attribution":ATTR})
        else:
            self.fail(404,"not_found_error","Unknown route")

    def do_POST(self):
        if not self.allowed():
            return self.fail(403,"permission_error","Use a direct loopback client")
        if self.path not in ("/v1/messages","/v1/messages/count_tokens"):
            return self.fail(404,"not_found_error","Unknown route")
        if self.headers.get_all("anthropic-version")!=[VERSION]:
            return self.fail(400,"invalid_request_error",f"Use anthropic-version: {VERSION}")
        if self.headers.get("Transfer-Encoding") is not None or len(self.headers.get_all("Content-Length",[]))!=1:
            return self.fail(400,"invalid_request_error","Supply a single Content-Length")
        if self.headers.get_content_type()!="application/json":
            return self.fail(400,"invalid_request_error","Use application/json")
        try:
            n=int(self.headers["Content-Length"])
            if not 1<=n<=MAX_BODY:
                return self.fail(413,"request_too_large","Body exceeds the supported size")
            raw=self.rfile.read(n)
            if len(raw)!=n:
                raise ValueError("Incomplete body")
            def bad(_):
                raise ValueError("Invalid numeric constant")
            chain,budget,temp=parse(json.loads(raw.decode(),object_pairs_hook=unique,parse_constant=bad),
                                     self.path.endswith("/count_tokens"))
        except (ValueError,OSError,RecursionError) as e:
            return self.fail(400,"invalid_request_error",str(e))
        try:
            self.out(200,use_backend(*self.server.upstream,chain,budget,temp))
        except (OSError,ValueError,KeyError,IndexError,TypeError,RuntimeError):
            self.fail(502,"api_error","The pinned local model did not complete the request")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--runtime",type=Path,required=True)
    p.add_argument("--model",type=Path,required=True)
    p.add_argument("--port",type=int,default=8088)
    a=p.parse_args()
    if not 0<=a.port<=65535:
        p.error("Invalid local port")
    def stop(_sig,_frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,stop)
    try:
        with runtime(a.runtime.resolve(),a.model.resolve(),2) as upstream:
            with HTTPServer(("127.0.0.1",a.port),Handler) as server:
                server.upstream=upstream
                print(json.dumps({"port":server.server_port,"model":MODEL,"attribution":ATTR}),flush=True)
                server.serve_forever()
    except KeyboardInterrupt:
        return 0
    except (OSError,ValueError,RuntimeError) as e:
        p.exit(2,f"replyloom: {e}\n")

if __name__=="__main__":
    sys.exit(main())
