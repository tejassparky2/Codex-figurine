"""before | after sheet (same cameras, lit filament colours) for the owner"""
import sys,numpy as np,cv2; R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/projects/saint_serpent_throne/color_v3/work/tools",R+"/projects/saint_serpent_throne/color_v3/work"]
import rv
from PIL import Image,ImageDraw,ImageFont
H=['#E6BAA8','#1A1A1E','#FFFFFF','#D4AF37','#FFCC33','#00B51B']; K=[]
for p in ("gold_fix/k1.npz","leak/final.npz"):
    z=np.load(p); K.append(rv.Look(z["v"].astype(float),z["f"].astype(np.int64),z["l"].astype(int),H))
V=[("Eyes and brows",(-4,-12,90),9.5,0,12),("Belt at the back",(0,30,34),20,180,0),("Green cloth at his knee",(38,-12,17),17,-30,5),("Belt at his left side",(20,12,36),9,-115,0)]
px=760; T=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",34); s=Image.new("RGB",(2*px+20,len(V)*(px//1+60)+60),"white"); d=ImageDraw.Draw(s); d.text((px/2,30),"Before",font=T,fill=(60,60,60),anchor="mm"); d.text((px*1.5+20,30),"Now",font=T,fill=(20,120,40),anchor="mm")
for i,(t,c,h,y,e) in enumerate(V):
    for j,k in enumerate(K): s.paste(Image.fromarray(np.asarray(k.shot(np.array(c,float),h,y,e,px,mode="lit")[0])[...,:3]),(j*(px+20),60+i*(px+60)))
    d.text((px+10,60+i*(px+60)+px+26),t,font=T,fill=(60,60,60),anchor="mm")
s.save("leak/pics/before_now.jpg",quality=92)
