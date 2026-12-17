"""clay | texture | paint at chosen spots.  zoom.py IN.npz OUT.jpg  x,y,z,half,yaw,elev ..."""
import sys, numpy as np; from common import *; import rv
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); H[1]="#303036"
g=rv.Look(V,F,np.zeros(len(F),int),["#C8C8C8"]); lk=rv.Look(V,F,z["l"].astype(int),H); o=[]
for s in sys.argv[3:]:
    x,y,q,h,yw,el=map(float,s.split(",")); c=np.array([x,y,q])
    o+=[rv.label(g.shot(c,h,yw,el,700,mode="lit")[0],s),rv.tex_shot(lk,z["frgb"].astype(float),c,h,yw,el,700)[0],lk.shot(c,h,yw,el,700,mode="lit")[0]]
rv.grid(o,6).convert("RGB").save(sys.argv[2],quality=90)
