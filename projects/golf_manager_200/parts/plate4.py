"""plate4.py : the last small golf parts for the A1, two files so that no colour is needed that the U1 holds:
 4 = balls, basket, handle, buckle (Pure White, Rust Copper, Simply Silver) ; 5 = golf club + bag foot (Simply Silver, Black).  By object, brim 4 mm (all small).  The bag foot lies on its cut face: no hang, flat glue face"""
import numpy as np,manifold3d as mf; A='projects/golf_manager_200/parts/a/'; W='projects/golf_manager_200/parts/w/'; B='projects/golf_manager_200/parts/b/'
def put(src,dst,xy,lab=None,over=False,turn=False):
    z=np.load(src); v=z['v'].astype(float); f=z['f'] if lab is None else z['f'][np.isin(z['l'],lab)]
    if over: v=v*[1,-1,-1]
    if turn: v=np.c_[-v[:,1],v[:,0],v[:,2]]
    c=[(v[:,0].min()+v[:,0].max())/2,(v[:,1].min()+v[:,1].max())/2,v[:,2].min()]; u=np.unique(f); g=np.full(len(v),-1); g[u]=np.arange(len(u)); np.savez(A+dst,v=v[u]-c+[xy[0],xy[1],0],f=g[f],l=np.zeros(len(f),int))
put(A+'pr_basket.npz','r_basket',(-100,95)); put(A+'pr_handle_e.npz','r_handle',(-66,95)); put(W+'p_buckle.npz','r_buckle_rust',(90,95),[6]); put(W+'p_buckle.npz','r_buckle_silver',(90,95),[7])
put(A+'pr_balls.npz','r_balls',(-35,-70)); [put(A+'pr_ball.npz','r_ball%d'%i,(-5+20*i,-70)) for i in range(3)]
# the whole back of the club 0.4 mm flatter: the grip inside the hand was cut that much already and hung in the air on the plate
z=np.load(A+'pr_club_e.npz'); q=[]
for lab in(7,1): u=mf.Manifold(mf.Mesh(z['v'].astype(np.float32),z['f'][z['l']==lab].astype(np.uint32))).trim_by_plane((0,0,1),.4).translate((0,0,-.4)).to_mesh(); q.append((np.asarray(u.vert_properties)[:,:3].astype(float),np.asarray(u.tri_verts).astype(int),lab))
np.savez(A+'pr_club_flat.npz',v=np.vstack([a[0] for a in q]),f=np.vstack([q[0][1],q[1][1]+len(q[0][0])]),l=np.concatenate([np.full(len(a[1]),a[2]) for a in q])); print('club flat on the plate %.0f mm2'%sum(mf.Manifold(mf.Mesh(a[0].astype(np.float32),a[1].astype(np.uint32))).slice(.05).area() for a in q))
put(A+'pr_club_flat.npz','r_club_silver',(0,95),[7],turn=True); put(A+'pr_club_flat.npz','r_club_black',(0,95),[1],turn=True); put(B+'foot.npz','r_foot',(0,-60),over=True)
