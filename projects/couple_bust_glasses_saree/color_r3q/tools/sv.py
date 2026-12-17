"""sv.py OUT bride.npz ... : saree edge and sleeve hem on her back arm, paint / clay."""
import sys; sys.path[:0]=["../saint_serpent_throne/color_v3/work/tools","../saint_serpent_throne/color_v3/work","../../scripts"]
import numpy as np, rv
H=["#E6BAA8","#141416","#F4F4F2","#8D4931","#854C83","#D67842","#EFC13A","#BB1D11"]; o=[]
for p in sys.argv[2:]:
    z=np.load(p); l=z["l"].astype(int).copy(); l[z["brush_gold"].astype(bool)]=6; a=rv.Look(z["v"].astype(float),z["f"].astype(np.int64),l,H)
    for md in ("lit","grey"):
        for c,h,y,e in (((20,32,20),22,-90,0),((10,36,24),22,-120,0),((20,36,24),22,-150,0)): o.append(rv.label(a.shot(np.array(c,float),h,y,e,620,mode=md)[0],f"{y} {md} {p[-22:]}"))
rv.grid(o,3).convert("RGB").save(sys.argv[1],quality=92)
