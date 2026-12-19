"""islands.py IN OUT [min_mm2=1.2]: same-colour face islands smaller than min (not protected) take their neighbours' majority colour."""
import sys,numpy as np; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
z=np.load(sys.argv[1]); D={k:z[k] for k in z.files}; V=D["v"].astype(float); F=D["f"].astype(np.int64); L=D["l"].astype(np.int16); prot=D["protect"].astype(bool)
mn=float(sys.argv[3]) if len(sys.argv)>3 else 1.2; A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
E=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); fi=np.tile(np.arange(len(F)),3); o=np.lexsort(E.T[::-1]); E=E[o]; fi=fi[o]
s=(E[1:]==E[:-1]).all(1); a,b=fi[:-1][s],fi[1:][s]
for it in range(3):
    m=L[a]==L[b]; n,c=connected_components(coo_matrix((np.ones(m.sum()),(a[m],b[m])),shape=(len(F),)*2),directed=False); ar=np.bincount(c,A)
    small=(ar[c]<mn)&~prot
    if not small.any(): break
    nb=np.r_[a,b]; ot=np.r_[b,a]; k=small[nb]&~small[ot]&(L[nb]!=L[ot]); votes=coo_matrix((A[ot[k]],(c[nb[k]],L[ot[k]])),shape=(n,16)).toarray()
    has=votes.sum(1)>0; newc=votes.argmax(1); fix=small&has[c]; print("iter",it,"islands faces",fix.sum(),"mm2",A[fix].sum().round(2)); L[fix]=newc[c[fix]]
D["l"]=L; np.savez(sys.argv[2],**D)
