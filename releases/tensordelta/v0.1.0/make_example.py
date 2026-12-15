"""Author original little-endian SafeTensors fixtures with no downloaded weights."""
import json
from pathlib import Path
import struct
def build(path,values):
    header=json.dumps({'lesson':{'dtype':'F32','shape':[2,2],'data_offsets':[0,16]}},separators=(',',':')).encode()
    header+=b' '*(-len(header)%8)
    path.write_bytes(struct.pack('<Q',len(header))+header+struct.pack('<4f',*values))
if __name__=='__main__':
    build(Path('before.safetensors'),[1,.5,-.5,2])
    build(Path('after.safetensors'),[1,.5625,-.5,1.875])
