# given the owner's photos: cuff gap ~2-3 mm, body slit, sleeve ~1 mm.  Where do printed (fatter) parts collide when pushed home?  bite depth per zone along the way in
import sys, numpy as np; sys.path[:0]=["scripts/qa","scripts","."]
from joint_path import Field
R="projects/couple_green_saree/color_v8/ready/"; a,b=[np.load(R+p) for p in ("glasses/g_D.npz","final/bride_face3e.npz")]
V,F,W,H=a["v"].astype(float),a["f"].astype(int),b["v"].astype(float),b["f"].astype(int)
S=Field(V,F,[-20,-27,55],[45,27,165],.15); P=W[H].mean(1); cap=b["cap"].astype(bool)
for el,az in ((-15,135),(0,120),(-15,150),(0,105)):
    e,z=np.radians([el,az]); d=np.array([np.cos(e)*np.sin(z),np.cos(e)*np.cos(z),np.sin(e)]); print("dir",d.round(2))
    for s in (.5,1,2,3,4,6):
        q=S(P+d*s); k=q>.15; 
        if not k.any(): print(" ",s,"free"); continue
        from scipy.cluster.hierarchy import fclusterdata
        I=np.flatnonzero(k); sub=I[np.argsort(-q[I])][:3000]; c=fclusterdata(P[sub],2.5,"distance"); print(" ",s,[(round(float(q[sub][c==j].max()),2),P[sub][c==j].mean(0).round(1).tolist()) for j in np.unique(c)][:8])
