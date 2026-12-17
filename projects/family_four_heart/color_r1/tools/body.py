"""body close-ups, black shown dark grey: body.py IN OUTPREFIX"""
import sys, numpy as np; from common import *; import rv
H[1]="#3A3A44"; z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); lk=rv.Look(V,F,z["l"].astype(int),H); cx=(V.max(0)+V.min(0))/2
for nm,ys in (("a",(0,45,-45)),("b",(180,135,-135)),("c",(90,-90))):
    o=[]
    for y in ys:
        a=np.radians(y); s=np.array([np.cos(a),-np.sin(a),0]); w=np.abs((V-cx)@s).max()
        for zc in (18,52,88):
            for k in ((-.5,.5) if w>30 else (0,)):
                c=cx.copy(); c[2]=zc; c=c+s*k*w; o.append(rv.label(lk.shot(c,20,y,0 if zc>30 else 10,900,mode="lit")[0],f"{y} z{zc} {'LR'[k>0] if k else ''}"))
    rv.grid(o,6).convert("RGB").save(sys.argv[2]+f"_{nm}.jpg",quality=86)
