"""Generate original tiny byte fixtures, not a model or compatible checkpoint."""
import json
from pathlib import Path
import sys
from shardaudit import RECEIPT,INDEX,h
def demo(root,mode="checkpoint",ref="shard.safetensors"):
    root.mkdir()
    files={"config.json":b'{"example":"inert"}\n',"LICENSE":b"Demonstration only\n",
           INDEX:(json.dumps({"weight_map":{"fixture.key":ref}})+"\n").encode()}
    if mode=="checkpoint":files["shard.safetensors"]=b"not model tensor bytes\n"
    for name,b in files.items():(root/name).write_bytes(b)
    r=dict(repository="fixture/local-only",revision="fixture-1",mode=mode,verified=True,bytes=sum(map(len,files.values())),
           files={k:dict(size=len(v),sha256=h(v)) for k,v in files.items()})
    raw=(json.dumps(r,indent=2,sort_keys=True)+"\n").encode()
    (root/RECEIPT).write_bytes(raw)
    return raw,h(raw)
if __name__=="__main__":
    root=Path(sys.argv[1]);_,pin=demo(root)
    print(pin)
