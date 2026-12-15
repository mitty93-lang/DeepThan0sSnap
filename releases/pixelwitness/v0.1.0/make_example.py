"""Create the original fixture with a standard-library PNG encoder."""
import hashlib,json,pathlib,struct,zlib
def chunk(k,b):
    return struct.pack('>I',len(b))+k+b+struct.pack('>I',zlib.crc32(k+b))
red=(255,0,0,255);green=(0,255,0,128);clear=(129,51,2,0)
rows=[[red,green,clear,red],[green,clear,red,green],[red,red,green,clear]]
data=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',4,3,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\0'+bytes(x for p in row for x in p) for row in rows),9))+chunk(b'IEND',b'')
pathlib.Path('swatches.png').write_bytes(data)
req=dict(source_sha256=hashlib.sha256(data).hexdigest(),regions=[
    dict(id='whole',box=[0,0,4,3],expected={'#FF0000FF':5,'#00FF0080':4,'#81330200':3}),
    dict(id='upper-left',box=[0,0,2,2],expected={'#FF0000FF':1,'#00FF0080':2,'#81330200':1})])
pathlib.Path('expectations.json').write_text(json.dumps(req,indent=2)+'\n')
