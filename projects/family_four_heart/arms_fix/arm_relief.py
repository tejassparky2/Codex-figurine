"""0.15 mm more play in the hollow end of the boy's arm where the print supports touch it (inside, not seen); keeps the wall >= 0.6 mm.  writes ready/w7_arm/boyarm.npz"""
import numpy as np, trimesh, arm_pieces as A
from scipy.spatial import cKDTree
z=np.load(A.O/'boy_arm.npz'); V=z['v'].astype(float); F=z['f'].astype(int); W=A.O.parent/'ready/w7_arm'; hit=np.load(W/'plate_stand_hit.npy'); m=trimesh.Trimesh(V,F,process=False); n=np.array(m.vertex_normals); C=V[F].mean(1)
stub=A.PARTS['boy']; sm=cKDTree(stub[0]); d,i=sm.query(V,workers=-1); fn=np.array(trimesh.Trimesh(*[np.asarray(q) for q in stub[:2]],process=False).vertex_normals); sock=(d<.6)&((n*fn[i]).sum(1)<-.5)
h=C[hit]; h=h[sm.query(h,workers=-1)[0]<.45]; e=cKDTree(h).query(V,workers=-1)[0]; w=np.clip(1-e/1.2,0,1); w=w*w*(3-2*w)*sock
k=np.nonzero(w>.02)[0]; o=V[k]-n[k]*.02; loc,ray,_=m.ray.intersects_location(o,-n[k],multiple_hits=False); th=np.full(len(k),9.); th[ray]=np.linalg.norm(loc-o[ray],axis=1); print('points moved',len(k),'wall behind them mm: min %.2f p5 %.2f median %.2f'%(th.min(),np.percentile(th,5),np.median(th)))
mv=np.zeros(len(V)); mv[k]=np.minimum(.15*w[k],np.clip(th-.6,0,None)); from scipy.sparse import coo_matrix
E=m.edges_unique; S=coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(len(V),)*2).tocsr(); S=S.multiply(1/np.maximum(S.sum(1),1)).tocsr()
for _ in range(6): mv=.5*mv+.5*(S@mv)
dv=cKDTree(A.PARTS['dad'][0]).query(V,workers=-1)[0]; mv*=np.clip((.9-d)/.3,0,1); vis=np.minimum(d,dv)>.9
V2=V-n*mv[:,None]; m2=trimesh.Trimesh(V2,F,process=False); print('moved max %.3f mm, watertight %s, volume %.1f -> %.1f, side that shows moved max %.4f'%(mv.max(),m2.is_watertight,m.volume,m2.volume,mv[vis].max()))
q=len(F); np.savez(W/'boyarm.npz',v=V2.astype('f4'),f=F,l=np.zeros(q,int),cap=np.zeros(q,bool),protect=np.zeros(q,bool))
