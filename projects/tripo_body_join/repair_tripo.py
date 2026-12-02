"""Repair Boolean seam slivers on a copy, and measure preservation of the head surface."""
from pathlib import Path
import sys,json
import numpy as np,pymeshfix
from scipy.spatial import cKDTree
ROOT=Path(__file__).resolve().parents[2];JOB=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'scripts'));import meshutil
a=np.load(JOB/'joined_raw.npz');v,f=a['vertices'],a['triangles']
fix=pymeshfix.PyTMesh();fix.set_quiet(True)
fix.load_array(np.asarray(v,np.float64),np.asarray(f,np.int32))
fix.join_closest_components();fix.fill_small_boundaries()
fix.clean(max_iters=4,inner_loops=3)
rv,rf=fix.return_arrays()
np.savez_compressed(JOB/'joined_repair_candidate.npz',vertices=rv,triangles=rf)
stats=meshutil.topology_report(rv,rf)
edge=np.sort(meshutil.edge_array(rf),axis=1);_,count=np.unique(edge,axis=0,return_counts=True)
indexed_ok=bool((count==2).all())
sample=v[v[:,2]+.35*v[:,0]>119][::4];d,_=cKDTree(rv).query(sample)
preservation={'sampled_upper_head_vertices':len(sample),'mean_distance_mm':float(d.mean()),'p99_distance_mm':float(np.quantile(d,.99)),'maximum_distance_mm':float(d.max())}
print('TOPOLOGY',stats,'HEAD PRESERVATION',preservation,flush=True)
if not indexed_ok or stats['body_count']!=1:raise RuntimeError('Repaired join is not a single closed manifold indexed surface')
if preservation['p99_distance_mm']>.06 or preservation['maximum_distance_mm']>.35:raise RuntimeError('Repair changed the head surface too much')
np.savez_compressed(JOB/'joined_repaired.npz',vertices=rv,triangles=rf)
(JOB/'repair_audit.json').write_text(json.dumps({'topology':stats,'indexed_edges_all_have_two_faces':indexed_ok,'head_preservation':preservation,'vertices_before':len(v),'faces_before':len(f),'vertices_after':len(rv),'faces_after':len(rf)},indent=2))
