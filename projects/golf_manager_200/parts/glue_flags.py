"""glue_flags.py : each flag and the bag in their glued place, the pole up to the floor of the bag only (the flag itself is not a glue face), one file each, for scripts/qa/glue_area.py"""
import numpy as np,manifold3d as mf; J='projects/golf_manager_200/parts/'; z=np.load(J+'a/flags_3d.npz'); m=mf.Manifold(mf.Mesh(z['v'].astype(np.float32),z['f'][z['l']==0].astype(np.uint32))); b=np.load(J+'b/bag.npz')
for i,q in enumerate(sorted(m.decompose(),key=lambda m:m.bounding_box()[0])): u=q.trim_by_plane((0,0,-1),-67.).to_mesh(); np.savez(J+'a/flag%d.npz'%(i+1),v=np.asarray(u.vert_properties)[:,:3],f=np.asarray(u.tri_verts).astype(int),l=np.zeros(len(u.tri_verts),int))
np.savez(J+'a/bag_up.npz',v=b['v']+[0,0,4.35],f=b['f'],l=b['l'])
