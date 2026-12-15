"""Independently verify original speech, exact inserted gap and retained samples."""
import hashlib
import json
from pathlib import Path
import sys
import wave

def read(p):
    with wave.open(str(p),'rb') as f:
        return f.getnframes(),f.readframes(f.getnframes())

i=Path(sys.argv[1]); o=Path(sys.argv[2])
n,pcm=read(i); k,result=read(o/'folded.wav')
doc=json.loads((o/'frame-map.json').read_bytes())
piece=(n-8000)//2
start=piece+640;end=piece+8000-640
assert pcm[2*piece:2*(piece+8000)]==bytes(16000)
assert len(doc['removed'])==1 and (doc['removed'][0]['input_start'],doc['removed'][0]['input_end'])==(start,end)
assert k==n-6720 and result==pcm[:2*start]+pcm[2*end:]
assert doc['retained'][1]['output_start']==start and doc['retained'][1]['input_start']==end
assert hashlib.sha256(i.read_bytes()).hexdigest()==doc['input_sha256']
assert hashlib.sha256((o/'folded.wav').read_bytes()).hexdigest()==doc['output_sha256']
print(f'{n} to {k} PCM frames; 6720 removed, both speech segments intact. Output frame {start} maps to input frame {end}.')
