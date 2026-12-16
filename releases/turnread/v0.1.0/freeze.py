from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
D=Path('fixtures')
cases=[(0,['READING ROOM HOURS','PLEASE SIGN THE VISITOR BOOK','RETURN ALL MAPS TO THE DESK']),(90,['GARDEN CLUB NOTICE','BRING WATER AND WORK GLOVES','MEET BY THE WEST ENTRANCE']),(180,['COMMUNITY ARCHIVE GUIDE','KEEP THE ORIGINAL FOLDER ORDER','WRITE THE BOX NUMBER CLEARLY']),(270,['WORKSHOP SAFETY CHECK','CLEAR THE TABLE BEFORE STARTING','KEEP THE EXIT PATH OPEN'])]
rows=[]
for i,(rot,lines) in enumerate(cases):
 im=Image.new('L',(1050,350),255);d=ImageDraw.Draw(im);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',36)
 for j,l in enumerate(lines):d.text((50,42+86*j),l,font=font,fill=0)
 f=D/f'original-{i}.png';im.rotate(rot,expand=True,fillcolor=255).save(f)
 rows.append(dict(file=f.name,rotation=rot,expected=' '.join(lines),sha=hashlib.sha256(f.read_bytes()).hexdigest()))
(D/'plan.json').write_text(json.dumps(rows,indent=2)+'\n')
