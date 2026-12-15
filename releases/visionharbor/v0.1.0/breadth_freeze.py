"""Create original geometric and text test inputs; use before inspecting outputs."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import hashlib,json
p=Path(__file__).resolve().parent/'breadth'
cases=[]
for i,(kind,answer) in enumerate([('shape','circle'),('shape','square'),('shape','triangle'),('shape','rectangle'),('count','1'),('count','2'),('count','3'),('count','4'),('text','MOON'),('text','TREE'),('text','BOOK'),('text','RAIN')]):
 im=Image.new('RGB',(384,272),'white'); d=ImageDraw.Draw(im)
 if kind=='shape':
  if answer=='circle': d.ellipse((104,48,280,224),fill='black')
  if answer=='square': d.rectangle((104,48,280,224),fill='black')
  if answer=='triangle': d.polygon([(192,45),(99,221),(285,221)],fill='black')
  if answer=='rectangle':d.rectangle((62,79,322,193),fill='black')
  question='Which shape is shown: circle, square, triangle, or rectangle? Answer with one word.'
 elif kind=='count':
  for x,y in [(112,80),(272,80),(112,192),(272,192)][:int(answer)]:d.ellipse((x-29,y-29,x+29,y+29),fill='black')
  question='How many black dots are shown? Answer with a number only.'
 else:
  d.text((192,136),answer,fill='black',font=ImageFont.load_default(size=87),anchor='mm',stroke_width=1)
  question='Read the single printed word. Return the word only.'
 name=f'{kind}-{i%4+1}.png'; im.save(p/name)
 cases.append(dict(id=name[:-4],file=name,sha256=hashlib.sha256((p/name).read_bytes()).hexdigest(),question=question,expected=answer,kind=kind))
(p/'plan.json').write_text(json.dumps(cases,indent=2)+'\n')
