import numpy as np, sys
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def comps(path, pid, box=None):
    z=np.load(path); V=z['v'].astype(np.float64); F=z['f']; L=z['l']; per=z['person']
    E=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1); fid=np.tile(np.arange(len(F)),3)
    key=E[:,0].astype(np.int64)*len(V)+E[:,1]; o_=np.argsort(key); k=key[o_]; same=np.flatnonzero(k[1:]==k[:-1])
    a=fid[o_][same]; b=fid[o_][same+1]
    m=(L[a]==L[b])&(per[a]==per[b])
    G=coo_matrix((np.ones(m.sum()),(a[m],b[m])),shape=(len(F),len(F)))
    nc,cc=connected_components(G,directed=False)
    ar=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
    A=np.bincount(cc,ar,nc); lab=np.zeros(nc,int); lab[cc]=L; pp=np.zeros(nc,int); pp[cc]=per
    c=V[F].mean(1); C=np.zeros((nc,3)); 
    for d in range(3): C[:,d]=np.bincount(cc,c[:,d]*ar,nc)/np.maximum(A,1e-12)
    sel=(pp==pid)&(A<0.2)
    if box is not None: sel&=(C[:,2]>box)
    return [(int(lab[i]),round(float(A[i]),4),C[i].round(2).tolist()) for i in np.flatnonzero(sel)]
pid=int(sys.argv[1]); zmin=float(sys.argv[2])
A=comps(sys.argv[3],pid,zmin); B=comps(sys.argv[4],pid,zmin)
pa=np.array([x[2] for x in A]) if A else np.zeros((0,3))
new=[x for x in B if len(pa)==0 or np.min(np.linalg.norm(pa-np.array(x[2]),axis=1))>0.3]
print('small comps', len(A), '->', len(B), 'new:', new[:20])
