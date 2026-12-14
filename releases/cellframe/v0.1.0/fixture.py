from PIL import Image,ImageDraw,ImageFont
im=Image.new("L",(650,300),255)
d=ImageDraw.Draw(im)
f=ImageFont.truetype("DejaVuSansMono.ttf",34)
for i,(a,b) in enumerate([("Item","Count"),("Apples","42"),("Pears","17")]):
    d.text((28,26+i*83),a,font=f,fill=0)
    d.text((356,26+i*83),b,font=f,fill=0)
im.save("example.png")
