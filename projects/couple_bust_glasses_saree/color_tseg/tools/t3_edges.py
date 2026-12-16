import sys, numpy as np
R="C:/Users/tejas/Documents/figurines"; W=R+"/projects/saint_serpent_throne/color_v3/work"; sys.path[:0]=[R+"/scripts",W+"/tools",W]
import rv
from PIL import Image,ImageDraw,ImageFont
z=np.load("color_tseg/work/colour.npz"); V,F,t,b=[z[k] for k in("v","f","ours","best")]; H=["#E6BAA8","#141416","#F4F4F2","#8D4931","#854C83","#D67842","#EFC13A","#BB1D11"]
VO=[];FO=[];LO=[];n=0
for q in("groom","bride"):
    y=np.load(f"color_r3o/parts/{q}.npz"); l=y["l"].astype(int).copy(); l[y["brush_gold"].astype(bool)]=6; VO.append(y["v"].astype(float));FO.append(y["f"].astype(np.int64)+n);LO.append(l);n+=len(y["v"])
tr=rv.Look(V,F,b,H); ou=rv.Look(np.vstack(VO),np.vstack(FO),np.concatenate(LO),H)
f=ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf",40)
def sheet(v,out,s=700):
    o=Image.new("RGB",(s*len(v),2*(s+64)),"white"); d=ImageDraw.Draw(o)
    for r,(nm,lk) in enumerate((("Painted from Tripo's colour parts",tr),("Our colouring now",ou))):
        d.text((20,r*(s+64)+6),nm,font=f,fill="#111")
        for k,(c,h,y,e) in enumerate(v): o.paste(lk.shot(np.array(c,float),h,y,e,s,mode="lit")[0].convert("RGB"),(k*s,r*(s+64)+64))
    o.save(out,quality=91)
sheet([((-15,-8,113),13,0,0),((22,-22,86),14,0,0),((-15,-11,88),11,0,0),((10,-12,50),13,30,0)],"color_tseg/work/edges.jpg")
sheet([((-14,-10,97),28,0,0),((20,-18,82),28,35,0),((-3,-25,23),14,0,0),((0,0,62),70,240,0)],"color_tseg/renders/tripo_colour_vs_ours.jpg")
