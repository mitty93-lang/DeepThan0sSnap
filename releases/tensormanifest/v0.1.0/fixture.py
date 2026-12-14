"""Create a small transparent checkpoint-format example, not model weights."""
import json
from pathlib import Path
import struct
import sys


def create(root):
    root.mkdir()
    files=[("a.safetensors",{"vector":{"dtype":"F32","shape":[2],"data_offsets":[0,8]}},struct.pack("<ff",1,2)),
           ("b.safetensors",{"scalar":{"dtype":"I16","shape":[],"data_offsets":[0,2]},
                             "empty":{"dtype":"F32","shape":[0,2],"data_offsets":[2,2]}},struct.pack("<h",7))]
    for name,table,data in files:
        h=json.dumps(table,separators=(",",":")).encode()
        h+=b" "*((-len(h))%8)
        (root/name).write_bytes(struct.pack("<Q",len(h))+h+data)
    (root/"index.json").write_text(json.dumps({"weight_map":{"vector":"a.safetensors","scalar":"b.safetensors","empty":"b.safetensors"},"metadata":{"total_size":10}}))


if __name__=="__main__":
    create(Path(sys.argv[1]))
