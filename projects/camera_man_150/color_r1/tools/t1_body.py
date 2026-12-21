"""t1_body.py: texture snap (t0_tex) -> job rules: shirt above the belt / jeans below (belt 60-67 mm), red only on the camera front,
white only on the face (eyes are designed later), islands under 1.2 mm2 merged (beach b1_body).  work/b1.npz"""
import numpy as np; from common import *
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
z=np.load(W+"tex.npz"); v=z["v"].astype(float); f=z["f"].astype(np.int64); l=z["l"].astype(int).copy(); rgb=z["frgb"]; c=v[f].mean(1); x,y,h=c.T
A=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2
blue=np.isin(l,[4,5]); l[blue&(h<62.5)]=5; l[blue&(h>=62.5)]=4
red=l==6; cam=(h>70)&(h<90)&(np.abs(x)<14)&(y<-8); l[red&~cam]=-1
wh=l==2; face=(h>110)&(y<-8); l[wh&~face]=-1
fa=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); fa.sort(1); ix=np.tile(np.arange(len(f)),3); k=fa[:,0]*len(v)+fa[:,1]; o=np.argsort(k,kind="stable"); s=k[o]; e=np.where(s[1:]==s[:-1])[0]; a,b=ix[o][e],ix[o][e+1]; ln=np.linalg.norm(v[fa[o][e][:,0]]-v[fa[o][e][:,1]],axis=1)
for it in range(300):
    u=l<0
    if not u.any(): break
    B=np.zeros((len(f),len(N))); q=(l[b]>=0)&u[a]; np.add.at(B,(a[q],l[b[q]]),ln[q]); q=(l[a]>=0)&u[b]; np.add.at(B,(b[q],l[a[q]]),ln[q]); g=u&(B.sum(1)>0); l[g]=B[g].argmax(1)
for it in range(8):
    m=l[a]==l[b]; n,cc=connected_components(coo_matrix((np.ones(m.sum()),(a[m],b[m])),shape=(len(f),)*2),directed=False); ar=np.bincount(cc,A)
    sm=(ar[cc]<1.2)&~((l==6)&(ar[cc]>0.3))
    if not sm.any(): break
    q=(l[a]!=l[b]); B=np.zeros((n,len(N))); np.add.at(B,(cc[a[q]],l[b[q]]),ln[q]); np.add.at(B,(cc[b[q]],l[a[q]]),ln[q]); l[sm]=B.argmax(1)[cc][sm]
for i,nm in enumerate(N): print(nm,A[l==i].sum().round(1))
np.savez(W+"b1.npz",v=z["v"],f=z["f"],l=l.astype(np.int16),frgb=rgb,protect=np.zeros(len(f),bool))
