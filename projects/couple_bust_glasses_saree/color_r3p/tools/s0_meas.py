import numpy as np, trimesh, scipy.sparse as S
from scipy.sparse.csgraph import connected_components as cc
from scipy.spatial import cKDTree
T=np.load("color_tseg/work/colour.npz"); tc=T["v"][T["f"]].mean(1); tb=T["best"]
y=np.load("color_r3o/parts/bride.npz"); V=y["v"].astype(float);F=y["f"].astype(np.int64);L=y["l"];cap=y["cap"].astype(bool); C=V[F].mean(1)
n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);A=np.linalg.norm(n,axis=1)/2;n/=np.maximum(2*A,1e-12)[:,None]
d,i=cKDTree(tc).query(C,workers=-1); br=(tb[i]==3)&(d<0.5)&~cap
g=np.load("color_r3o/parts/groom.npz"); GV=g["v"].astype(float);GF=g["f"];gl=g["l"];gc=g["cap"].astype(bool); GC=GV[GF].mean(1)
d2,i2=cKDTree(tc).query(GC,workers=-1); ga=np.linalg.norm(np.cross(GV[GF[:,1]]-GV[GF[:,0]],GV[GF[:,2]]-GV[GF[:,0]]),axis=1)/2
print("bride faces on the jacket side mm2",A[br].sum()); 
for k in(4,5,0): q=(tb[i2]==k)&(d2<.5)&~gc&(gl==3); print("groom jacket faces tripo calls",k,ga[q].sum().round(1),GC[q].mean(0).round(0) if q.any() else "")
e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); fi=np.tile(np.arange(len(F)),3); s=np.lexsort((e[:,1],e[:,0])); e=e[s];fi=fi[s]; m=(e[1:]==e[:-1]).all(1); a,b=fi[:-1][m],fi[1:][m]
k=br[a]&br[b]; c=cc(S.coo_matrix((np.ones(k.sum()),(a[k],b[k])),shape=(len(F),)*2),directed=False)[1]; ar=np.bincount(c,A*br)
CT=cKDTree(C[cap])
for u in np.argsort(-ar)[:10]:
    w=(c==u)&br; dd,_=CT.query(C[w]); print(ar[u].round(2),"label",np.bincount(L[w]).argmax(),"box",C[w].min(0).round(1),C[w].max(0).round(1),"dist to glue face p50/p95/max",np.percentile(dd,[50,95,100]).round(2))
np.save("color_r3p/work/br.npy",br)
