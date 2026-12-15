"""Create a fixture with PNG chunk bytes independently of Pillow."""
import hashlib,json,pathlib,struct,zlib
def part(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b))
pixels=[[(x*40,y*60,255-(x+y)*30,0 if x==2 else 255) for x in range(4)] for y in range(3)]
encoded=b''.join(b'\0'+bytes(x for p in row for x in p) for row in pixels)
b=b'\x89PNG\r\n\x1a\n'+part(b'IHDR',struct.pack('>IIBBBBB',4,3,8,6,0,0,0))+part(b'tEXt',b'Comment\0private demo metadata')+part(b'IDAT',zlib.compress(encoded,9))+part(b'IEND',b'')
pathlib.Path('swatch.png').write_bytes(b)
p=dict(source_sha256=hashlib.sha256(b).hexdigest(),color='#112233',boxes=[[1,0,3,2],[2,1,4,3]])
pathlib.Path('plan.json').write_text(json.dumps(p,indent=2)+'\n')
