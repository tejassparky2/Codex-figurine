"""gel_room.py mom5.npz mom6.npz : room for super glue gel on mom's own glue faces (she is the part still to print): >= .16 mm everywhere, about .28 where the printed girl / dad have support marks; the visible seam edge stays as it is"""
import sys,numpy as np,trimesh,arm_pieces as A
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
z=np.load(sys.argv[1]); V=z['v'].astype(float); F=z['f'].astype(np.int64); m=trimesh.Trimesh(V,F,process=False); n=np.array(m.vertex_normals); mv=np.zeros(len(V)); J=np.zeros(len(V),bool); W=np.zeros(len(V)); Dm=np.full(len(V),9.)
hand=(V[:,0]<1.5)&(V[:,1]>11.5)
for who in ('dad','girl'):
    Q,q=A.PARTS[who][:2]; T=Q[q]; N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); a=np.linalg.norm(N,axis=1); N/=a[:,None]+1e-15; k=np.repeat(np.arange(len(q)),np.maximum(1,np.ceil(a/2/.03)).astype(int)); r=np.random.default_rng(0); u=r.random((len(k),2)); s=u.sum(1)>1; u[s]=1-u[s]; P=T[k,0]+u[:,:1]*(T[k,1]-T[k,0])+u[:,1:]*(T[k,2]-T[k,0])
    d,i=cKDTree(P).query(V,workers=-1,distance_upper_bound=.9); ok=np.isfinite(d); ok[ok]=(n[ok]*N[k[i[ok]]]).sum(1)<-.5; J|=ok; h=np.load(A.J/f'hit_{who}.npy'); C=T[h].mean(1); e=np.full(len(V),9.); e[ok]=cKDTree(C).query(V[ok],workers=-1)[0]; w=np.clip(1.6-e,0,1); w=w*w*(3-2*w); need=np.where(ok,np.maximum((.16-d),(.28-d)*w),0); mv=np.maximum(mv,np.clip(np.nan_to_num(need,posinf=0,neginf=0),0,.16))
edge=np.full(len(V),0.); edge[J]=cKDTree(V[~J]).query(V[J],workers=-1)[0]; mv*=np.clip((edge-.4)/.8,0,1); mv[hand]=0
E=m.edges_unique; S=coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(len(V),)*2).tocsr(); S=S.multiply(1/np.maximum(S.sum(1),1)).tocsr()
for _ in range(5): mv=.5*mv+.5*(S@mv)
mv[~J]=0; V2=V-n*mv[:,None]; m2=trimesh.Trimesh(V2,F,process=False); fa=m.area_faces; print('moved mm2 %.1f, max %.3f mm, watertight %s, volume %.1f -> %.1f'%(fa[(mv[F]>.02).any(1)].sum(),mv.max(),m2.is_watertight,m.volume,m2.volume))
o={k:z[k] for k in z.files}; o['v']=V2.astype('f4'); np.savez(sys.argv[2],**o)
