"""flatten_loose.py IN OUT : sculpted beard hairs left outside the black edge (skin-coloured ridges at both beard ends) are smoothed into the cheek; only skin vertices move, black ones stay"""
import sys, numpy as np; from pathlib import Path; R=Path(__file__).resolve().parents[4]; sys.path[:0]=[str(R/'scripts')]
import npz_store; from scipy import sparse; from scipy.spatial import cKDTree
z=dict(np.load(sys.argv[1])); V,F,L=z['v'].astype(float),z['f'].astype(np.int64),z['l'].astype(int); C=V[F].mean(1)
beard=F[(L==1)&(C[:,2]>84)&(C[:,2]<107)&(C[:,1]<12)&(np.abs(C[:,0])>9)&(np.abs(C[:,0])<24)]; T=cKDTree(V[np.unique(beard)]); blk=np.zeros(len(V),bool); blk[F[L!=0].ravel()]=True
c=(~blk)&(V[:,2]>97)&(V[:,2]<110)&(np.abs(V[:,0])>12)&(V[:,1]<16); k=np.flatnonzero(c); k=k[T.query(V[k],distance_upper_bound=2.6)[0]<2.6]; m=np.zeros(len(V),bool); m[k]=True
e=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]); e=e[m[e].any(1)]; W=sparse.coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(len(V),)*2).tocsr(); W.data[:]=1; d=np.asarray(W.sum(1)).ravel(); X=V.copy(); r=np.flatnonzero(m); Wr=sparse.diags(1/d[r])@W[r]
for i in range(400): X[r]=.3*X[r]+.7*(Wr@X)
print('vertices',len(r),'moved mm p50/p99/max',np.round(np.percentile(np.linalg.norm(X-V,axis=1)[r],[50,99,100]),3)); z['v']=X.astype(np.float32); np.savez(sys.argv[2],**z)
