"""fit_test.py : small plate to try the glue fit before the long prints: the car's rear corner (tail light, silver bar, reflector) and a piece of the side with its window, cut out of the REAL parts -> t_all.npz (one colour)."""
import numpy as np,manifold3d as mf; M=mf.Manifold; W='projects/man_on_white_suv/car/w/'
def ld(n): z=np.load(W+n); return M(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32)))
box=lambda a,b: M.cube(tuple(q-p for p,q in zip(a,b))).translate(a); rear=ld('h_rear_0.npz'); L=[]
def lay(m,x,y,rot=None):
    if rot: m=m.rotate(rot)
    b=m.bounding_box(); L.append(m.translate((x-(b[0]+b[3])/2,y-(b[1]+b[4])/2,-b[2])))
A=box((20,234,26.2),(60,262,69)); lay(rear^A,-30,0); lay(ld('i_lamps.npz')^A,8,-12); lay(ld('i_reflectors.npz')^A,8,2); lay(ld('i_bar.npz')^box((20,234,26),(60,262,69)),8,14)
B=box((26,150,58),(60,186,97)); s=rear^B; lay(s,-30,38); lay(ld('i_glass_side.npz')^B,8,38)
m=M.batch_boolean(L,mf.OpType.Add); u=m.to_mesh(); b=np.asarray(u.tri_verts).astype(np.int64); np.savez(W+'t_all.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=b,l=np.zeros(len(b),int)); print([round(q,1) for q in m.bounding_box()],'%.1f cm3'%(m.volume()/1000),len(m.decompose()),'pieces')
