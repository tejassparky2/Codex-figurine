import sys; sys.path[:0]=["../saint_serpent_throne/color_v3/work/tools","../saint_serpent_throne/color_v3/work"]
import numpy as np, rv
H=["#E6BAA8","#141416","#F4F4F2","#8D4931","#854C83","#D67842","#EFC13A","#BB1D11"]
out=sys.argv[1]; V=[];F=[];L=[];n=0
for p in sys.argv[2:]:
    z=np.load(p); l=z["l"].astype(int).copy(); l[z["brush_gold"].astype(bool)]=6; V.append(z["v"].astype(float));F.append(z["f"].astype(np.int64)+n);L.append(l);n+=len(z["v"])
lk=rv.Look(np.vstack(V),np.vstack(F),np.concatenate(L),H); o=[]
for c,h,y,e in (((-9,-20,24),10,20,-25),((-9,-20,24),10,60,-10),((-9,-20,24),10,60,35),((-9,-20,24),10,0,60),((8,-27,22),14,0,10),((20,-27,18),14,-20,30)):
    for md in("lit","grey"): o.append(rv.label(lk.shot(np.array(c,float),h,y,e,700,mode=md)[0],f"{c} yaw {y} el {e} {md}"))
rv.grid(o,4).convert("RGB").save(out,quality=90)
