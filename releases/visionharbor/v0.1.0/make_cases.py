"""Original CC0 analytic visual panels; labels established by fixture authorship."""
import hashlib,json
from pathlib import Path
from PIL import Image,ImageDraw
root=Path('cases');root.mkdir(exist_ok=True)
out=[]
for i in range(12):
    w=224;h=224
    shape=['rectangle','ellipse','polygon'][i%3]
    for color in ('red','blue'):
        im=Image.new('RGB',(w,h),'white');d=ImageDraw.Draw(im)
        xy=(28+i*2,28+(i%4)*3,180-i*2,190-(i%3)*4)
        if shape=='polygon':d.polygon([(xy[0],xy[3]),(xy[2],xy[3]),(110,xy[1])],fill=color)
        else:getattr(d,shape)(xy,fill=color)
        p=root/f'{i+1:02d}-{color}.png';im.save(p)
        out.append(dict(id=p.stem,file=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
           question='What color is the large shape? Answer with one word: red or blue.',expected=color,pair=i+1))
(root/'plan.json').write_text(json.dumps(out,indent=2)+'\n')
