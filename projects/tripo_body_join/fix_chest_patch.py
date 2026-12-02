"""Remove the maroon blob on the groom's cream chest.

It survived the island test because a thin bridge of maroon joins it to the
dupatta, so topologically it IS the dupatta.  The test that catches it is
spatial, not topological: ask what colour SURROUNDS each maroon face within a
few mm.  Real dupatta is surrounded by dupatta and its gold border; this blob
is surrounded by cream on every side.
"""
from pathlib import Path
import sys, numpy as np
from scipy.spatial import cKDTree
JOB = Path(__file__).resolve().parent
sys.path.insert(0, 'scripts'); sys.path.insert(0, str(JOB))
import mesh3mf, meshutil
from cutfield import r as rfield

RED, CREAM = 0, 3
RADIUS, CREAM_FRAC, ZLO, ZHI = 7.0, 0.80, 95.0, 128.0
a = np.load(JOB/'joined_repaired.npz'); v, f = a['vertices'], a['triangles']
ci = np.load(JOB/'painted_labels.npy').copy()
area = meshutil.face_areas(v, f); c = v[f].mean(1)

band = (c[:,2] > ZLO) & (c[:,2] < ZHI) & (rfield(c) < -2)
tree = cKDTree(c[band]); lab_b = ci[band]; ar_b = area[band]
cand = np.flatnonzero(band & (ci == RED))
print('maroon faces on the torso band: %d (%.1f mm2)' % (len(cand), area[cand].sum()), flush=True)

nbrs = tree.query_ball_point(c[cand], RADIUS)
frac = np.empty(len(cand))
for i, ns in enumerate(nbrs):
    ns = np.asarray(ns)
    w = ar_b[ns]
    frac[i] = w[lab_b[ns] == CREAM].sum() / max(w.sum(), 1e-9)
iso = cand[frac > CREAM_FRAC]
print('  surrounded >%.0f%% by cream within %.0f mm: %d faces  %.2f mm2'
      % (100*CREAM_FRAC, RADIUS, len(iso), area[iso].sum()), flush=True)
if len(iso):
    p = c[iso]
    print('  located x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f'
          % (p[:,0].min(), p[:,0].max(), p[:,1].min(), p[:,1].max(), p[:,2].min(), p[:,2].max()), flush=True)
ci[iso] = CREAM

np.save(JOB/'painted_labels.npy', ci)
pal = ['#931D1B','#123C9C','#D8A13B','#F0DCBC','#E9AC70','#211913']
vv = v.copy(); vv[:,0] = -vv[:,0]; ff = f[:, [0,2,1]]
vv[:,:2] -= (vv[:,:2].min(0)+vv[:,:2].max(0))/2; vv[:,2] -= vv[:,2].min()
rep = meshutil.topology_report(vv, ff); assert rep['body_count'] == 1 and rep['open_edges'] == 0, rep
dst = JOB/'output/couple_tripo_final_150mm.3mf'
mesh3mf.write_colorgroup_3mf(dst, vv, ff, ci, pal, name='Tripo heads joined, painted, patched, 150mm')
mesh3mf.write_obj_mtl(dst.with_suffix('.obj'), vv, ff, ci, pal)
print(rep)
