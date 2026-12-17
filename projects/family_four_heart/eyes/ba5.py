"""before | now faces for the owner"""
import sys,numpy as np; R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/projects/saint_serpent_throne/color_v3/work/tools",R+"/projects/saint_serpent_throne/color_v3/work"]
import rv; from PIL import Image,ImageDraw,ImageFont
H="#E6BAA8,#1A1A1E,#F4F4F2,#5A3A2C,#F9A800,#BB1D11,#2050B0,#C1A084,#7FB2E5,#8C979D,#F1B3C0".split(","); px=640; T=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",30)
V=[("boy","Boy: the edge you circled",(-28.5,-18,92.5),5.2,0),("boy","Boy",(-35,-18,90),11,0),("dad","Dad: brow from above",(-5.5,-15,127.5),5.5,-60),("mom","Mom: black spot by the ear",(4.5,-6.6,113),6,60)]
s=Image.new("RGB",(4*(px+14)-14,2*px+110),"white"); d=ImageDraw.Draw(s)
for i,(n,t,c,h,y) in enumerate(V):
    for j,q in enumerate(("ready/parts5_r4","ready/parts5")):
        z=np.load(f"{q}/{n}.npz"); k=rv.Look(z["v"].astype(float),z["f"].astype(np.int64),z["l"].astype(int),H); s.paste(Image.fromarray(np.asarray(k.shot(np.array(c,float),h,y,(45 if n=="dad" else 0),px,mode="lit")[0])[...,:3]),(i*(px+14),50+j*(px+50)))
    d.text((i*(px+14)+px/2,25),t+" - before",font=T,fill=(90,90,90),anchor="mm"); d.text((i*(px+14)+px/2,px+75),t+" - now",font=T,fill=(20,120,40),anchor="mm")
s.save("eyes/before_now_faces5.jpg",quality=92)
