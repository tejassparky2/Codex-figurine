from PIL import Image, ImageDraw, ImageFont
W,H=1200,1500; f=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",44); s=Image.new("RGB",(2*W,2*(H+90)),"white"); d=ImageDraw.Draw(s)
for i,(n,t) in enumerate((("front","Front"),("right","Right side"),("back","Back"),("left","Left side"))):
    im=Image.open(f"krishna_{n}.png").convert("RGB").resize((W,H),Image.LANCZOS); x,y=i%2*W,i//2*(H+90); s.paste(im,(x,y)); d.text((x+W/2,y+H+42),t,font=f,fill=(70,70,70),anchor="mm")
s.save("krishna_customer_4sides.jpg",quality=94)
