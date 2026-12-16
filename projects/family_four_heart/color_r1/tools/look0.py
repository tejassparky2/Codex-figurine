"""texture + grey clay views of the raw mesh.  look0.py OUTDIR"""
import sys, numpy as np, re, inspect
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/projects/saint_serpent_throne/color_v3/work/tools",R+"/projects/saint_serpent_throne/color_v3/work"]
import rv
z=np.load(R+"/projects/family_four_heart/intake/mesh.npz"); v=z["v"].astype(float); f=z["f"].astype(np.int64); rgb=z["rgb"]; print(rgb.shape,rgb.dtype)
out=sys.argv[1]
from scipy.cluster.vq import kmeans2
fc=rgb[f].astype(float).mean(1); np.random.seed(0); cen,_=kmeans2(fc[::97],31,minit="++",iter=25); from scipy.spatial import cKDTree
inv=cKDTree(cen).query(fc)[1]; cols=["#%02X%02X%02X"%tuple(np.clip(c,0,255).astype(int)) for c in cen]
clay=rv.Look(v,f,np.zeros(len(f),int),["#C8C8C8"]); tex=rv.Look(v,f,inv,cols)
def sheet(look,views,n,px,fn):
    o=[rv.label(look.shot(np.array(c,float),h,y,e,px,mode="lit")[0],t) for t,c,h,y,e in views]
    rv.grid(o,n).convert("RGB").save(out+"/"+fn,quality=90)
S=[("front",(0,0,75),160,0,0),("right",(0,0,75),160,90,0),("back",(0,0,75),160,180,0),("left",(0,0,75),160,270,0)]
sheet(tex,S,4,900,"tex4.jpg"); sheet(clay,S,4,900,"clay4.jpg")
heads=[("boy",(-36,-8,88),44),("dad",(-11,-5,122),56),("mom",(22,-5,112),52),("girl",(36,-10,70),44)]
for k,l in (("clay",clay),("tex",tex)):
    sheet(l,[(n+" %d"%y,c,h,y,0) for y in (0,-35,35) for n,c,h in heads],4,800,k+"_heads.jpg")
sheet(clay,[("hand on boy",(-44,-5,65),34,-10,0),("bag, girl hand",(20,-15,55),44,0,0),("hand on shoulder",(36,-5,92),34,10,0),("hand on girl",(50,-5,50),34,30,0),
 ("boy hand",(-40,-8,42),34,-10,0),("shoes",(0,-10,8),116,0,20),("soles",(0,0,0),116,0,-70),("back hands",(0,10,75),116,180,0)],4,800,"clay_parts.jpg")
if len(sys.argv)>2:
    from PIL import Image
    S=[("front",(0,0,75),80,0,0),("right",(0,0,75),80,90,0),("back",(0,0,75),80,180,0),("left",(0,0,75),80,270,0)]
    a=[look.shot(np.array(c,float),h,y,e,1500,mode="lit")[0].convert("RGB") for look in (tex,clay) for t,c,h,y,e in S]
    w=1250; W=Image.new("RGB",(4*w,3000),"#F7F7F7")
    for i,x in enumerate(a): W.paste(x.crop(((1500-w)//2,0,(1500+w)//2,1500)),(i%4*w,i//4*1500))
    W.resize((2*w,1500)).save(out+"/family_model_4sides.jpg",quality=92)
    sheet(tex,[("shoes",(-25,-10,9),18,0,20),("shoes",(25,-10,9),18,0,20)],2,1000,"shoes.jpg")
    sheet(clay,[("shoes",(-25,-10,9),18,0,20),("shoes",(25,-10,9),18,0,20)],2,1000,"shoes_clay.jpg")
