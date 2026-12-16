"""cv.py OUT groom.npz bride.npz : close-ups of the two circled places, paint + clay."""
import sys; sys.path[:0]=["../saint_serpent_throne/color_v3/work/tools","../saint_serpent_throne/color_v3/work"]
import numpy as np, rv
H=["#E6BAA8","#141416","#F4F4F2","#8D4931","#854C83","#D67842","#EFC13A","#BB1D11"]
out,g,b=sys.argv[1:4]; V=[];F=[];L=[];n=0
for p in (g,b):
    z=np.load(p); l=z["l"].astype(int).copy(); l[z["brush_gold"].astype(bool)]=6; V.append(z["v"].astype(float));F.append(z["f"].astype(np.int64)+n);L.append(l);n+=len(z["v"])
lk=rv.Look(np.vstack(V),np.vstack(F),np.concatenate(L),H); o=[]
for nm,c,h,ys in (("hair",(-18,-8,117),17,((0,0),(25,0),(-35,0))),("bangles",(-3,-30,30),13,((0,0),(25,10),(-35,0)))):
    for md in ("lit","grey"):
        for y,e in ys: o.append(rv.label(lk.shot(np.array(c,float),h,y,e,820,mode=md)[0],f"{nm} {y} {md}"))
rv.grid(o,3).convert("RGB").save(out,quality=90)
