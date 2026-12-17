"""skin left on his jacket where her hand was: brown (3).  Skin islands below the neck that are not part of his own hand/neck."""
import numpy as np, sys; from scipy import sparse; from scipy.sparse.csgraph import connected_components as cc
z=dict(np.load(sys.argv[1])); v,f,l=z["v"],z["f"],z["l"].copy(); c=v[f].mean(1); A=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2
def isl(k):
    I=np.flatnonzero(k); m=len(I); M=sparse.coo_matrix((np.ones(3*m),(np.repeat(np.arange(m),3),f[I].ravel())),shape=(m,len(v))).tocsr(); q=cc(M@M.T)[1]; return I,q
I,q=isl((l==0)&(c[:,2]<78))
for j in np.argsort(-np.bincount(q,A[I])):
    w=I[q==j]; a=A[w].sum()
    if a<.02: continue
    hand=len(sys.argv)>3 and a>float(sys.argv[3]); print(round(a,2),c[w].mean(0).round(1),c[w].min(0).round(1),c[w].max(0).round(1),"cap",round(z["cap"][w].mean(),2),"KEEP" if hand else "-> brown")
    if not hand: l[w]=3
z["l"]=l; np.savez(sys.argv[2],**z)
