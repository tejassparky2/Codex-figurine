"""chest_smooth.py IN OUT : contact mark of the removed straight index finger on the chest -> smooth skin (biharmonic fill on that spot only)."""
import sys, numpy as np, scipy.sparse as S, scipy.sparse.linalg as SL, trimesh
from scipy.sparse.csgraph import connected_components
z=np.load(sys.argv[1]); V,F,L=z["v"].astype(float),z["f"],z["l"]; f=-11.66+0.43*(V[:,2]-86.5); r=np.maximum.reduce([np.abs(V[:,0]+10.1)/2.25,np.abs(V[:,2]-87.1)/2.5]); d=np.abs(V[:,1]-f)
sel=(r<1)&(d<0.6); e=np.unique(np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1),axis=0); k=sel[e].all(1); n,c=connected_components(S.coo_matrix((np.ones(k.sum()),(e[k,0],e[k,1])),shape=(len(V),)*2),directed=False); u,ct=np.unique(c[sel],return_counts=True); sel&=c==u[ct.argmax()]; print("verts",sel.sum(),"components",sorted(ct)[::-1][:4])
W=S.coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(len(V),)*2).tocsr(); ring=sel.copy()
for _ in range(3): ring|=np.asarray(W@ring.astype(float)).ravel()>0
R=np.flatnonzero(ring); w=1/np.maximum(np.linalg.norm(V[e[:,0]]-V[e[:,1]],axis=1),0.02); A=S.coo_matrix((np.r_[w,w],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(len(V),)*2).tocsr()[R][:,R]; Lp=S.diags(np.asarray(A.sum(1)).ravel())-A; Q=(Lp@Lp).tocsr(); a=np.flatnonzero(sel[R]); b=np.flatnonzero(~sel[R]); X=SL.spsolve(Q[a][:,a].tocsc(),-(Q[a][:,b]@V[R[b]])); mv=np.linalg.norm(X-V[R[a]],axis=1); V2=V.copy(); V2[R[a]]=X; print("moved mm p50/p95/max",np.percentile(mv,(50,95,100)).round(3))
np.savez(sys.argv[2],**{q:(V2 if q=="v" else z[q]) for q in z.files}); t=trimesh.Trimesh(V2,F,process=False); print(t.is_watertight,t.body_count)
