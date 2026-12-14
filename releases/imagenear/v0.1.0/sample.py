"""Create original chart pictograms and an invalid local picture fixture."""
import json
from pathlib import Path
import sys
from PIL import Image,ImageDraw
p=Path(sys.argv[1]);p.mkdir()

def chart(name,scale,horizontal=False):
    im=Image.new("RGB",(64*scale,64*scale),"white")
    d=ImageDraw.Draw(im)
    bars=[(4,36,15,59),(26,22,37,59),(48,8,59,59)]
    for l,t,r,b in bars:
        if horizontal: l,t,r,b=t,l,b,r
        d.rectangle((l*scale,t*scale,(r+1)*scale-1,(b+1)*scale-1),fill="black")
    im.save(p/name)

chart("query.png",1)
(p/"same.png").write_bytes((p/"query.png").read_bytes())
chart("large.png",2)
chart("horizontal.png",1,True)
(p/"broken.png").write_bytes(b"not a PNG")
for name,images in (("demo.json",["horizontal.png","large.png","same.png"]),
                    ("no-match.json",["horizontal.png"]),("invalid.json",["broken.png"])):
    (p/name).write_text(json.dumps(dict(query="query.png",archive=images,max_distance=0))+"\n")
