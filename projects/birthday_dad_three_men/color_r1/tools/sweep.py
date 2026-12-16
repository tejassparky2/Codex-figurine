"""B4 sweep: lit body sheets at 10 yaws + from above/below.  sweep.py IN.npz OUTDIR"""
import sys, numpy as np, os
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/projects/saint_serpent_throne/color_v3/work/tools",R+"/projects/saint_serpent_throne/color_v3/work"]
import rv
H=["#E6BAA8","#303036","#F4F4F2","#8C979D","#8D4931"]
z=np.load(sys.argv[1]); lk=rv.Look(z["v"].astype(float),z["f"].astype(np.int64),z["l"].astype(int),H); D=sys.argv[2]; os.makedirs(D,exist_ok=True)
for n,(zc,h) in {"heads":(120,32),"body":(80,32),"legs":(26,30)}.items():
    o=[rv.label(lk.shot(np.array((0,0,zc),float),h,y,e,1000,mode="lit")[0],f"{n} {y} e{e}") for y,e in ((30,0),(-30,0),(60,0),(-60,0),(120,0),(-120,0),(150,0),(-150,0),(0,40),(180,40),(0,-40),(180,-40))]
    for i in (0,6): rv.grid(o[i:i+6],3).convert("RGB").save(f"{D}/{n}{i//6}.jpg",quality=88)
