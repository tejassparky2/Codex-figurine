"""seat.py [PLAY=0.1] [NAME] (NAME = f_NAME.npz + seat_NAME.json of size_options.py) : the man at the size of car.py's SC with his seat cut to the shape of the bonnet (car/w/c_*.npz), colours kept -> color_r1/work/man_seat.npz, own coordinates (soles on z = 0)."""
import sys,numpy as np,manifold3d as mf,time; sys.path.insert(0,'scripts'); import npz_store
J='projects/man_on_white_suv/'; K=0.8333/(150/180.); t0=time.time(); play=float(sys.argv[1]) if len(sys.argv)>1 else .1; NM='_'+sys.argv[2] if len(sys.argv)>2 else ''
z=np.load(J+('color_r1/work/f%s.npz'%(NM or '2'))); v=z['v'].astype(np.float64)*K; f=z['f']; import json; Q=json.load(open(J+'seat%s.json'%NM)); T=np.array([0,Q['ty'],Q['tz']])*K
def M(v,f,ids=None): return mf.Manifold(mf.Mesh(v.astype(np.float32),f.astype(np.uint32),face_id=ids) if ids is not None else mf.Mesh(v.astype(np.float32),f.astype(np.uint32)))
m=M(v,f,np.arange(len(f),dtype=np.uint32)); print('man',m.status(),'%.1f cm3'%(m.volume()/1000)); oid=m.original_id() if hasattr(m,'original_id') else None
car=[]
for n in ('white','black','silver','orange'): c=np.load(J+f'car/w/c_{n}.npz'); q=M(c['v']-T,c['f']); car.append(q^mf.Manifold.cube((80,60,200)).translate((-40,-30,-60)))
C=mf.Manifold.batch_boolean(car,mf.OpType.Add); C=mf.Manifold.batch_boolean([C.translate(d) for d in [(0,0,0),(0,0,play),(0,-play,0),(play,0,0),(-play,0,0),(0,-.7*play,.7*play),(0,0,-play),(0,-play,-play)]+[(x,.643*q-.643*play,-.766*q+.766*play) for q in (.25,.5,1,1.5,2.5,4,6) for x in (0,play,-play)]],mf.OpType.Add); o=m-C      # + free on the whole way in, from the front top (40 deg)
parts=sorted(o.decompose(),key=lambda q:-q.volume()); o=parts[0]; print('cut away %.2f cm3, loose crumbs %d (%.2f mm3)'%((m.volume()-o.volume())/1000,len(parts)-1,sum(q.volume() for q in parts[1:])))
u=o.to_mesh(); V=np.asarray(u.vert_properties)[:,:3].astype(np.float64); F=np.asarray(u.tri_verts).astype(np.int64); fid=np.asarray(u.face_id); ri=np.asarray(u.run_index)//3; ro=np.asarray(u.run_original_id); mine=np.zeros(len(F),bool); r0=ro[0]
src=m.to_mesh(); r0=np.asarray(src.run_original_id)[0]
for a,b,k in zip(ri[:-1],ri[1:],ro): mine[a:b]=(k==r0)
L=np.where(mine,z['l'][np.minimum(fid,len(f)-1)],3); t=V[F]; L=np.where((~mine)&(t.mean(1)[:,2]<6),2,L); ar=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2; print('seat surface %.0f mm2'%ar[~mine].sum(),'| colours next to the car:',{k:round(float(ar[(~mine)&(L==k)].sum())) for k in np.unique(L[~mine])})
c=t.mean(1)[~mine]; print('seat z %.1f-%.1f y %.1f-%.1f, height of the man %.1f'%(c[:,2].min(),c[:,2].max(),c[:,1].min(),c[:,1].max(),V[:,2].max()),'%.0f s'%(time.time()-t0)); np.savez(J+'color_r1/work/man_seat%s.npz'%NM,v=V,f=F,l=L)
