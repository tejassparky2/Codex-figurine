"""b2_patch.py PART.npz : the last saree-coloured spot on the smooth forearm beside the elbow-side bangle -> skin (purple joined to skin over smooth clay, small)."""
import sys, numpy as np, scipy.sparse as S
from scipy.sparse.csgraph import connected_components as cc
p=sys.argv[1]; z=dict(np.load(p)); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(int).copy(); g=z["brush_gold"].astype(bool); G=np.where(g,6,L); C=V[F].mean(1); r=np.load("color_r3o/work/rings.npz")["ring"]
n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); A=np.linalg.norm(n,axis=1)/2; n/=np.maximum(2*A,1e-12)[:,None]
e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); fi=np.tile(np.arange(len(F)),3); s=np.lexsort((e[:,1],e[:,0])); e=e[s]; fi=fi[s]; m=(e[1:]==e[:-1]).all(1); a,b=fi[:-1][m],fi[1:][m]
box=(C[:,0]>-8)&(C[:,0]<8)&(C[:,1]<-12)&(C[:,2]<20)&(G==4); k=box[a]&box[b]; q=cc(S.coo_matrix((np.ones(k.sum()),(a[k],b[k])),shape=(len(F),)*2),directed=False)[1]
for u in np.unique(q[box]):
    w=q==u; ar=A[w].sum()
    if ar<0.2: continue
    t=(w[a]&(G[b]==0))|(w[b]&(G[a]==0)); al=(n[a[t]]*n[b[t]]).sum(1); print(u,"area",ar.round(2),C[w].mean(0).round(1),"rings",np.unique(r[w],return_counts=True),"skin contact edges",t.sum(),"smooth share",(al>0.9).mean().round(2) if t.sum() else None)
    if ar<80 and t.sum()>20 and (r[w]==9).mean()>0.5: L[w]=0; print("   -> skin")
z["l"]=L.astype(z["l"].dtype); np.savez(p,**z)
