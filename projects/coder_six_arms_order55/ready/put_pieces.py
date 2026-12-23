"""put_pieces.py : the four hand pieces + books + mug in the place of the CUT man (z - 2.0) -> ready/fit/*.npz ; overlap and slide test along the directions they can come from"""
import sys, numpy as np, manifold3d as M; sys.path[:0]=['scripts','projects/coder_six_arms_order55/pieces']; sys.path.insert(0,'projects/coder_six_arms_order55/ready'); import body_print as B
J='projects/coder_six_arms_order55/'; import os; os.makedirs(J+'ready/fit',exist_ok=True); mk=lambda v,f: M.Manifold(M.Mesh(vert_properties=np.array(v,np.float32,order='C'),tri_verts=np.array(f,np.uint32,order='C')))
z=np.load(J+'ready/m3.npz'); man=mk(z['v'],z['f']); print('man',man.status(),round(man.volume()/1000,1))
def solid(k):
    q=np.load(J+f'ready/p/{k}.npz'); parts=[mk(q['v'],q['f'][q['l']==c]) for c in np.unique(q['l'])]; return M.Manifold.batch_boolean(parts,M.OpType.Add)
for k in B.SLAB:
    s=solid(k); R,t=B.pose(k); t=t-[0,0,2.0]; p=s.transform(np.c_[R,t]); print(k,'overlap in place',round((man^p).volume(),3),'mm3'); q=np.load(J+f'ready/p/{k}.npz'); np.savez(J+f'ready/fit/{k}.npz',v=(q['v']@R.T+t).astype(np.float32),f=q['f'],l=q['l'])
    near=man.trim_by_plane((1 if t[0]>0 else -1,0,0),20.) if True else man; best=[]
    for th in range(0,360,15):
        for ph in (-30,0,30):
            d=np.cos(np.radians(ph))*(np.cos(np.radians(th))*R[:,0]+np.sin(np.radians(th))*R[:,1])+np.sin(np.radians(ph))*R[:,2]; o=max((near^p.translate(tuple(d*x))).volume() for x in (.6,1.5,3,6,10,15,22)); best.append((round(o,2),th,ph))
    best.sort(); print('   best ways out (hit mm3, angle in the plate, tilt out of it):',best[:6])
