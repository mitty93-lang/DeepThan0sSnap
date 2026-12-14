"""TextDock: two local HTTP text protocols over a pinned inference runtime."""
import argparse
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import re
import subprocess
import tempfile
from time import time
import uuid

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
MODEL="textdock-smollm2"
MAX_BODY=32768
FIM_END=" [end of text]\n\n\n"
RUNTIME_SHA="7119bef261611b26f326f7c4da4dc3fdeb7bb28e2faf1ec392bda7b21215ef52"
MODEL_SHA="2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d"


def unique(data):
    d={}
    for k,v in data:
        if k in d:raise ValueError("Duplicate JSON key.")
        d[k]=v
    return d


def check_file(path,limit,digest):
    path=Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size>limit:
        raise ValueError("Unexpected pinned model or runtime file size or type.")
    h=sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    if h.hexdigest()!=digest:raise ValueError("Pinned model or runtime checksum mismatch.")
    return str(path.resolve())


def contents(sequence):
    if not isinstance(sequence,list) or not 1<=len(sequence)<=64:
        raise ValueError("Supply 1–64 plain text messages.")
    expected="user";parts=[]
    for i,row in enumerate(sequence):
        if not isinstance(row,dict) or set(row)!={"role","content"}:
            raise ValueError("Use messages with role and plain text content.")
        role,text=row["role"],row["content"]
        if not isinstance(text,str) or not text.strip() or "<|" in text or "\0" in text or any(0xd800<=ord(c)<=0xdfff for c in text):
            raise ValueError("Invalid text or reserved prompt marker.")
        if not (i==0 and role=="system"):
            if role!=expected:raise ValueError("Use one optional initial system message, then alternating user and assistant messages.")
            expected="assistant" if role=="user" else "user"
        parts.append(f"<|im_start|>{role}\n{text}<|im_end|>\n")
    if expected!="assistant":raise ValueError("Conversation must end with a user message.")
    prompt="".join(parts)+"<|im_start|>assistant\n"
    if len(prompt.encode())>4096:raise ValueError("Prompt exceeds 4,096 UTF-8 bytes.")
    return prompt


def request(body,kind):
    source="messages" if kind=="chat" else "input"
    budget_field="max_tokens" if kind=="chat" else "max_output_tokens"
    if not isinstance(body,dict) or set(body)-{"model",source,budget_field,"stream"} or body.get("model")!=MODEL or source not in body:
        raise ValueError("Unknown model, missing input, or unsupported request field.")
    if body.get("stream",False) is not False:raise ValueError("Streaming is not supported.")
    messages=body[source]
    if kind=="responses" and isinstance(messages,str):messages=[{"role":"user","content":messages}]
    tokens=body.get(budget_field,32)
    if type(tokens) is not int or not 1<=tokens<=128:
        raise ValueError("Output token budget must be an integer from 1 to 128.")
    return contents(messages),tokens


class Backend:
    def __init__(self,runtime,model):
        self.runtime=check_file(runtime,8_000_000,RUNTIME_SHA)
        self.model=check_file(model,105454432,MODEL_SHA)

    def __call__(self,prompt,tokens):
        with tempfile.TemporaryDirectory(prefix="textdock-") as t:
            f=Path(t)/"prompt";f.write_bytes(prompt.encode())
            args=[self.runtime,"-m",self.model,"-f",str(f),"--no-conversation","--no-display-prompt","--no-escape",
                  "--simple-io","--no-warmup","-n",str(tokens),"--temp","0","-ngl","0","-c","4608","-t","2"]
            try:r=subprocess.run(args,cwd=t,env={"HOME":t,"LANG":"C.UTF-8","OMP_NUM_THREADS":"2"},
                                 timeout=40,capture_output=True)
            except (OSError,subprocess.TimeoutExpired) as e:raise RuntimeError("Local inference unavailable.") from e
        if r.returncode or len(r.stdout)>8192:raise RuntimeError("Local inference did not return usable text.")
        text=r.stdout.decode("utf-8",errors="strict")
        stop=text.endswith(FIM_END)
        output=text.removesuffix(FIM_END) if stop else text.rstrip("\n")
        if not output.strip() or any(ord(c)<32 and c not in "\t\n\r" for c in output):
            raise RuntimeError("Local model produced empty or unsupported text.")
        return output,stop


def response(kind,content,stop):
    stamp=int(time());key=uuid.uuid4().hex
    if kind=="chat":
        return {"id":"chatcmpl-"+key,"object":"chat.completion","created":stamp,"model":MODEL,
                "choices":[{"index":0,"message":{"role":"assistant","content":content},
                            "finish_reason":"stop" if stop else "length"}]}
    status="completed" if stop else "incomplete"
    return {"id":"resp_"+key,"object":"response","created_at":stamp,"status":status,"model":MODEL,
            "incomplete_details":None if stop else {"reason":"max_output_tokens"},
            "output":[{"type":"message","id":"msg_"+key,"role":"assistant","status":status,
                       "content":[{"type":"output_text","text":content,"annotations":[]}]}]}


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(8);super().setup()

    def log_message(self,*_):pass

    def send_json(self,code,d):
        if isinstance(d,str):d={"error":{"message":d,"type":"invalid_request_error" if code<500 else "server_error"}}
        b=json.dumps(d,ensure_ascii=True).encode()
        self.send_response(code)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(b)))
        self.send_header("Cache-Control","no-store")
        self.send_header("Connection","close")
        self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers();self.wfile.write(b)

    def allow(self):
        port=self.server.server_port
        if self.headers.get_all("Host") not in ([f"127.0.0.1:{port}"],[f"localhost:{port}"]) or self.headers.get("Origin") is not None:
            self.send_json(403,"Direct localhost clients only.");return False
        return True

    def do_GET(self):
        if not self.allow():return
        if self.path=="/health":self.send_json(200,{"service":"TextDock","model":MODEL,"attribution":ATTR})
        else:self.send_json(404,"Route not found.")

    def do_POST(self):
        if not self.allow():return
        kind={"/v1/chat/completions":"chat","/v1/responses":"responses"}.get(self.path)
        if not kind:
            self.send_json(404,"Route not found.");return
        if self.headers.get_all("Content-Type")!=["application/json"]:
            self.send_json(415,"Expected application/json.");return
        lengths=self.headers.get_all("Content-Length")
        if self.headers.get("Transfer-Encoding") or not lengths or len(lengths)!=1 or not re.fullmatch(r"[0-9]{1,8}",lengths[0]):
            self.send_json(400,"Expected one Content-Length.");return
        size=int(lengths[0])
        if size>MAX_BODY:
            self.send_json(413,"Request exceeds 32 KiB.");return
        try:
            data=self.rfile.read(size)
            if len(data)!=size:raise ValueError("Incomplete body.")
            prompt,tokens=request(json.loads(data.decode("utf-8"),object_pairs_hook=unique),kind)
        except (ValueError,RecursionError) as e:self.send_json(422,str(e));return
        except TimeoutError:self.send_json(408,"Request timeout.");return
        try:
            text,stop=self.server.backend(prompt,tokens)
            self.send_json(200,response(kind,text,stop))
        except (RuntimeError,ValueError):self.send_json(503,"Local inference unavailable.")


class Local(HTTPServer):
    def __init__(self,port,backend):
        self.backend=backend;super().__init__(("127.0.0.1",port),Handler)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--runtime",required=True);p.add_argument("--model",required=True);p.add_argument("--port",type=int,default=8772)
    a=p.parse_args()
    try:
        with Local(a.port,Backend(a.runtime,a.model)) as server:
            print(f"TextDock listening on http://127.0.0.1:{server.server_port}",flush=True)
            server.serve_forever()
    except KeyboardInterrupt:return
    except (OSError,ValueError) as e:p.exit(2,f"textdock: {e}\n")


if __name__=="__main__":main()
