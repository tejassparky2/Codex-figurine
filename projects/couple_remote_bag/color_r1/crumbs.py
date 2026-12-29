"""crumbs.py IN OUT : colour patches under 0.1 mm2 (left by the eye cuts) take the colour round them; the list of the real patches is printed."""
import sys; sys.path[:0]=['scripts']
import numpy as np, npz_store, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
z=dict(np.load(sys.argv[1])); v,f,l=z['v'].astype(float),z['f'].astype(np.int64),z['l'].astype(int); n=len(f); e=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],1); fi=np.tile(np.arange(n),3); k=e[:,0]*len(v)+e[:,1]; o=np.argsort(k,kind='stable'); a,b=fi[o[0::2]],fi[o[1::2]]; el=np.linalg.norm(v[e[o[0::2],0]]-v[e[o[0::2],1]],axis=1); A=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2; start=l.copy()
for r in range(12):
    s=l[a]==l[b]; N,c=connected_components(sp.coo_matrix((np.ones(s.sum()),(a[s],b[s])),(n,n)),False); S=np.bincount(c,A); small=S<.1
    if not small.any(): break
    w=np.zeros((N,5)); d=~s; np.add.at(w,(c[a[d]],l[b[d]]),el[d]); np.add.at(w,(c[b[d]],l[a[d]]),el[d]); m=small[c]; l[m]=w.argmax(1)[c[m]]
print(r,'rounds,',(l!=start).sum(),'faces,',round(A[l!=start].sum(),2),'mm2 changed ->',N,'patches, smallest',np.round(np.sort(S)[:6],2)); z['l']=l.astype(z['l'].dtype); np.savez(sys.argv[2],**z)
