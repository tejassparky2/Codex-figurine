"""Close the 11 pinholes in the multi-view couple so it is printable.

No graft, so there is no seam to reconcile and no cap to bury -- this is the
generation exactly as Tripo made it, welded and sealed.
"""
from pathlib import Path
import sys, json
import numpy as np, pymeshfix
from scipy.spatial import cKDTree
ROOT = Path(__file__).resolve().parents[2]; JOB = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts')); import meshutil

a = np.load(ROOT/'projects/couple_v3/body.npz')
v, f, c = a['v'], a['f'], a['c']
print('in : %d verts %d faces  %s' % (len(v), len(f), meshutil.topology_report(v, f)), flush=True)
fix = pymeshfix.PyTMesh(); fix.set_quiet(True)
fix.load_array(np.asarray(v, np.float64), np.asarray(f, np.int32))
fix.join_closest_components(); fix.fill_small_boundaries()
fix.clean(max_iters=4, inner_loops=3)
rv, rf = fix.return_arrays()
rep = meshutil.topology_report(rv, rf)
print('out: %d verts %d faces  %s' % (len(rv), len(rf), rep), flush=True)
d, j = cKDTree(v).query(rv)
print('surface moved: mean %.5f  p99 %.5f  max %.5f mm' % (d.mean(), np.quantile(d,.99), d.max()), flush=True)
# carry the texture colour across by nearest original vertex
col = c[j]
s = 150.0/np.ptp(rv[:,2]); rv = rv*s
rv[:,2] -= rv[:,2].min(); rv[:,:2] -= (rv[:,:2].min(0)+rv[:,:2].max(0))/2
print('at 150 mm: %.2f x %.2f x %.2f' % tuple(np.ptp(rv, axis=0)), flush=True)
np.savez_compressed(JOB/'mesh.npz', v=rv, f=rf, c=col)
(JOB/'repair.json').write_text(json.dumps({'topology': rep,
    'colour_transfer_max_mm': float(d.max())}, indent=2))
print('saved mesh.npz', flush=True)
