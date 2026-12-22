import sys,numpy as np; sys.path.insert(0,'.'); import arm_pieces as A
from scipy.spatial import cKDTree
O='../ready/a1_arm2/'; z=np.load('../ready/w7_arm/boyarm.npz'); V=z['v'].astype(float); F=z['f'].astype(int); M=np.load('../ready/w7_arm/plate_stand_M.npy'); Vs=V@M.T; Vs-=[Vs[:,0].mean()*0,0,Vs[:,2].min()]
o=np.load(O+'one.npz'); Vo=o['v'].astype(float); Fo=o['f'].astype(int); hit=np.load(O+'touch2.npz')['hit']; Vs[:,:2]+=((Vo.min(0)+Vo.max(0))/2-(Vs.min(0)+Vs.max(0))/2)[:2]
d,i=cKDTree(Vs).query(Vo); print('pose match mm max %.3f'%d.max(),len(F),len(Fo)); W=V[i]; t=W[Fo]; C=t.mean(1); n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); a=np.linalg.norm(n,axis=1); n/=a[:,None]+1e-15; a/=2
import trimesh
def gap(q):
    P=A.PARTS[q]; m=trimesh.Trimesh(np.asarray(P[0]),np.asarray(P[1]),process=False); s,_=trimesh.sample.sample_surface(m,3000000,seed=0); return cKDTree(s).query(C,workers=-1)[0]
db=gap('boy'); dd=gap('dad'); g=np.minimum(db,dd); vis=g>.9
for nm,m in (('side that shows',vis),('hidden, facing the boy',~vis&(db<=dd)),('hidden, facing dad',~vis&(dd<db))):
    k=m&hit; q=np.sort(g[k]) if k.any() else np.zeros(1); w=a[k]; print('%-24s total %.1f touched %.1f mm2; gap to the neighbour there: p5 %.2f median %.2f p95 %.2f; under 0.15 mm %.1f mm2, under 0.25 mm %.1f mm2'%(nm,a[m].sum(),a[k].sum(),*np.percentile(q,[5,50,95]),a[k&(g<.15)].sum(),a[k&(g<.25)].sum()))
print('visible touched centre(s)',C[vis&hit].mean(0).round(1)); np.savez(O+'fit.npz',g=g,vis=vis,C=C,i=i)
