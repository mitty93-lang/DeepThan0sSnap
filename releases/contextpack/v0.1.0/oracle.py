from hashlib import sha256
import json
from pathlib import Path
import sys
raw=Path(sys.argv[1]).read_bytes()
data=json.loads(Path(sys.argv[2]).read_text())
assert data["source_sha256"]==sha256(raw).hexdigest()
manual=raw.split(b"\n\n")
expected=[manual[0]+b"\n\n",manual[1]+b"\n\n",manual[2]]
chunks=data["chunks"]
assert len(chunks)==3
pos=0
for c,chunk in zip(chunks,expected):
    assert c["text"].encode()==chunk
    assert (c["start_byte"],c["end_byte"])==(pos,pos+len(chunk))
    assert c["sha256"]==sha256(chunk).hexdigest()
    assert c["byte_count"]<=80
    pos+=len(chunk)
assert b"".join(c["text"].encode() for c in chunks)==raw
print("Verified three exact bounded chunks, original UTF-8, delimiters, offsets and hashes.")
