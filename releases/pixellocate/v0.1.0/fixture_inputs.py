"""Write original designed raster checks; no third-party images."""
from PIL import Image,ImageDraw
a=Image.new('RGB',(256,128),'white')
d=ImageDraw.Draw(a);d.rectangle((32,16,191,79),fill='maroon')
d.rectangle((96,32,127,63),fill='orange')
a.save('wide.png')
b=Image.new('RGB',(64,128),'navy')
ImageDraw.Draw(b).rectangle((4,24,35,79),fill='lime')
b.save('tall.png')
