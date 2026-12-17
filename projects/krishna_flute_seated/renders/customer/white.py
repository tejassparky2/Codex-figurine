"""white/krishna_*.png (cut out) -> plain white pictures for the customer: front + 4 sides."""
from PIL import Image, ImageDraw, ImageFont
f=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",44); im={}
for n in ("front","right","back","left"):
    p=Image.open(f"white/krishna_{n}.png").convert("RGBA"); b=Image.new("RGBA",p.size,"white"); b.alpha_composite(p); im[n]=b.convert("RGB")
im["front"].save("white/krishna_front.jpg",quality=94); W,H=1200,1500; s=Image.new("RGB",(2*W,2*(H+90)),"white"); d=ImageDraw.Draw(s)
for i,(n,t) in enumerate((("front","Front"),("right","Right side"),("back","Back"),("left","Left side"))):
    x,y=i%2*W,i//2*(H+90); s.paste(im[n].resize((W,H),3),(x,y)); d.text((x+W/2,y+H+36),t,font=f,fill=(70,70,70),anchor="mm")
s.save("white/krishna_4sides.jpg",quality=93)
