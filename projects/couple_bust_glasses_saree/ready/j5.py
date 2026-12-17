import sys, numpy as np; sys.path[:0]=["scripts/qa","scripts","."]
from joint_path import Field, vec
a,b=[np.load(f"projects/couple_bust_glasses_saree/ready/work/{n}.npz") for n in ("g2","b1")]
V,F,W,H=a["v"].astype(float),a["f"].astype(int),b["v"].astype(float),b["f"].astype(int); lo=np.maximum(V.min(0),W.min(0))-8; hi=np.minimum(V.max(0),W.max(0))+8
import time; t=time.time(); S=Field(V,F,lo,hi,.25); P=W[H].mean(1); A=np.linalg.norm(np.cross(W[H[:,1]]-W[H[:,0]],W[H[:,2]]-W[H[:,0]]),axis=1)/2; cap=b["cap"].astype(bool); n=np.flatnonzero(((P>lo)&(P<hi)).all(1)); rng=np.random.default_rng(0); sm=rng.choice(n,min(len(n),150000),replace=False); k=len(n)/len(sm); st=np.r_[0,np.arange(.4,4,.4),np.arange(4,9,.8),10,13,17,22,30]; r=[]
print("field",S.g.shape,time.time()-t,flush=True)
for el in range(30,73,6):
    for az in range(-12,85,8):
        d=vec(el,az); m=np.zeros(len(sm),"f4")
        for s in st: m=np.maximum(m,S(P[sm]+d*s))
        q=m>.15; r.append((round(float(np.sort(m)[-8]),2),round(float((A[sm]*q*~cap[sm]).sum()*k),1),round(float((A[sm]*q).sum()*k),1),round(float(np.sort(m*~cap[sm])[-8]),2),el,az))
for key in (0,1,3): print(sorted(r,key=lambda x:x[key])[:6])
