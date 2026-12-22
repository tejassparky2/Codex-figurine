"""glue_pockets.py IN.npz OUT.npz PARTNER[,PARTNER] [--near .4] [--step 2.6] [--depth .3] [--keep-out x0,x1,y0,y1,z0,z1]: small round pockets for super glue gel in the hidden glue faces (owner 2026-12-22: "Let it have few space to hit glues strong thin parts struggles i think")
A pocket sits only where the partner is close, >= EDGE mm from anything visible and where >= THICK mm of plastic is left behind it.  The thin gap around the pockets sets fast, the gel in them keys both parts together."""
import argparse,numpy as np,trimesh,manifold3d as m3,arm_pieces as A
from scipy.spatial import cKDTree
p=argparse.ArgumentParser(); p.add_argument('src');p.add_argument('out');p.add_argument('partner');p.add_argument('--near',type=float,default=.4);p.add_argument('--step',type=float,default=2.6);p.add_argument('--depth',type=float,default=.3); p.add_argument('--keep-out',action='append',default=[],help='x0,x1,y0,y1,z0,z1: no pocket here (the thinnest cut of a limb)');p.add_argument('--edge',type=float,default=1.3);p.add_argument('--thick',type=float,default=1.5);p.add_argument('--wide-step',type=float,default=5.);a=p.parse_args()
z=np.load(a.src); V=z['v'].astype(float); F=z['f'].astype(np.int64); L=z['l']; m=trimesh.Trimesh(V,F,process=False); C=m.triangles_center; n=np.array(m.face_normals); near=np.zeros(len(F),bool); far=np.ones(len(F),bool); who=np.full(len(F),-1)
for k,w in enumerate(a.partner.split(',')):
    Q,q=A.PARTS[w][:2]; T=Q[q]; N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); ar=np.linalg.norm(N,axis=1); N/=ar[:,None]+1e-15; r=np.random.default_rng(0); j=np.repeat(np.arange(len(q)),np.maximum(1,np.ceil(ar/2/.03)).astype(int)); u=r.random((len(j),2)); s=u.sum(1)>1; u[s]=1-u[s]; P=T[j,0]+u[:,:1]*(T[j,1]-T[j,0])+u[:,1:]*(T[j,2]-T[j,0])
    d,i=cKDTree(P).query(C,workers=-1,distance_upper_bound=1.); ok=np.isfinite(d); f=np.zeros(len(F),bool); f[ok]=(n[ok]*N[j[i[ok]]]).sum(1)<-.5; x=f&(np.nan_to_num(d,posinf=9)<a.near); near|=x; who[x&(who<0)]=k; far&=~(f&(np.nan_to_num(d,posinf=9)<.9))
e=cKDTree(C[far]).query(C,workers=-1)[0]; c=np.nonzero(near&(e>a.edge))[0]; o=C[c]-n[c]*.03; loc,ray,_=m.ray.intersects_location(o,-n[c],multiple_hits=False); th=np.full(len(c),99.); th[ray]=np.linalg.norm(loc-o[ray],axis=1); c=c[th>a.thick+a.depth]; print('places possible %.0f mm2 of %.0f mm2 glue face'%(m.area_faces[c].sum(),m.area_faces[near].sum()))
hand=(C[:,0]<1.5)&(C[:,1]>11.5)
for b in a.keep_out:
    b=np.array([float(t) for t in b.split(',')]).reshape(3,2); c=c[~((C[c]>b[:,0])&(C[c]<b[:,1])).all(1)]
order=c[np.argsort(-e[c])]; keep=[]
for i in order:
    st=a.step if (hand[i] or 'boy_arm' in a.src) else a.wide_step
    if all(np.linalg.norm(C[i]-C[k])>st for k in keep): keep.append(i)
R=1.6; h=R-a.depth; S=[m3.Manifold.sphere(R,40).translate((C[k]+n[k]*h).tolist()) for k in keep]; M=m3.Manifold(m3.Mesh(V.astype('f4'),F.astype('u4'))); r=M-m3.Manifold.batch_boolean(S,m3.OpType.Add); B=sorted(r.decompose(),key=lambda q:-q.volume()); q=B[0].to_mesh(); v=np.asarray(q.vert_properties)[:,:3].astype(float); f=np.asarray(q.tri_verts).astype(np.int64)
i=cKDTree(C).query(v[f].mean(1),workers=-1)[1]; np.savez(a.out,v=v.astype('f4'),f=f,**{k:z[k][i] for k in z.files if k not in 'vf'}); print('pockets',len(keep),'(hand / arm %d)'%sum(hand[k] for k in keep),'glue they hold %.1f mm3'%(M.volume()-B[0].volume()),'bodies',len(B),'faces',len(f))
