"""her lash tips: black only where the clay stands proud of the cheek surface (quadratic fit of the skin round the tip).  d_lash.py IN OUT"""
import sys, numpy as np; from common import *; from heads import fr; import edge_cut as EC
from scipy.spatial import cKDTree
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16).copy(); rgb=z["frgb"]; prot=z["protect"]; o,M=fr("her")
Q=(V[F].mean(1)-o)@M.T; A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
NQ=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])@M.T
for s in (-1,1):
    x=s*Q[:,0]; near=(x>7.4)&(x<12.2)&(Q[:,2]>-2)&(Q[:,2]<5)&(Q[:,1]<9)&(NQ[:,1]<0)
    w=near&(x>8.1)&(x<10.9)&(Q[:,2]>-.5)&(Q[:,2]<3.3); r=near&(L==0)&~((x<10.4)&(Q[:,2]>-.3)&(Q[:,2]<2.9))
    f=lambda i:np.c_[np.ones(len(i)),x[i],Q[i,2],x[i]**2,Q[i,2]**2,x[i]*Q[i,2]]
    i=np.flatnonzero(r); g=np.ones(len(i),bool)
    for _ in range(6): c=np.linalg.lstsq(f(i[g]),Q[i[g],1],rcond=None)[0]; e=Q[i,1]-f(i)@c; g=np.abs(e)<max(.08,2*np.std(e[g]))
    k=np.flatnonzero(w&(L!=2)); p=f(k)@c-Q[k,1]; print(s,"fit rms",np.std(e[g]).round(3),"proud mm pct",np.percentile(p,[5,25,50,75,95]).round(2))
    d=cKDTree(Q[np.flatnonzero(near&(L==2))]).query(Q[k])[0]; b0=A[k][L[k]==1].sum()
    q=d<2.2; k,p,d=k[q],p[q],d[q]; b0=A[k][L[k]==1].sum()
    L[k]=np.where(((p>.16)&(d<1.15))|((p>.5)&(d<1.6))|((d<.45)&(Q[k,2]>.3)),1,0); print("  black",b0.round(2),"->",A[k][L[k]==1].sum().round(2))
m=lambda C:(lambda q:(np.abs(q[:,0])>7.9)&(np.abs(q[:,0])<11)&(q[:,2]>-.6)&(q[:,2]<3.4)&(q[:,1]<9))((C-o)@M.T)
V,F,L,p=EC.cut_region(V,F,L,m(V[F].mean(1)),sigma=.14,drift=.2,band=.8,crease_deg=181.,valley_k0=0); np.savez(sys.argv[2],v=V,f=F.astype(np.int32),l=L.astype(np.int16),frgb=rgb[p],protect=prot[p])
