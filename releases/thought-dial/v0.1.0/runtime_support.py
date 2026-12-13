"""Verified CPU backend. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC."""
import contextlib,hashlib,json,secrets,socket,subprocess,time,urllib.request

PIN={"runtime":"fda6b60b616156b6a8c8b1c151de6388121932b241bbd18f47e2fcfdbd9de141","model":"9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031"}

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
def runtime(binary,model,threads,mode,budget):
    for k,p in (("runtime",binary),("model",model)):
        verify(p,k)
    key=secrets.token_hex(24)
    with socket.socket() as s:
        s.bind(("127.0.0.1",0));port=s.getsockname()[1]
    env={"LD_LIBRARY_PATH":str(binary.parent),"PATH":"/usr/bin:/bin","LANG":"C.UTF-8",
         "LC_ALL":"C.UTF-8","NO_PROXY":"*"}
    cmd=[str(binary),"--host","127.0.0.1","--port",str(port),
         "--model",str(model),"--ctx-size","4096","--parallel","1",
         "--reasoning",mode,"--reasoning-format","deepseek","--reasoning-budget",str(budget),"--no-reasoning-preserve","--n-gpu-layers","0","--threads",str(threads),"--alias","thoughtdial","--api-key",key]
    with subprocess.Popen(cmd,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) as p:
        try:
            until=time.monotonic()+35
            while time.monotonic()<until:
                if p.poll() is not None:
                    raise RuntimeError("The local model runtime exited at startup")
                try:
                    models=request(port,key,"/v1/models",timeout=.6)
                    if any(m.get("id")=="thoughtdial" for m in models.get("data",[])):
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


