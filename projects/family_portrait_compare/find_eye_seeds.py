from pathlib import Path
import numpy as np,trimesh,json
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
root=Path(__file__).resolve().parent
for name in ['meshy','tripo']:
    a=np.load(root/'models'/f'{name}_colored.npz');m=trimesh.Trimesh(a['V'],a['F'],process=False);lab=a['labels'];C=m.triangles_center;areas=m.area_faces
    sel=(lab==4)&(C[:,2]>46)&(m.face_normals[:,1]<-.05)
    ids=np.flatnonzero(sel);mapping=np.full(len(lab),-1,np.int32);mapping[ids]=np.arange(len(ids));pairs=m.face_adjacency;edges=pairs[sel[pairs].all(1)];edges=mapping[edges]
    graph=coo_matrix((np.ones(len(edges)*2),(np.r_[edges[:,0],edges[:,1]],np.r_[edges[:,1],edges[:,0]])),shape=(len(ids),len(ids))).tocsr();n,comp=connected_components(graph)
    print(name,flush=True);candidates=[]
    for k in range(n):
        ix=ids[comp==k];area=areas[ix].sum()
        if .5<area<15:
            p=np.average(C[ix],axis=0,weights=areas[ix]);ranges=np.ptp(C[ix],axis=0)
            if ranges[0]>.8 and ranges[0]<7 and .3<ranges[2]<3.5 and ranges[0]>ranges[2]*1.1 and p[1]<20:
                row={'area':float(area),'xyz':p.tolist(),'extents':ranges.tolist()};candidates.append(row);print(json.dumps(row),flush=True)
    (root/(name+'_eye_candidates.json')).write_text(json.dumps(candidates,indent=2))
