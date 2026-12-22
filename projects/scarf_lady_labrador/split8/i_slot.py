"""i_slot.py LADY DOG OUT GAP : room round the biscuit in the dog's mouth.  Her biscuit end is convex: its hull, grown GAP mm on every side, is taken out of the dog (exact boolean, colours by face id)."""
import sys, numpy as np, manifold3d as m3
from scipy.spatial import cKDTree
A,B=[dict(np.load(p)) for p in sys.argv[1:3]]; G=float(sys.argv[4]); C=A['v'][A['f']].mean(1); t=cKDTree(B['v']); d,_=t.query(C,distance_upper_bound=6)
f=np.unique(A['f'][(A['l']==4)&(C[:,0]>22)&(C[:,2]>70)&np.isfinite(d)]); p=A['v'][f].astype(float); print('biscuit points',len(p),p.min(0).round(1),p.max(0).round(1))
g=(1+5**.5)/2; S=np.array([[0,s,t*g] for s in(-1,1) for t in(-1,1)]); S=np.r_[S,np.roll(S,1,1),np.roll(S,2,1)]; S=S/np.linalg.norm(S[0])*G*1.12
q=np.asarray(m3.Manifold.hull_points(p.astype('f4')).to_mesh().vert_properties)[:,:3]; H=m3.Manifold.hull_points((q[:,None]+S[None]).reshape(-1,3).astype('f4'))
D=m3.Manifold(m3.Mesh(vert_properties=B['v'].astype('f4'),tri_verts=B['f'].astype('u4'),run_index=np.array([0,3*len(B['f'])],'u4'),run_original_id=np.array([987654],'u4'),face_id=np.arange(len(B['f']),dtype='u4')))
L=m3.Manifold(m3.Mesh(A['v'].astype('f4'),A['f'].astype('u4'))); R=sorted((D-H).decompose(),key=lambda x:-x.volume()); print('off %.2f mm3, loose bits %s'%(D.volume()-sum(x.volume() for x in R),[round(x.volume(),3) for x in R[1:]])); R=R[0]; print('overlap',(R^L).volume(),'closest %.3f'%R.min_gap(L,2.))
m=R.to_mesh(); V=np.asarray(m.vert_properties)[:,:3]; F=np.asarray(m.tri_verts).astype('i4'); r=np.asarray(m.run_index)//3; fi=np.asarray(m.face_id).astype(int); own=np.zeros(len(F),bool)
for a,b,i in zip(r[:-1],r[1:],np.asarray(m.run_original_id)): own[a:b]=i==987654
out=dict(v=V,f=F); c=V[F].mean(1)
for k in B:
    if k in('v','f'): continue
    x=B[k][np.where(own,fi,0)]; x[~own]=7 if k=='l' else (1 if k=='cap' else 0); out[k]=x
w=~own; near=B['l'][cKDTree(B['v'][B['f']].mean(1)).query(c[w])[1]]; out['l'][w]=near; print('new slot faces by colour',np.bincount(near)); np.savez(sys.argv[3],**out)
