"""Tripo gave the raised hand 6 digits: remove the hidden 2nd thumb (back of the palm).  Same triangles: the digit above a cut plane is pulled
flat (uniform-weight harmonic membrane on its rim, no folds), then the rim is blended.  a0_thumb.py IN.npz OUT.npz"""
import sys,numpy as np; from scipy.sparse import coo_matrix,diags,identity; from scipy.sparse.linalg import spsolve; from scipy.sparse.csgraph import connected_components,dijkstra
z=np.load(sys.argv[1]); D={k:z[k] for k in z.files}; v=D["v"].astype(float); f=D["f"].astype(np.int64); n=len(v); print(z.files)
e=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1),axis=0)
A=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr()
P0=np.array([5.5,7.3,125.3]); P1=np.array([5.5,14.4,119.6]); d=P1-P0; N=np.array([0,-d[2],d[1]]); N/=np.linalg.norm(N)      # plane contains x, web -> heel side
h=(v-P0)@N; near=(h>0)&(abs(v[:,0]-5.5)<9)&(v[:,1]>6.4)&(v[:,2]>117)&(v[:,2]<137)
tip=np.argmin(np.linalg.norm(v-[5.5,10.9,134.7],axis=1)+1e3*~near); ix=np.where(near)[0]; nc,cc=connected_components(A[ix][:,ix],directed=False); R=ix[cc==cc[np.searchsorted(ix,tip)]]
print("tip",v[tip].round(1),"digit vertices",len(R),"box",v[R].min(0).round(1),v[R].max(0).round(1))
def lap(R,v,bi=False):
    W=diags(1/np.asarray(A.sum(1)).ravel())@A; L=(identity(n)-W).tocsr(); M=(L@L) if bi else L; inR=np.zeros(n,bool); inR[R]=1; O=np.where(~inR)[0]; B=M[R]; x=v.copy(); x[R]=spsolve(B[:,R].tocsc(),-(B[:,O]@v[O])); return x
new=lap(R,v)
# blend by distance in mm (not mesh rings: ragged), cuff and finger frozen
from scipy.spatial import cKDTree
inR=np.zeros(n,bool); inR[R]=1; ss=lambda a:np.clip(a,0,1)**2*(3-2*np.clip(a,0,1)); near2=np.where((np.abs(v-[5,8,125]).max(1)<14))[0]; dd=np.full(n,99.); dd[near2]=cKDTree(v[R]).query(v[near2])[0]; dd[R]=0
blk=near2[(D["rgb"][near2].max(1)<45)&(v[near2,2]<121)&(v[near2,1]>-6)]; print("cuff vertices",len(blk)); db=np.full(n,99.); db[near2]=cKDTree(v[blk]).query(v[near2])[0]
w=ss(1-dd/5.5)*ss((db-.25)/1.6); w[~inR]*=ss(1-(v[~inR,2]-126.5)/3); band=w>0; bi=np.where(band)[0]; deg=np.asarray(A.sum(1)).ravel(); Ab=A[bi]; x=new.copy(); wb=w[bi][:,None]
for _ in range(700): x[bi]+=wb*.6*((Ab@x)/deg[bi][:,None]-x[bi])
fn=lambda x:np.cross(x[f[:,1]]-x[f[:,0]],x[f[:,2]]-x[f[:,0]]); k=band[f].any(1); q=fn(x)[k]; print("moved",int(band.sum()),"zero faces",int((np.linalg.norm(q,axis=1)<1e-12).sum()),"max move",np.linalg.norm(x-v,axis=1).max().round(2))
D["v"]=x.astype(D["v"].dtype); np.savez(sys.argv[2],**D)
