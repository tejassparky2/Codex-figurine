"""cut-out renders -> plain white front + 4 sides"""
from PIL import Image, ImageDraw, ImageFont
P="C:/Users/tejas/Documents/figurines/projects/family_four_heart/leak/pics/"; f=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",44); im={}
for n in ("front","right","back","left"):
    p=Image.open(P+f"family_{n}.png").convert("RGBA"); b=Image.new("RGBA",p.size,"white"); b.alpha_composite(p); im[n]=b.convert("RGB")
im["front"].save(P+"family_front.jpg",quality=94); a=im["front"]; W=1200; H=int(W*a.size[1]/a.size[0]); s=Image.new("RGB",(2*W,2*(H+90)),"white"); d=ImageDraw.Draw(s)
for i,(n,t) in enumerate((("front","Front"),("right","Right side"),("back","Back"),("left","Left side"))):
    x,y=i%2*W,i//2*(H+90); s.paste(im[n].resize((W,H),3),(x,y)); d.text((x+W/2,y+H+36),t,font=f,fill=(70,70,70),anchor="mm")
s.save(P+"family_4sides.jpg",quality=92); print(a.size)
