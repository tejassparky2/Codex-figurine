import sys,numpy as np
from scipy.spatial import cKDTree
import trimesh
t=sys.argv[1]
for n in('saint','pot'):
    a=np.load(f'../tseg2/f_{n}.npz');b=np.load(f'{t}_{n}.npz');va,fa=a['v'].astype(float),a['f'];o=~a['cap'].astype(bool);T=va[fa[o]];c=T.mean(1);N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);A=np.linalg.norm(N,axis=1)/2;N/=2*A[:,None]+1e-30
    fb=b['f'];ob=~b['cap'].astype(bool);mb=trimesh.Trimesh(b['v'].astype(float),fb[ob],process=False)
    near=cKDTree(b['v'][fb[ob]].mean(1)).query(c)[0]>1e-3; i=np.flatnonzero(near); d=trimesh.proximity.closest_point(mb,c[i])[1]; m=i[d>.02]
    print(n,'lost outer mm2',round(A[m].sum(),1),'facing front (ny<-.3)',round(A[m][N[m,1]<-.3].sum(),2),'max dist',d.max().round(3))
    if len(m):
        # distance of lost faces to nearest seam = thin back edges
        for ax in(0,2): print('  hist',['x','y','z'][ax],np.histogram(c[m,ax],8,weights=A[m])[0].round(1),np.histogram(c[m,ax],8)[1].round(0))
        print('  by normal: back',round(A[m][N[m,1]>.3].sum(),1),'side',round(A[m][abs(N[m,1])<=.3].sum(),1)); np.save(f'lost_{n}.npy',np.c_[c[m],N[m],A[m]])
