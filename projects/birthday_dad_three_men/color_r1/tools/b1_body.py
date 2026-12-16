"""part map -> allowed colours per zone: brown only on the left man's shoes, grey only on dad's hair and the right man's trousers / loops.
Faces outside their zone take black / skin / white by the texture (nearest of the zone's colours), then islands are merged."""
import sys, numpy as np
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/scripts",R+"/scripts/auto"]
import colorspace as CS
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
W=R+"/projects/birthday_dad_three_men/color_r1/work/"
z=np.load(W+"pm.npz"); v=z["v"].astype(float); f=z["f"].astype(np.int64); l=z["l"].astype(int).copy(); rgb=z["frgb"]
c=v[f].mean(1); A=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2
fn=[n for n in dir(CS) if "lab" in n.lower()]; print(fn)
import cv2; lab=cv2.cvtColor((rgb[None].astype(np.float32)/255),cv2.COLOR_RGB2LAB)[0]
SK,BK,WH,GR,BR=range(5)
P={SK:(64,33,56),BK:(4,0,2),WH:(94,1,6),GR:(80,9,19)}
def near(m,labs):
    D=np.stack([np.linalg.norm(lab[m]-np.array(P[k],float),axis=1) for k in labs],1); l[m]=np.array(labs)[D.argmin(1)]
shoe=(c[:,2]<14)&(c[:,0]<-8)
bad=(l==BR)&~shoe; print("brown outside shoes mm2",A[bad].sum().round(1)); near(bad,[SK,BK])
head=c[:,2]>100
gr=(l==GR)&head&~((c[:,0]>-21)&(c[:,0]<25)); print("grey in the sons' heads",A[gr].sum().round(2)); near(gr,[SK,BK,WH])
fa=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); fa.sort(1); ix=np.tile(np.arange(len(f)),3); k=fa[:,0]*len(v)+fa[:,1]; o=np.argsort(k,kind="stable"); s=k[o]; e=np.where(s[1:]==s[:-1])[0]; a,b=ix[o][e],ix[o][e+1]; ln=np.linalg.norm(v[fa[o][e][:,0]]-v[fa[o][e][:,1]],axis=1)
for it in range(6):
    m=l[a]==l[b]; n,cc=connected_components(coo_matrix((np.ones(m.sum()),(a[m],b[m])),shape=(len(f),)*2),directed=False); ar=np.bincount(cc,A); sm=ar[cc]<1.0
    if not sm.any(): break
    e=(l[a]!=l[b]); B=np.zeros((n,5)); np.add.at(B,(cc[a[e]],l[b[e]]),ln[e]); np.add.at(B,(cc[b[e]],l[a[e]]),ln[e]); new=B.argmax(1); ch=sm&(ar[cc]<1.0); print("islands <1 mm2:",(ar<1).sum(),A[ch].sum().round(2)); l[ch]=new[cc][ch]
for i,nm in enumerate(("skin","black","white","grey","brown")): print(nm,A[l==i].sum().round(1))
np.savez(W+"b1.npz",v=z["v"],f=z["f"],l=l.astype(np.int16),frgb=rgb)
