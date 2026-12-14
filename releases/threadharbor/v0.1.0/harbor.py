"""ThreadHarbor private browser chat. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC."""
import argparse
import json
from http.server import HTTPServer,BaseHTTPRequestHandler
from pathlib import Path
import signal
from runtime_support import runtime,request

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
HERE=Path(__file__).resolve().parent
ASSETS={"/":("index.html","text/html"),"/app.js":("app.js","text/javascript"),"/style.css":("style.css","text/css")}

def validate(data):
    if not isinstance(data,dict) or set(data)!={"messages"}:
        raise ValueError("Expected a message history")
    rows=data["messages"]
    if not isinstance(rows,list) or not 1<=len(rows)<=15 or len(rows)%2!=1:
        raise ValueError("Send up to 15 messages ending with a user message")
    size=0
    for i,row in enumerate(rows):
        if not isinstance(row,dict) or set(row)!={"role","content"} or row["role"]!=("user" if i%2==0 else "assistant"):
            raise ValueError("Use alternating user and assistant messages")
        v=row["content"]
        if not isinstance(v,str) or not v.strip() or len(v)>3000 or "<|" in v or "\0" in v:
            raise ValueError("Invalid message text")
        size+=len(v.encode())
    if size>5500:
        raise ValueError("Conversation exceeds 5500 bytes; start a fresh chat")
    return rows

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(8)
        super().setup()
    def log_message(self,*_):pass
    @property
    def origin(self):
        return f"http://127.0.0.1:{self.server.server_port}"
    def send_bytes(self,code,body,kind):
        self.send_response(code)
        self.send_header("Content-Type",kind+"; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)
    def obj(self,code,o):
        self.send_bytes(code,json.dumps(o,ensure_ascii=True).encode(),"application/json")
    def host(self):
        return self.headers.get_all("Host")==[self.origin[7:]]
    def do_GET(self):
        if not self.host():return self.obj(403,{"error":"Local browser address required"})
        if self.path not in ASSETS:return self.obj(404,{"error":"Not found"})
        file,kind=ASSETS[self.path]
        self.send_bytes(200,(HERE/file).read_bytes(),kind)
    def do_POST(self):
        if not self.host() or self.headers.get_all("Origin")!=[self.origin]:
            return self.obj(403,{"error":"Use the chat interface at its current origin"})
        if self.path!="/api/chat":return self.obj(404,{"error":"Not found"})
        try:
            if (self.headers.get("Transfer-Encoding") is not None or len(self.headers.get_all("Content-Length",[]))!=1 or
                    self.headers.get_content_type()!="application/json"):
                raise ValueError("Expected one JSON request")
            n=int(self.headers["Content-Length"])
            if not 1<=n<=24000:raise ValueError("Request exceeds limit")
            rows=validate(json.loads(self.rfile.read(n)))
        except (ValueError,RecursionError,OSError) as e:return self.obj(400,{"error":str(e)})
        try:
            r=request(*self.server.upstream,"/v1/chat/completions",{"model":"threadharbor","messages":rows,
                      "max_tokens":128,"temperature":0,"seed":1,"cache_prompt":False},40)
            q=r["choices"][0];b=q["message"]["content"]
            if not isinstance(b,str) or not b.strip() or q["finish_reason"] not in ("stop","length"):
                raise RuntimeError("No output")
            return self.obj(200,{"answer":b.strip(),"limited":q["finish_reason"]=="length"})
        except (OSError,KeyError,IndexError,ValueError,RuntimeError):return self.obj(502,{"error":"The local model did not finish the reply"})

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--runtime",type=Path,required=True);a.add_argument("--model",type=Path,required=True)
    a.add_argument("--port",type=int,default=8090)
    q=a.parse_args()
    if not 0<=q.port<=65535:a.error("Invalid port")
    def stop(*_):raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,stop)
    try:
        with runtime(q.runtime.resolve(),q.model.resolve(),2) as up:
            with HTTPServer(("127.0.0.1",q.port),Handler) as server:
                server.upstream=up
                print(json.dumps({"url":f"http://127.0.0.1:{server.server_port}","attribution":ATTR}),flush=True)
                server.serve_forever()
    except KeyboardInterrupt:return 0
    except (ValueError,OSError,RuntimeError) as e:a.exit(2,f"threadharbor: {e}\n")
if __name__=="__main__":
    main()
