
from pathlib import Path
import numpy as np
import trimesh
d=Path('projects/couple_army_doctor/out_v7')
file=d/'_paint_v7_export.npz'
with np.load(file) as z:
    v,f,l=z['v'],z['f'],z['l']
origin=np.r_[(v[:,:2].min(0)+v[:,:2].max(0))/2,v[:,2].min()]
rounded=np.round(np.round(v-origin,6),5)
_,first,inv,count=np.unique(rounded,axis=0,return_index=True,return_inverse=True,return_counts=True)
dups=np.flatnonzero(count>1)
for i in dups:
    j=np.flatnonzero(inv==i)
    if np.any(np.ptp(v[j],axis=0)>0.00002): raise ValueError(j)
newf=inv[f]
ok=(newf[:,0]!=newf[:,1])&(newf[:,1]!=newf[:,2])&(newf[:,0]!=newf[:,2])
mesh=trimesh.Trimesh(v[first], newf[ok], process=False)
print('weld groups',len(dups),'zero-size faces removed',np.sum(~ok),'watertight',mesh.is_watertight,flush=True)
assert mesh.is_watertight and mesh.is_winding_consistent and mesh.body_count==1
assert len(dups)<30
np.savez(d/'_paint_v7_welded.npz',v=v[first],f=newf[ok].astype(np.int32),l=l[ok])

