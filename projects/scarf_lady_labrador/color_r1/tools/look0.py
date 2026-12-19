"""texture + grey clay views of the raw mesh.  look0.py OUTDIR"""
import sys, numpy as np, re, inspect
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/projects/saint_serpent_throne/color_v3/work/tools",R+"/projects/saint_serpent_throne/color_v3/work"]
import rv
z=np.load(R+"/projects/scarf_lady_labrador/intake/mesh.npz"); v=z["v"].astype(float); f=z["f"].astype(np.int64); rgb=z["rgb"]; print(rgb.shape,rgb.dtype)
out=sys.argv[1]
from scipy.cluster.vq import kmeans2
fc=rgb[f].astype(float).mean(1); np.random.seed(0); cen,_=kmeans2(fc[::97],31,minit="++",iter=25); from scipy.spatial import cKDTree
inv=cKDTree(cen).query(fc)[1]; cols=["#%02X%02X%02X"%tuple(np.clip(c,0,255).astype(int)) for c in cen]
clay=rv.Look(v,f,np.zeros(len(f),int),["#C8C8C8"]); tex=rv.Look(v,f,inv,cols)
def sheet(look,views,n,px,fn):
    o=[rv.label(look.shot(np.array(c,float),h,y,e,px,mode="lit")[0],t) for t,c,h,y,e in views]
    rv.grid(o,n).convert("RGB").save(out+"/"+fn,quality=90)
if len(sys.argv)<3: S=[("front",(0,0,75),172,0,0),("right",(0,0,75),172,90,0),("back",(0,0,75),172,180,0),("left",(0,0,75),172,270,0)]
if len(sys.argv)<3: sheet(tex,S,4,800,"tex4.jpg"); sheet(clay,S,4,800,"clay4.jpg")
if len(sys.argv)>2:
    H=(-39,-12,104)
    sheet(clay,[("face",H,40,0,0),("face -35",H,40,-35,0),("face 35",H,40,35,0),("hand up",(6,0,124),16,0,0),("hand up back",(6,0,124),16,180,0),("foot up",(70,0,120),18,0,0),("foot up side",(70,0,120),18,70,0),
     ("hand floor",(-38,-10,8),20,0,10),("hand floor top",(-38,-10,5),20,0,70),("foot floor",(52,0,10),20,0,10),("hand sole",(-38,-10,3),20,0,-80),("foot sole",(52,0,3),20,0,-80)],4,640,"clay_parts.jpg")
    sheet(tex,[("face",H,40,0,0),("face -35",H,40,-35,0),("face 35",H,40,35,0),("belt",(28,-8,58),26,0,0)],4,640,"tex_parts.jpg")
