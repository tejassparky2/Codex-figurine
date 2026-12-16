"""pv.py OUT groom.npz bride.npz : blouse edge against his jacket + her sideburn, paint / clay / Tripo texture."""
import sys; sys.path[:0]=["../saint_serpent_throne/color_v3/work/tools","../saint_serpent_throne/color_v3/work"]
import numpy as np, rv
H=["#E6BAA8","#141416","#F4F4F2","#8D4931","#854C83","#D67842","#EFC13A","#BB1D11"]
out,g,b=sys.argv[1:4]; V=[];F=[];L=[];W=[];n=0
for k,p in enumerate((g,b)):
    z=np.load(p); l=z["l"].astype(int).copy(); l[z["brush_gold"].astype(bool)]=6; V.append(z["v"].astype(float));F.append(z["f"].astype(np.int64)+n);L.append(l);W.append(np.full(len(l),k));n+=len(z["v"])
V=np.vstack(V);F=np.vstack(F);L=np.concatenate(L);W=np.concatenate(W); a=rv.Look(V,F,L,H); w=rv.Look(V,F,W,["#4F9BD9","#E58A3C"]); o=[]
S=(("sideburn",(24,-22,88),13,((-15,0),(0,0),(25,0))),("blouse back",(19,23,60),12,((230,10),(245,15),(260,10))),("blouse",(10,-9,58),12,((15,10),(30,15),(45,0)))) if len(sys.argv)>4 else (("blouse",(10,-9,58),12,((15,10),(30,15),(45,0))),("blouse back",(19,23,60),12,((200,10),(230,10),(260,10))),("sideburn",(24,-24,84),8,((-15,0),(0,0),(25,0))))
for nm,c,h,ys in S:
    for md,lk in ((("lit",a),("grey",a)) if len(sys.argv)>4 else (("lit",a),("grey",a),("who",w))):
        for y,e in ys: o.append(rv.label(lk.shot(np.array(c,float),h,y,e,560,mode="lit" if md=="who" else md)[0],f"{nm} {y} {md}"))
rv.grid(o,6 if len(sys.argv)>4 else 9).convert("RGB").save(out,quality=90)
