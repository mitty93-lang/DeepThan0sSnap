"""LocalEmber: bounded offline CPU inference for a pinned open-weight model."""
import argparse
from dataclasses import dataclass
import hmac
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import re
import socket
import sys
import time

ROOT = Path(__file__).resolve().parent
ATTRIBUTION = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
MAX_JSON = 16_384
MAX_PROMPT_BYTES = 1024
MAX_INPUT = 256
MAX_NEW = 48
MAX_BATCH = 4
MODEL = "smollm2-135m-instruct-int8"
CONTROL = ("<|im_start|>", "<|im_end|>", "<|endoftext|>")

def duplicate_free(pairs):
    d = {}
    for k,v in pairs:
        if k in d: raise ValueError("duplicate field: "+k)
        d[k] = v
    return d

def read_json(raw):
    return json.loads(raw, object_pairs_hook=duplicate_free)

def wire(data):
    return (json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n").encode()

def limit_int(n, lo, hi, name):
    if type(n) is not int or not lo<=n<=hi: raise ValueError(f"{name} must be integer {lo}–{hi}")
    return n

@dataclass(frozen=True)
class Request:
    prompts: tuple
    max_new_tokens: int

def validate(obj):
    if not isinstance(obj,dict) or set(obj)!={"prompts","max_new_tokens"}: raise ValueError("expected prompts and max_new_tokens fields")
    p = obj["prompts"]
    if not isinstance(p,list) or not 1<=len(p)<=MAX_BATCH: raise ValueError("expected 1–4 prompts")
    for x in p:
        if not isinstance(x,str) or not x.strip() or len(x.encode("utf-8"))>MAX_PROMPT_BYTES:
            raise ValueError("each prompt must be 1–1024 UTF-8 bytes and not blank")
        if any(marker in x for marker in CONTROL): raise ValueError("raw chat control token")
    return Request(tuple(p),limit_int(obj["max_new_tokens"],1,MAX_NEW,"max_new_tokens"))

def verified_bytes(model_dir):
    manifest=read_json((ROOT/"model-lock.json").read_bytes())
    files=manifest["files"]; result={}
    for key in ("model_quantized.onnx","tokenizer.json"):
        spec=files[key]
        path=model_dir/key
        if not path.is_file() or path.is_symlink(): raise ValueError(f"missing regular model file: {key}")
        with path.open("rb") as f: raw=f.read(spec["bytes"]+1)
        if len(raw)!=spec["bytes"] or not hmac.compare_digest(hashlib.sha256(raw).hexdigest(),spec["sha256"]):
            raise ValueError(f"model checksum mismatch: {key}")
        result[key]=raw
    return result

class Runtime:
    def __init__(self, model_dir, threads):
        t=time.perf_counter()
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
        files=verified_bytes(model_dir)
        self.np=np
        self.tok=Tokenizer.from_str(files["tokenizer.json"].decode())
        config=ort.SessionOptions()
        config.intra_op_num_threads=threads
        config.inter_op_num_threads=1
        config.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
        self.sess=ort.InferenceSession(files["model_quantized.onnx"],config,providers=["CPUExecutionProvider"])
        self.startup_ms=round((time.perf_counter()-t)*1000,1)
        ins=self.sess.get_inputs()
        self.inputs={a.name:a for a in ins}
        self.outputs=[a.name for a in self.sess.get_outputs()]
        self.cache=sorted(k for k in self.inputs if k.startswith("past_key_values."))
        if set(self.inputs)-set(self.cache)-{"input_ids","attention_mask","position_ids"} or "input_ids" not in self.inputs or "logits" not in self.outputs or len(self.cache)!=60:
            raise ValueError("unexpected pinned graph signature")
        self.cache_output={k:k.replace("past_key_values.","present.",1) for k in self.cache}
        if not set(self.cache_output.values()).issubset(self.outputs): raise ValueError("missing inference state outputs")
        self.stop={self.tok.token_to_id(t) for t in ("<|im_end|>","<|endoftext|>")}
        self.stop.discard(None)
        if not self.stop: raise ValueError("no tokenizer stop markers")
        self.versions={"python":sys.version.split()[0],"onnxruntime":ort.__version__,"numpy":np.__version__}

    def encode(self,text):
        turns=("<|im_start|>system\nYou are a helpful AI assistant named SmolLM, trained by Hugging Face<|im_end|>\n"
               +"<|im_start|>user\n"+text+"<|im_end|>\n<|im_start|>assistant\n")
        encoded=self.tok.encode(turns,add_special_tokens=False).ids
        if len(encoded)>MAX_INPUT: raise ValueError(f"formatted prompt exceeds {MAX_INPUT} tokens")
        return encoded

    def generate(self, request):
        rows = [self.encode(p) for p in request.prompts]
        began=time.perf_counter()
        completions=[self._one(ids,request.max_new_tokens) for ids in rows]
        return dict(model=MODEL,attribution=ATTRIBUTION,generation_ms=round((time.perf_counter()-began)*1000,1),
                    batch_mode="sequential, shared warmed model",results=completions)

    def _one(self, ids, maximum):
        np=self.np; output=[]
        cache={}
        for k in self.cache:
            a=self.inputs[k]
            dims=a.shape
            if len(dims)!=4 or dims[1]!=3 or dims[3]!=64 or a.type not in ("tensor(float)","tensor(float16)"):
                raise ValueError("unsupported cache layout")
            cache[k]=np.empty((1,3,0,64),dtype=np.float16 if a.type=="tensor(float16)" else np.float32)
        current=ids; offset=0; reason="length"
        for _ in range(maximum):
            feed=dict(cache,input_ids=np.array([current],dtype=np.int64))
            if "attention_mask" in self.inputs:
                feed["attention_mask"]=np.ones((1,offset+len(current)),dtype=np.int64)
            if "position_ids" in self.inputs:
                feed["position_ids"]=np.arange(offset,offset+len(current),dtype=np.int64)[None,:]
            result=dict(zip(self.outputs,self.sess.run(None,feed)))
            logits = result["logits"][0,-1]
            if not np.isfinite(logits).all(): raise ValueError("non-finite model output")
            tok=int(np.argmax(logits));offset+=len(current)
            if tok in self.stop:
                reason="stop"; break
            output.append(tok)
            current=[tok]
            cache={k:result[v] for k,v in self.cache_output.items()}
        return dict(text=self.tok.decode(output,skip_special_tokens=True), prompt_tokens=len(ids),
                    generated_tokens=len(output),stop_reason=reason)

class LocalServer(HTTPServer):
    request_queue_size=4

    def __init__(self, addr, runtime):
        if addr[0] != "127.0.0.1": raise ValueError("server requires IPv4 loopback")
        super().__init__(addr, Handler)
        self.runtime=runtime

    def get_request(self):
        conn,addr=super().get_request()
        conn.settimeout(4.0)
        return conn,addr

class Handler(BaseHTTPRequestHandler):
    server_version="LocalEmber/0.1.0"
    sys_version=""

    def log_message(self, fmt, *args):
        return

    def reply(self, status,data):
        payload=wire(data)
        self.send_response(status)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(payload)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Connection","close")
        self.end_headers()
        self.wfile.write(payload)
        self.close_connection=True

    def local(self):
        allowed=[f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}"]
        if self.headers.get_all("Host",[]) not in [[x] for x in allowed] or self.headers.get_all("Origin",[]):
            self.reply(403,{"error":"local clients only"})
            return False
        return True

    def do_GET(self):
        if not self.local(): return
        if self.path=="/health":
            self.reply(200,{"status":"ready","model":MODEL,"startup_ms":self.server.runtime.startup_ms})
        else: self.reply(404,{"error":"unknown route"})

    def do_POST(self):
        if not self.local(): return
        if self.path!="/generate":
            self.reply(404,{"error":"unknown route"}); return
        if self.headers.get_all("Content-Type",[])!=["application/json"] or self.headers.get_all("Transfer-Encoding",[]):
            self.reply(415,{"error":"send application/json with a Content-Length"}); return
        v=self.headers.get_all("Content-Length",[])
        if len(v)!=1 or not re.fullmatch("[0-9]{1,6}",v[0]):
            self.reply(400,{"error":"invalid Content-Length"}); return
        size=int(v[0])
        if not 1<=size<=MAX_JSON: self.reply(413,{"error":"request too large or empty"}); return
        try:
            body=self.rfile.read(size)
            if len(body)!=size: raise ValueError("incomplete request")
            request=validate(read_json(body))
            result=self.server.runtime.generate(request)
        except (socket.timeout,UnicodeError,ValueError,RecursionError) as exc:
            self.reply(400,{"error":str(exc)});return
        except Exception:
            self.reply(500,{"error":"local inference failed"});return
        self.reply(200,result)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model-dir",required=True,type=Path)
    p.add_argument("--threads",type=int,default=2)
    sub=p.add_subparsers(dest="cmd",required=True)
    g=sub.add_parser("generate");g.add_argument("request",type=Path)
    sv=sub.add_parser("serve");sv.add_argument("--port",type=int,default=8071)
    a=p.parse_args()
    try:
        limit_int(a.threads,1,8,"threads")
        if a.cmd=="generate":
            with a.request.open("rb") as f: raw=f.read(MAX_JSON+1)
            if len(raw)>MAX_JSON: raise ValueError("request too large")
            req=validate(read_json(raw))
        else:
            limit_int(a.port,1024,65535,"port")
        model=Runtime(a.model_dir,a.threads)
        if a.cmd=="serve":
            with LocalServer(("127.0.0.1",a.port),model) as server:
                print(f"LocalEmber listening on http://127.0.0.1:{a.port}",file=sys.stderr,flush=True)
                try: server.serve_forever()
                except KeyboardInterrupt: pass
        else:
            out=model.generate(req)
            out.update(startup_ms=model.startup_ms,runtime=model.versions)
            sys.stdout.buffer.write(wire(out))
        return 0
    except Exception as exc:
        print(f"localember: {exc}",file=sys.stderr)
        return 1

if __name__=="__main__":
    sys.exit(main())
