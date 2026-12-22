import numpy as np, sys
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/scripts/qa",R+"/scripts"]
import partmap_score as S
from scipy.spatial import cKDTree
z=np.load(R+"/projects/couple_bust_glasses_saree/color_tseg/work/colour.npz"); V=z["v"]; F=z["f"]; p=z["part"]
for dec in (4,3,2):
    Vw,Fw=S.weld(V,F,dec); fa,fb,e=S.adjacency(Fw,len(Vw)); print(dec,len(Vw),"pairs",len(fa),"of",len(F)*3//2,"cross-part",(p[fa]!=p[fb]).sum())
# open edges per part: boundary verts
Vw,Fw=S.weld(V,F,4)
a=Fw[:,[0,1,2]].ravel(); b=Fw[:,[1,2,0]].ravel(); lo=np.minimum(a,b); hi=np.maximum(a,b); key=lo*len(Vw)+hi; u,c=np.unique(key,return_counts=True)
print("edges with count 1:",(c==1).sum(),"2:",(c==2).sum(),">2:",(c>2).sum())
bv=np.unique(np.r_[u[c==1]//len(Vw),u[c==1]%len(Vw)])
# distance from boundary verts to nearest vert of another part
pv=np.zeros(len(Vw),int); pv[Fw.ravel()]=np.repeat(p,3)
d=[]
t=cKDTree(Vw)
dd,ii=t.query(Vw[bv],k=4)
for j in range(1,4):
    m=pv[ii[:,j]]!=pv[bv]
    d.append(np.where(m,dd[:,j],np.inf))
d=np.min(d,0); print("boundary verts",len(bv),"dist to other-part vert pcts",np.percentile(d[np.isfinite(d)],[5,50,95]),"finite",np.isfinite(d).mean())
