"""Remove the body's old head by containment in the bust, not by a field.

A field cut slices the shoulder tips where the body has a draped shawl and a
braid the bust does not (check2: 12.6% of the cap exposed, all at |x| extremes).
Deleting instead every body face that lies more than MARGIN inside the bust
leaves those tips untouched and puts the resulting cap MARGIN mm inside the
bust, where the union buries it.
"""
from pathlib import Path
import sys, json
import numpy as np
from scipy.spatial import cKDTree
JOB = Path(__file__).resolve().parent; sys.path.insert(0, str(JOB))
from cutfield import r as rfield
MARGIN, R_GUARD = 0.5, -10.0

a = np.load(JOB/'ready.npz')              # bust conformed AND body head sunk
tv, tf = a['tripo_v'], a['tripo_f']
bv, bf = a['body_v'], a['body_f']

tri = tv[tf]
n = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
ln = np.linalg.norm(n, axis=1); k = ln > 1e-12
tri, nn, ar = tri[k], n[k]/ln[k,None], 0.5*ln[k]
rng = np.random.default_rng(41)
per = np.clip(np.round(ar/(ar.mean()*0.2)).astype(int), 1, 16)
rep = np.repeat(np.arange(len(tri)), per)
u1, u2 = rng.random(len(rep)), rng.random(len(rep))
bad = u1+u2 > 1; u1[bad], u2[bad] = 1-u1[bad], 1-u2[bad]
pts = tri[rep,0] + u1[:,None]*(tri[rep,1]-tri[rep,0]) + u2[:,None]*(tri[rep,2]-tri[rep,0])
nrm = nn[rep]
tree = cKDTree(pts)
print('bust sampled with %d points' % len(pts), flush=True)

cen = bv[bf].mean(1)
rc = rfield(cen)
cand = np.flatnonzero(rc > R_GUARD)
d, j = tree.query(cen[cand])
s = ((cen[cand] - pts[j])*nrm[j]).sum(1)
drop = np.zeros(len(bf), bool)
drop[cand[s < -MARGIN]] = True
print('body faces: %d total, dropping %d (%.1f%%) that sit >%.1f mm inside the bust'
      % (len(bf), drop.sum(), 100*drop.mean(), MARGIN), flush=True)
kept = bf[~drop]
zc = cen[drop]
print('  dropped region: z %.1f..%.1f  x %.1f..%.1f'
      % (zc[:,2].min(), zc[:,2].max(), zc[:,0].min(), zc[:,0].max()), flush=True)
np.savez_compressed(JOB/'carved.npz', tripo_v=tv, tripo_f=tf, tripo_c=a['tripo_c'],
                    body_v=bv, body_f=kept, body_f_all=bf, body_drop=drop,
                    body_labels=a['body_labels'])
(JOB/'carve.json').write_text(json.dumps({'margin_mm': MARGIN, 'r_guard': R_GUARD,
    'body_faces_total': int(len(bf)), 'body_faces_dropped': int(drop.sum())}, indent=2))
print('saved carved.npz', flush=True)
