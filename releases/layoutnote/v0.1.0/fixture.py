"""Create the original local printed-text OCR fixture (optional Pillow)."""
import sys
from PIL import Image,ImageDraw,ImageFont
im=Image.new('L',(800,210),255)
draw=ImageDraw.Draw(im)
font=ImageFont.truetype(sys.argv[1],49)
draw.text((21,32),'LIBRARY ACCESS',font=font,fill=0)
draw.text((21,118),'MONDAY MORNING',font=font,fill=0)
im.save(sys.argv[2],dpi=(150,150))
