"""bv.py OUT bride.npz [before.npz] : her brows, paint / bare clay, from in front of her face and both sides."""
import sys; sys.path[:0]=["../saint_serpent_throne/color_v3/work/tools","../saint_serpent_throne/color_v3/work","../../scripts"]
import numpy as np, rv
H=["#E6BAA8","#141416","#F4F4F2","#8D4931","#854C83","#D67842","#EFC13A","#BB1D11"]; o=[]
for p in sys.argv[2:]:
    z=np.load(p); l=z["l"].astype(int).copy(); l[z["brush_gold"].astype(bool)]=6; a=rv.Look(z["v"].astype(float),z["f"].astype(np.int64),l,H)
    S=[(np.array([9.,-17,94.]),7.5,50,0),(np.array([7.2,-10.5,95.]),4,65,0),(np.array([12.,-23,93.5]),4,35,0)]
    for md in ("lit","grey"):
        for c,h,y,e in S: o.append(rv.label(a.shot(c,h,y,e,620,mode=md)[0],f"{y} {md} {p[-22:]}"))
rv.grid(o,3).convert("RGB").save(sys.argv[1],quality=92)
