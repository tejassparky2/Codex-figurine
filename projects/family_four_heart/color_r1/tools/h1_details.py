"""after f3: gold hoops -> beige (bag colour), crumbs on the heads, small islands everywhere.  h1_details.py IN OUT"""
import sys, numpy as np; from common import *
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16).copy(); prot=z["protect"].copy(); C=V[F].mean(1)
A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
fa=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]); fa.sort(1); ix=np.tile(np.arange(len(F)),3); k=fa[:,0]*len(V)+fa[:,1]; o=np.argsort(k,kind="stable"); s=k[o]; e=np.where(s[1:]==s[:-1])[0]; a,b=ix[o][e],ix[o][e+1]; ln=np.linalg.norm(V[fa[o][e][:,0]]-V[fa[o][e][:,1]],axis=1)
w=(L==3)&(C[:,0]>5.6)&(C[:,0]<8)&(C[:,2]>87.4)&(C[:,2]<89.4); print('sleeve fleck on the shoulder -> skin',A[w].sum().round(2)); L[w]=0
# hoops: thin clay (ray thickness) in a box round each earring
from qa_az import render as RD
E=RD.EmbreeIds(V,F); nv=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); nv/=np.maximum(np.linalg.norm(nv,axis=1,keepdims=True),1e-12)
for c,rr in (((28.7,103.9),1.75),((4.6,105.6),1.75)):
    i=np.flatnonzero((np.hypot(C[:,0]-c[0],C[:,2]-c[1])<rr)&np.isin(L,[0,1,7])); _,t=E.cast(C[i]-nv[i]*.01,-nv[i]); t=np.where(np.isfinite(t)&(t>0),t,9.); w=i[(t<.85)]
    f=F[w]; n,cc=connected_components(coo_matrix((np.ones(len(w)*2),(np.r_[f[:,0],f[:,1]],np.r_[f[:,1],f[:,2]])),shape=(len(V),)*2),directed=False); ar=np.bincount(cc[f[:,0]],A[w],minlength=n); w=w[cc[f[:,0]]==ar.argmax()]; print("hoop mm2",A[w].sum().round(2),"y",C[w,1].min().round(1),C[w,1].max().round(1),"t med",np.median(t).round(2)); L[w]=7; prot[w]=True
eye=np.zeros(len(F),bool)
S=np.load(W+"f2_shapes.npz")
from scipy import ndimage as ndi
for n,c in HD.items():
    q=ndi.map_coordinates(S[n+"_O"],[(13-(C[:,2]-c[2]))*50-.5,(C[:,0]-c[0]+13)*50-.5],order=1,cval=-9); eye|=(q>-.05)&(C[:,1]<c[1]+8)
for it in range(8):
    m=L[a]==L[b]; n,cc=connected_components(coo_matrix((np.ones(m.sum()),(a[m],b[m])),shape=(len(F),)*2),directed=False); ar=np.bincount(cc,A); sm=(ar[cc]<np.where(C[:,2]>60,.9,1.2))&~(eye&(ar[cc]>.15))
    if not sm.any(): break
    q=(L[a]!=L[b]); B=np.zeros((n,len(N))); np.add.at(B,(cc[a[q]],L[b[q]]),ln[q]); np.add.at(B,(cc[b[q]],L[a[q]]),ln[q]); print("islands",int((ar<.9).sum()),A[sm].sum().round(2)); L[sm]=B.argmax(1)[cc][sm]
np.savez(sys.argv[2],v=V,f=F.astype(np.int32),l=L,frgb=z["frgb"],protect=prot,parent=np.arange(len(F)))
