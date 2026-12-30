"""real_car.py : the car put together from the REAL parts of the print files (gaps, flat tyres, trimmed belly and all) -> car/w/car2.npz (v f l: 0 white 1 black 2 silver 3 orange 4 red)"""
import numpy as np,manifold3d as mf,glob,os,re; W='projects/man_on_white_suv/car/w/'; lo=np.load('projects/man_on_white_suv/car/sim/lo.npz'); V,F,L=[],[],[]; n=0
def add(v,f,c):
    global n; V.append(v); F.append(f+n); L.append(np.full(len(f),c)); n+=len(v)
for k in ('front','rear'):
    for p in sorted(glob.glob(W+f'h_{k}_*.npz')): z=np.load(p); m=mf.Manifold(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32))).trim_by_plane((0,0,1),float(lo[k])); u=m.to_mesh(); add(np.asarray(u.vert_properties)[:,:3].astype(float),np.asarray(u.tri_verts).astype(np.int64),int(p[-5]))
for q,c in (('u_floor',1),('u_apron',1),('u_rail',1),('i_glass_rear',1),('i_glass_side',1),('i_lamps',4),('i_bar',2),('i_emblem',2),('m_0',0),('m_1',1),('m_2',2),('w_1',1),('w_2',2)): z=np.load(W+q+'.npz'); add(z['v'],z['f'].astype(np.int64),c)
np.savez(W+'car2.npz',v=np.concatenate(V),f=np.concatenate(F),l=np.concatenate(L)); v=np.concatenate(V); print(v.min(0).round(2),v.max(0).round(2),sum(map(len,F)))
