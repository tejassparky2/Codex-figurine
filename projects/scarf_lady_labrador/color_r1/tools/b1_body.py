"""part map -> job rules: grey scarf bands from the texture, pink only in the dog mouth, biscuit top yellow,
cup inside cream, islands under 1.2 mm2 merged.  b1_body.py"""
import numpy as np; from common import *
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
from skimage.color import rgb2lab
z=np.load(W+"pm.npz"); v=z["v"].astype(float); f=z["f"].astype(np.int64); l=z["l"].astype(int).copy(); rgb=z["frgb"]; c=v[f].mean(1); x,y,h=c.T
Lab=rgb2lab(rgb[None].astype(float)/255)[0]; ch=np.hypot(Lab[:,1],Lab[:,2])
nv=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); A=np.linalg.norm(nv,axis=1)/2; nz=nv[:,2]/np.maximum(2*A,1e-12)
# scarf grey bands: low-chroma mid-grey texture inside the scarf
sc=(x>-48)&(x<-8)&(y<-12)&(h>40)&(h<112)&np.isin(l,[3,4])
l[sc&(ch<15)&(Lab[:,0]>30)&(Lab[:,0]<75)]=5
# pink only in the dog mouth (below the biscuit), biscuit top -> yellow, everything else pink -> neighbours
mouth=np.linalg.norm(c-[33,-43,85],axis=1)<14
bis=(l==7)&mouth&(nz>0.6)&(x<31)&(h>83.5)
l[bis]=4
bad=(l==7)&~mouth; l[bad]=-1
fa=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); fa.sort(1); ix=np.tile(np.arange(len(f)),3); k=fa[:,0]*len(v)+fa[:,1]; o=np.argsort(k,kind="stable"); s=k[o]; e=np.where(s[1:]==s[:-1])[0]; a,b=ix[o][e],ix[o][e+1]; ln=np.linalg.norm(v[fa[o][e][:,0]]-v[fa[o][e][:,1]],axis=1)
def fill(l):
    for it in range(200):
        u=l<0
        if not u.any(): break
        B=np.zeros((len(f),len(N))); q=(l[b]>=0)&u[a]; np.add.at(B,(a[q],l[b[q]]),ln[q]); q=(l[a]>=0)&u[b]; np.add.at(B,(b[q],l[a[q]]),ln[q]); g=u&(B.sum(1)>0); l[g]=B[g].argmax(1)
    return l
l=fill(l)
for it in range(8):
    m=l[a]==l[b]; n,cc=connected_components(coo_matrix((np.ones(m.sum()),(a[m],b[m])),shape=(len(f),)*2),directed=False); ar=np.bincount(cc,A)
    sm=ar[cc]<1.2
    if not sm.any(): break
    q=(l[a]!=l[b]); B=np.zeros((n,len(N))); np.add.at(B,(cc[a[q]],l[b[q]]),ln[q]); np.add.at(B,(cc[b[q]],l[a[q]]),ln[q]); l[sm]=B.argmax(1)[cc][sm]
for i,nm in enumerate(N): print(nm,A[l==i].sum().round(1))
np.savez(W+"b1.npz",v=z["v"],f=z["f"],l=l.astype(np.int16),frgb=rgb,protect=np.zeros(len(f),bool))
