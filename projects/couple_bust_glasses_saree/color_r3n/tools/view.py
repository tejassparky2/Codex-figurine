"""view.py OUT groom.npz bride.npz [--grey] : eye close-ups of both people: hero view (yaw 0), own front, +-25, both eyes."""
import sys,json; sys.path[:0]=["../saint_serpent_throne/color_v3/work","../saint_serpent_throne/color_v3/work/tools","../../scripts"]
import numpy as np, rv
P=["#E6BAA8","#141416","#F4F4F2","#8D4931","#854C83","#D67842","#EFC13A","#BB1D11"]
out,g,b=sys.argv[1:4]; fr=json.load(open("color_r1/work/frames.json")); o=[]
for n,p in (("groom",g),("bride",b)):
    z=np.load(p); v=z["v"].astype(float); l=z["l"].astype(int); c=v[z["f"]].mean(1); lk=rv.Look(v,z["f"],l,P); E=np.load("color_r3n/work/eyes_%s.npy"%n)
    import os
    Y=float(np.load("color_r3n/work/yaw_%s.npy"%n))
    for i,ctr in enumerate(E):
        for md in (("lit","grey") if "--grey" in sys.argv else ("lit",)):
            for y in (0,Y,Y-25,Y+25): o.append(rv.label(lk.shot(ctr,4.2,y,0,620,mode=md)[0],f"{n} eye{i} yaw {y:.0f} {md}"))
rv.grid(o,4).save(out,quality=90)
