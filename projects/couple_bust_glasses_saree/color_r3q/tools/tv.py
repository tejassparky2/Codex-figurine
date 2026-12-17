"""tv.py OUT bride.npz ... : both brow tails and temples, paint / clay, with mm ticks."""
import sys; sys.path[:0]=["../saint_serpent_throne/color_v3/work/tools","../saint_serpent_throne/color_v3/work","../../scripts"]
import numpy as np, rv
H=["#E6BAA8","#141416","#F4F4F2","#8D4931","#854C83","#D67842","#EFC13A","#BB1D11"]; o=[]
for p in sys.argv[2:]:
    z=np.load(p); l=z["l"].astype(int).copy(); l[z["brush_gold"].astype(bool)]=6; a=rv.Look(z["v"].astype(float),z["f"].astype(np.int64),l,H)
    for md in ("lit","grey"):
        for c,h,y,e in (((17.5,-19,91.5),7,0,0),((17.5,-19,91.5),5,20,0),((6.5,-3,94),6,-250,0),((6.5,-3,94),6,130,0)):
            o.append(rv.label(a.shot(np.array(c,float),h,y,e,620,mode=md)[0],f"{y} {md} {p[-22:]}"))
rv.grid(o,4).convert("RGB").save(sys.argv[1],quality=92)
