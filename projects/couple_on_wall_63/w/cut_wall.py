"""cut_wall.py IN.npz OUT_him.npz OUT_her.npz : takes Tripo's wall away (top z 57.56, front y -8.12) with two flat planes; the people become two closed pieces with a flat seat and flat backs of the legs; paint and `protect` follow the triangles"""
import sys,numpy as np,manifold3d as mf; from scipy.spatial import cKDTree
z=np.load(sys.argv[1]); v,f,l=z['v'].astype(float),z['f'].astype(int),z['l'].astype(int); pr=z['protect'] if 'protect' in z.files else np.zeros(len(f),bool); T,FR=57.64,-8.20
ms=mf.Mesh(v.astype(np.float32),f.astype(np.uint32),face_id=np.arange(len(f),dtype=np.uint32)); M=mf.Manifold(ms); print(M.status(),M.num_tri())
box=mf.Manifold.cube((140,60,T+5)).translate((-70,FR,-5)); R=M-box; P=sorted(R.decompose(),key=lambda q:-q.volume()); print('pieces',[round(p.volume(),2) for p in P[:6]])
t=cKDTree(v[f].mean(1))
for p,o in zip(sorted(P[:2],key=lambda q:q.bounding_box()[0]),sys.argv[2:4]):
    g=p.to_mesh(); V=np.asarray(g.vert_properties)[:,:3].astype(float); F=np.asarray(g.tri_verts).astype(int); i=t.query(V[F].mean(1),workers=-1)[1]; L=l[i].copy(); q=pr[i].copy(); c=V[F].mean(1); cap=(np.abs(c[:,2]-T)<.002)&(c[:,1]>FR-.01)|(np.abs(c[:,1]-FR)<.002)&(c[:,2]<T+.01); L[cap&(L==5)]=-1
    k=cKDTree(c[~cap]); bad=np.flatnonzero(L==-1); L[bad]=L[~cap][k.query(c[bad])[1]]; np.savez(o,v=V,f=F,l=L,protect=q,cap=cap); n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); a=np.linalg.norm(n,axis=1)/2
    print(o.split('/')[-1],len(F),'box',V.min(0).round(1),V.max(0).round(1),'seat %.0f mm2, back of legs %.0f mm2'%(a[cap&(np.abs(c[:,2]-T)<.002)].sum(),a[cap&(np.abs(c[:,1]-FR)<.002)].sum()),'labels',np.bincount(L).tolist())
