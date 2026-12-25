"""nose.py IN.npz OUT.npz : black on the underside of the nose and on the nostril floor -> skin, up to the fold where the moustache starts (coder man v7 -> v8)."""
import sys,numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
z=np.load(sys.argv[1]); V,F,L=z['v'].astype(float),z['f'].astype(np.int64),z['l'].astype(int).copy(); SK,BK=2,4
C=V[F].mean(1); box=np.flatnonzero((abs(C[:,0]-.5)<9)&(C[:,1]<-6)&(C[:,2]>101)&(C[:,2]<109.5)); f=F[box]; c=C[box]; l=L[box]
cr=np.cross(V[f[:,1]]-V[f[:,0]],V[f[:,2]]-V[f[:,0]]); ar=np.linalg.norm(cr,axis=1); n=cr/np.maximum(ar,1e-12)[:,None]; ar/=2
e=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],1); k=e[:,0]*len(V)+e[:,1]; o=np.argsort(k,kind='stable'); t=np.tile(np.arange(len(f)),3)[o]; q=np.flatnonzero(k[o][1:]==k[o][:-1]); A,B=t[q],t[q+1]
# smoothed normals: area weighted over the neighbours, 6 rounds (strand noise out, the fold stays)
G=coo_matrix((np.ones(2*len(A)),(np.r_[A,B],np.r_[B,A])),shape=(len(f),)*2).tocsr(); m=n*ar[:,None]
for _ in range(6): m=m+G@m; m/=np.maximum(np.linalg.norm(m,axis=1),1e-12)[:,None]/ar[:,None]
s=m/np.maximum(np.linalg.norm(m,axis=1),1e-12)[:,None]
NZ=float(sys.argv[3]) if len(sys.argv)>3 else -.25
under=(s[:,2]<NZ)&(c[:,2]>103.2)&~((abs(c[:,0]-.2)<3)&(c[:,2]<float(sys.argv[5] if len(sys.argv)>5 else 105.45)))
from scipy.sparse.csgraph import connected_components as CC
from scipy.spatial import cKDTree
sk=(l==SK)&under; e2=sk[A]&sk[B]; nc,lab=CC(coo_matrix((np.ones(e2.sum()),(A[e2],B[e2])),shape=(len(f),)*2),directed=False); lab=np.where(sk,lab,-1)
w=np.bincount(lab[sk],ar[sk],nc); zc=np.bincount(lab[sk],(ar*c[:,2])[sk],nc)/np.maximum(w,1e-9); yc=np.bincount(lab[sk],(ar*c[:,1])[sk],nc)/np.maximum(w,1e-9)
top=np.argsort(-w)[:5]; print('skin undersides',[(round(float(w[i]),1),round(float(zc[i]),1),round(float(yc[i]),1)) for i in top]); seed=[i for i in top if zc[i]>105.5 and w[i]>5]; new=np.isin(lab,seed); T0=cKDTree(c[new])
near=T0.query(c)[0]<float(sys.argv[4] if len(sys.argv)>4 else 1.6)
while True:
    g=np.zeros(len(f),bool); g[B[new[A]]]=True; g[A[new[B]]]=True; g&=~new&(l==BK)&under&near
    if not g.any(): break
    new|=g
ch=new&(l==BK); print('black -> skin',int(ch.sum()),'faces',round(float(ar[ch].sum()),2),'mm2, box',c[ch].min(0).round(1),c[ch].max(0).round(1)); L[box[ch]]=SK
np.savez(sys.argv[2],v=z['v'],f=z['f'],l=L.astype(np.int16))
