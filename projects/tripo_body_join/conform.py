"""Make the bust and the body agree where they are welded, so the union has no ledge.

The two sculpts differ by +-2 mm all over the torso, so a plain boolean leaves
the bust's cut rim standing proud wherever it happens to be outside the body --
the shelf visible on the bride's shoulder.  No cut height fixes that: measured
over p = 98..108 the rim is exposed 28-83% of the time at every single height.

So the bust's chest is bent onto the body across p = 103..113 (verified by
band.png to touch nothing but chest and shoulders).  The offset ramps from
0.9 mm INSIDE the body at the bust's cut, through zero at p = 107, to 0.9 mm
OUTSIDE at the body's cut.  That makes the surfaces cross exactly once:
below the crossing the body is the outer skin, above it the bust is, they
coincide at p = 107, and each cut cap is buried inside the other solid.
"""
from pathlib import Path
import sys, json
import numpy as np
from scipy.spatial import cKDTree

JOB = Path(__file__).resolve().parent
a = np.load(JOB/'aligned.npz')
tv, tf = a['tripo_v'].copy(), a['tripo_f']
bv, bf = a['body_v'], a['body_f']

P_CUT_BUST, P_CROSS, P_CUT_BODY = 103.5, 107.0, 110.5
P_FULL, P_FREE = 110.0, 113.0
OFF = 0.9

# --- dense sample of the body's torso surface (never its head) ---------------
bp_face = bv[bf].mean(1)[:,2] + .35*bv[bf].mean(1)[:,0]
tor = bf[bp_face < 113.5]
tri = bv[tor]
n = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
ln = np.linalg.norm(n, axis=1); k = ln > 1e-12
tri, n = tri[k], n[k]/ln[k,None]
area = 0.5*ln[k]
rng = np.random.default_rng(17)
per = np.maximum(1, np.round(area/ (area.mean()*0.25)).astype(int))
per = np.minimum(per, 12)
rep = np.repeat(np.arange(len(tri)), per)
u1, u2 = rng.random(len(rep)), rng.random(len(rep))
bad = u1 + u2 > 1; u1[bad], u2[bad] = 1-u1[bad], 1-u2[bad]
pts = tri[rep,0] + u1[:,None]*(tri[rep,1]-tri[rep,0]) + u2[:,None]*(tri[rep,2]-tri[rep,0])
nrm = n[rep]
print('body torso surface sampled with %d points' % len(pts), flush=True)
tree = cKDTree(pts)

# --- displacement field over the band ---------------------------------------
p = tv[:,2] + .35*tv[:,0]
band = p < P_FREE + 1.0
idx = np.flatnonzero(band)
d, j = tree.query(tv[idx])
offset = np.interp(p[idx], [P_CUT_BUST+1.0, P_CROSS, P_CUT_BODY-1.0], [-OFF, 0.0, OFF])
target = pts[j] + offset[:,None]*nrm[j]
disp = np.zeros_like(tv)
disp[idx] = target - tv[idx]
# never yank a free-hanging feature across a gap
mag = np.linalg.norm(disp[idx], axis=1)
far = mag > 4.0
disp[idx[far]] *= (4.0/mag[far])[:,None]
print('raw displacement: median %.3f  p95 %.3f  max %.3f mm (capped %d)'
      % (np.median(mag), np.quantile(mag,.95), mag.max(), int(far.sum())), flush=True)

# --- smooth the field so conforming cannot tangle the surface ----------------
E = np.vstack([tf[:,[0,1]], tf[:,[1,2]], tf[:,[2,0]]])
E = np.vstack([E, E[:,::-1]])
order = np.argsort(E[:,0], kind='stable')
E = E[order]
starts = np.searchsorted(E[:,0], np.arange(len(tv)+1))
deg = np.diff(starts).astype(float); deg[deg == 0] = 1
sm = disp.copy()
for _ in range(30):
    acc = np.zeros_like(sm)
    np.add.at(acc, E[:,0], sm[E[:,1]])
    nb = acc/deg[:,None]
    sm = np.where(band[:,None], 0.5*sm + 0.5*nb, 0.0)

w = np.clip((P_FREE - p)/(P_FREE - P_FULL), 0, 1)
w = w*w*(3 - 2*w)
tv_new = tv + sm*w[:,None]
moved = np.linalg.norm(tv_new - tv, axis=1)
print('applied: %d verts moved, median %.3f  p95 %.3f  max %.3f mm'
      % ((moved>1e-6).sum(), np.median(moved[moved>1e-6]),
         np.quantile(moved,.95), moved.max()), flush=True)
print('max move above p=%.0f: %.4f mm (must be ~0)' % (P_FREE, moved[p > P_FREE].max()), flush=True)

np.savez_compressed(JOB/'conformed.npz', tripo_v=tv_new, tripo_f=tf, tripo_c=a['tripo_c'],
                    body_v=bv, body_f=bf, body_labels=a['body_labels'])
(JOB/'conform.json').write_text(json.dumps({
    'p_cut_bust': P_CUT_BUST, 'p_cross': P_CROSS, 'p_cut_body': P_CUT_BODY,
    'p_full': P_FULL, 'p_free': P_FREE, 'offset_mm': OFF,
    'smoothing_iterations': 30,
    'moved_vertices': int((moved>1e-6).sum()),
    'median_move_mm': float(np.median(moved[moved>1e-6])),
    'max_move_mm': float(moved.max())}, indent=2))
print('saved conformed.npz', flush=True)
