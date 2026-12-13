#!/usr/bin/env python3
"""DraftAnchor local desktop edit review."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import BoundedSemaphore
import sys
from runtime_support import runtime, request, InputError

ATTR = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
ROOT = Path(__file__).resolve().parent
STATIC = {"/":("index.html","text/html"),"/ui.js":("ui.js","text/javascript"),"/style.css":("style.css","text/css")}
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"


def check(raw):
    if not isinstance(raw, dict) or set(raw)!={"selection","instruction"}:
        raise ValueError("Send the selected text and an editing instruction.")
    for key, size in (("selection",2400),("instruction",400)):
        x=raw[key]
        if (not isinstance(x,str) or not x.strip() or len(x)>size or
            any((ord(c)<32 and c not in "\n\t") or 0xD800 <= ord(c) <= 0xDFFF for c in x)):
            raise ValueError(f"{key} must contain 1–{size} characters of plain text.")
    return raw


def propose(port,key,b):
    b=check(b)
    payload={"model":"draftanchor","stream":False,"temperature":0,"max_tokens":380,
             "messages":[{"role":"system","content":"You edit the selected prose according to the editing instruction. Output only the replacement prose, no introduction, quotation marks, markdown fence, or explanation."},
                         {"role":"user","content":"Editing instruction:\n"+b["instruction"]+"\n\nSelected prose:\n"+b["selection"]}]}
    raw=request(port,key,"/v1/chat/completions",payload,timeout=65)
    try:
        block=raw["choices"][0]
        text=block["message"]["content"]
        if block.get("finish_reason")=="length":
            raise RuntimeError("The draft hit the response limit. Select a shorter excerpt.")
        if not isinstance(text,str):
            raise ValueError("response type")
        text=text.strip()
    except (KeyError,IndexError,TypeError,ValueError) as exc:
        raise RuntimeError("The local model returned an invalid draft.") from exc
    if (not text or len(text)>5000 or any((ord(c)<32 and c not in "\n\t") or 0xD800<=ord(c)<=0xDFFF for c in text)):
        raise RuntimeError("The local model returned an invalid draft.")
    return text


def handler(model_port,model_key):
    ready=BoundedSemaphore(1)

    class LocalHandler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass

        def host(self):
            return f"127.0.0.1:{self.server.server_port}"

        def send_bytes(self,status,buf,content_type):
            self.send_response(status)
            self.send_header("Content-Type",content_type+"; charset=utf-8")
            self.send_header("Content-Length",str(len(buf)))
            self.send_header("Content-Security-Policy",CSP)
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Referrer-Policy","no-referrer")
            self.end_headers()
            self.wfile.write(buf)

        def json(self,status,value):
            self.send_bytes(status,json.dumps(value,ensure_ascii=True).encode(),"application/json")

        def do_GET(self):
            if self.headers.get("Host")!=self.host():
                self.json(403,{"error":"Use the local DraftAnchor URL."})
                return
            if self.path not in STATIC:
                self.json(404,{"error":"Page not found."})
                return
            asset,mime=STATIC[self.path]
            self.send_bytes(200,(ROOT/asset).read_bytes(),mime)

        def do_POST(self):
            if self.headers.get("Host")!=self.host() or self.headers.get("Origin")!="http://"+self.host():
                self.json(403,{"error":"Open the local DraftAnchor page to edit."})
                return
            if self.path!="/draft" or self.headers.get_content_type()!="application/json":
                self.json(415,{"error":"Use the DraftAnchor editor."})
                return
            try:
                size=int(self.headers.get("Content-Length","0"))
                if not 1<=size<=16000:
                    self.json(413,{"error":"Select a shorter excerpt."})
                    return
                self.connection.settimeout(5)
                buf=self.rfile.read(size)
                data=check(json.loads(buf))
            except (ValueError,OSError,RecursionError) as exc:
                self.json(400,{"error":"Invalid edit request."})
                return
            if not ready.acquire(blocking=False):
                self.json(429,{"error":"A draft is already in progress."})
                return
            try:
                text=propose(model_port,model_key,data)
                self.json(200,{"replacement":text})
            except (RuntimeError,ValueError,OSError,RecursionError) as exc:
                self.json(502,{"error":"The local model could not finish this draft. Try a shorter excerpt and direct instructions."})
            finally:
                ready.release()

    return LocalHandler


def main():
    print(ATTR,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--llama-server",type=Path,required=True)
    p.add_argument("--model",type=Path,required=True)
    p.add_argument("--port",type=int,default=8764,help="local editor port; 0 chooses an available port")
    p.add_argument("--threads",type=int,default=2)
    a=p.parse_args()
    if not 1<=a.threads<=32 or not 0<=a.port<=65535:
        p.error("choose 1–32 threads and a valid local port")
    try:
        with runtime(a.llama_server.resolve(),a.model.resolve(),a.threads) as (port,key):
            with ThreadingHTTPServer(("127.0.0.1",a.port),handler(port,key)) as server:
                print(f"http://127.0.0.1:{server.server_port}/",flush=True)
                server.serve_forever()
    except KeyboardInterrupt:
        return 0
    except (InputError,OSError,RuntimeError) as exc:
        print(f"DraftAnchor: {exc}",file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(main())
