from pathlib import Path
import trimesh,numpy as np,json
from scipy.sparse import coo_matrix
root=Path(__file__).resolve().parent
s=trimesh.load(root/'models/bride_textured.glb',process=False)
m=s.to_geometry()
raw=m.vertices.copy();scale=150/raw[:,1].max()
v=raw[:,[0,2,1]].copy()*scale;v[:,1]*=-1
q,inv=np.unique(np.round(v,5),axis=0,return_inverse=True)
weight=np.zeros(len(q))
for cx in [-2.3,4.8]:
    r=((q[:,0]-cx)/2.7)**2+((q[:,2]-135.5)/1.5)**2
    weight=np.maximum(weight,np.clip(1-r,0,1)**2)
weight*=np.clip((-q[:,1]-2)/1.5,0,1)
ids=np.flatnonzero(weight>1e-5)
f=inv[m.faces];edges=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
rows=np.r_[edges[:,0],edges[:,1]];cols=np.r_[edges[:,1],edges[:,0]]
a=coo_matrix((np.ones(len(rows),np.float32),(rows,cols)),shape=(len(q),len(q))).tocsr()
a.data[:]=1
sub=a[ids];degree=np.asarray(sub.sum(1)).ravel()
y=q[:,1].copy();original=y.copy()
for _ in range(140):
    avg=(sub@y)/np.maximum(degree,1)
    y[ids]+=.4*weight[ids]*(avg-y[ids])
    y[ids]=np.clip(y[ids],original[ids]-.35,original[ids]+.35)
delta=y-original
refined=raw.copy();refined[:,2]-=delta[inv]/scale
m.vertices=refined
out=root/'models/bride_closed_lids_refined.glb';m.export(out)
report={'source':'models/bride_textured.glb','output':str(out.relative_to(root)),'change':'Local depth smoothing of raised upper eyelid folds; closed lash line and brow bands kept outside the main mask. No new eye geometry or lash painting.','normalized_reference_height_mm':150,'candidate_vertices':len(ids),'max_displacement_mm':float(np.max(abs(delta))),'p95_displacement_mm':float(np.percentile(abs(delta[ids]),95)),'status':'local sculpt candidate; must inspect rendered shape before selecting'}
(root/'closed_lid_refinement.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report),flush=True)
