import sys, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
sys.path.insert(0,'color_r1e'); import r1e, rv, ffcam
z=r1e.load(sys.argv[1],'groom'); V=z['V'];F=z['f'].astype(np.int64);L=z['l'].astype(np.int64)
fr=np.load(sys.argv[2]); pr=np.load(sys.argv[3])
o,eu,ev,en,_=r1e.frame('groom'); C=V[F].mean(1); q=C-o; A=r1e.areas(V,F)
win=(np.abs(q@eu)<14)&(np.abs(q@ev)<8)&(q@en>-16)
cand=win&(L==1)&~fr&~pr
idx=np.flatnonzero(cand); sub=F[idx]
M=coo_matrix((np.ones(3*len(idx)),(np.tile(np.arange(len(idx)),3),np.r_[sub[:,0],sub[:,1],sub[:,2]])),shape=(len(idx),len(V))).tocsr()
n,comp=connected_components(M@M.T,directed=False); ca=np.bincount(comp,A[idx],n)
vfr=np.zeros(len(V),bool); vfr[F[fr].ravel()]=True
touch=np.zeros(n,bool); touch[comp[vfr[sub].any(1)]]=True
print('components',n,'touching frame',touch.sum(),'areas touching (top)',np.round(np.sort(ca[touch])[::-1][:15],3), 'total small touching', round(ca[touch&(ca<2)].sum(),3))
small=touch&(ca<2.0)
m=np.zeros(len(F),bool); m[idx[small[comp]]]=True
np.save(sys.argv[4],m)
L2=L.copy(); L2[fr&(L==1)]=7; L2[m]=8; L2[cand&~m]=10
lk=rv.Look(V,F,L2)
t=[]
for y in (0,35,-35,60,-60):
    c=ffcam.cam(o,eu,ev,en,(0,-0.5),9,700,yaw=y,fov_deg=4); t.append(rv.label(ffcam.shot(lk,c),f'y{y}'))
for e in (35,-35):
    c=ffcam.cam(o,eu,ev,en,(0,-0.5),9,700,elev=e,fov_deg=4); t.append(rv.label(ffcam.shot(lk,c),f'e{e}'))
rv.grid(t,4).save(sys.argv[5])
