from PIL import Image, ImageDraw, ImageFont
P="../renders/v2/cust_"; W,H=1200,1500; f=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",44); s=Image.new("RGB",(2*W,2*(H+90)),"white"); d=ImageDraw.Draw(s)
for i,n in enumerate(("front","right","back","left")):
    im=Image.open(P+n+".png").convert("RGB").resize((W,H),Image.LANCZOS); x,y=i%2*W,i//2*(H+90); s.paste(im,(x,y)); d.text((x+W/2,y+H+42),{"front":"Front","right":"Right side","back":"Back","left":"Left side"}[n],font=f,fill=(70,70,70),anchor="mm")
s.save("../renders/v2/saint_customer_4sides_v2.jpg",quality=94)
