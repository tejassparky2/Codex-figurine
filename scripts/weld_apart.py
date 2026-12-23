"""weld_apart.py IN.npz OUT.npz : points the slicer would melt into one (finer triangles + cuts) are moved 1-2 thousandths of a mm towards their own neighbours until the slicer keeps every one apart (own frame AND on the plate).
Paint unchanged, clay moves < 0.02 mm. Then scripts/weld_safe.py has nothing left to refuse. (2026-12-23)"""
import sys, numpy as np; from pathlib import Path; sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path(__file__).resolve().parents[1])]; import meshops, weld_safe as WS; from scipy.sparse import coo_matrix
z=dict(np.load(sys.argv[1])); V,F=z['v'].astype(float),z['f'].astype(np.int64); V0=V.copy(); n=len(V); bed=float(sys.argv[3]) if len(sys.argv)>3 else 270.
e=np.unique(np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1),axis=0); A=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)).tocsr(); rng=np.random.default_rng(0)
for k in range(60):
    q=[]
    for pts in WS._frames(V,bed):
        ids,_=meshops.slicer_weld(pts,F); c=np.bincount(ids); q.append(np.flatnonzero(c[ids]>1))
    q=np.unique(np.concatenate(q))
    if k%10==0: print('round',k,'melting points',len(q))
    if not len(q): break
    B=A[q]; w=1/(1e-6+np.zeros(1)); a=np.array([V[A.indices[A.indptr[i]:A.indptr[i+1]]][np.argmax(np.linalg.norm(V[A.indices[A.indptr[i]:A.indptr[i+1]]]-V[i],axis=1))] for i in q]) if k%2 else np.asarray(B@V)/np.asarray(B.sum(1))
    d=a-V[q]; l=np.linalg.norm(d,axis=1)+1e-12; V[q]+=d/l[:,None]*np.minimum(l*.3,.0008+.0008*rng.random(len(q)))[:,None]
print('rounds',k,'left',len(q),'largest move mm',np.linalg.norm(V-V0,axis=1).max().round(4)); z['v']=V; np.savez(sys.argv[2],**z)
