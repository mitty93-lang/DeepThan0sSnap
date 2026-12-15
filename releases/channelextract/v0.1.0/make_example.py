"""Original analytic 24-bit stereo file using the RIFF layout independently."""
import hashlib,struct
from pathlib import Path
pairs=[(1,-1),(8388607,-8388608),(100,-125),(0,257),(-7,0)]
raw=b''.join(x.to_bytes(3,'little',signed=True) for p in pairs for x in p)
fmt=struct.pack('<HHIIHH',1,2,16000,96000,6,24)
body=b'WAVEfmt '+struct.pack('<I',len(fmt))+fmt+b'data'+struct.pack('<I',len(raw))+raw
wav=b'RIFF'+struct.pack('<I',len(body))+body
Path('channels.wav').write_bytes(wav)
Path('fixture-pin.txt').write_text(hashlib.sha256(wav).hexdigest()+'\n')
