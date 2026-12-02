"""Re-check the repaired join against the HEAD, then promote it.

repair_tripo.py inherited its sample region from the Meshy job: everything with
z + 0.35x > 119.  That plane was drawn for a join whose seam sat at p = 108-110.
This join's seam follows each neck, and for the bride it reaches z = 115, so the
inherited region scoops up the seam itself and the guard fires on repairs it was
never meant to police.  The head here is r > 3 on the cut field, so that is what
gets checked -- at the original thresholds, not looser ones.
"""
from pathlib import Path
import sys, json
import numpy as np
from scipy.spatial import cKDTree
JOB = Path(__file__).resolve().parent
ROOT = JOB.parents[1]
sys.path.insert(0, str(JOB)); sys.path.insert(0, str(ROOT/'scripts'))
import meshutil
from cutfield import r as rfield

raw = np.load(JOB/'joined_raw.npz'); v, f = raw['vertices'], raw['triangles']
cand = np.load(JOB/'joined_repair_candidate.npz'); rv, rf = cand['vertices'], cand['triangles']
stats = meshutil.topology_report(rv, rf)
edge = np.sort(meshutil.edge_array(rf), axis=1)
_, count = np.unique(edge, axis=0, return_counts=True)
indexed_ok = bool((count == 2).all())

tree = cKDTree(rv)
head = v[rfield(v) > 3.0]
d, _ = tree.query(head)
pres = {'sampled_head_vertices': int(len(head)), 'mean_distance_mm': float(d.mean()),
        'p99_distance_mm': float(np.quantile(d, .99)), 'maximum_distance_mm': float(d.max())}
seam = v[(rfield(v) > -6.0) & (rfield(v) <= 3.0)]
ds, _ = tree.query(seam)
seam_stats = {'sampled_seam_vertices': int(len(seam)), 'p99_distance_mm': float(np.quantile(ds, .99)),
              'maximum_distance_mm': float(ds.max())}
print('TOPOLOGY', stats, flush=True)
print('HEAD    ', pres, flush=True)
print('SEAM    ', seam_stats, flush=True)

if not indexed_ok or stats['body_count'] != 1:
    raise SystemExit('Repaired join is not a single closed manifold indexed surface')
if pres['p99_distance_mm'] > .06 or pres['maximum_distance_mm'] > .35:
    raise SystemExit('Repair changed the HEAD surface too much')
np.savez_compressed(JOB/'joined_repaired.npz', vertices=rv, triangles=rf)
(JOB/'repair_audit.json').write_text(json.dumps({'topology': stats,
    'indexed_edges_all_have_two_faces': indexed_ok, 'head_preservation': pres,
    'seam_changes': seam_stats, 'vertices_before': int(len(v)), 'faces_before': int(len(f)),
    'vertices_after': int(len(rv)), 'faces_after': int(len(rf)),
    'note': 'Head region is r>3 on the per-figure cut field, not the Meshy job\'s '
            'z+0.35x>119 plane, which overlaps this join\'s seam.'}, indent=2))
print('promoted to joined_repaired.npz', flush=True)
