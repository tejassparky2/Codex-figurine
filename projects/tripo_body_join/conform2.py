"""Bend the bust onto the body below the neck so the union has no ledge.

Offset ramps from 0.9 mm INSIDE the body low down, through zero at r = -1.5,
to 0.9 mm OUTSIDE at the neck cut.  The surfaces therefore cross exactly once,
1.5 mm below the cut: below it the body is the outer skin, above it the bust is,
and the body's cut cap is buried inside the bust.  The bust is never cut -- its
whole lower half simply ends up inside the body and contributes nothing.
"""
from pathlib import Path
import sys, json
import numpy as np
from scipy.spatial import cKDTree
JOB = Path(__file__).resolve().parent
sys.path.insert(0, str(JOB))
from cutfield import r as rfield

a = np.load(JOB/'aligned.npz')
tv, tf = a['tripo_v'].copy(), a['tripo_f']
bv, bf = a['body_v'], a['body_f']

R_IN, R_CROSS, R_OUT = -5.0, -1.5, 0.5
R_FULL, R_FREE = 0.0, 3.0
OFF, NEAR, CAP = 0.9, 9.0, 9.0

# body surface below the cut only -- never its head
bcen = bv[bf].mean(1)
tor = bf[rfield(bcen) < 2.0]
tri = bv[tor]
n = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
ln = np.linalg.norm(n, axis=1); k = ln > 1e-12
tri, nn, ar = tri[k], n[k]/ln[k,None], 0.5*ln[k]
rng = np.random.default_rng(23)
per = np.clip(np.round(ar/(ar.mean()*0.25)).astype(int), 1, 12)
rep = np.repeat(np.arange(len(tri)), per)
u1, u2 = rng.random(len(rep)), rng.random(len(rep))
bad = u1+u2 > 1; u1[bad], u2[bad] = 1-u1[bad], 1-u2[bad]
pts = tri[rep,0] + u1[:,None]*(tri[rep,1]-tri[rep,0]) + u2[:,None]*(tri[rep,2]-tri[rep,0])
nrm = nn[rep]
print('body surface below the cut sampled with %d points' % len(pts), flush=True)
tree = cKDTree(pts)

rv = rfield(tv)
band = rv < R_FREE + 1.0
idx = np.flatnonzero(band)
d, j = tree.query(tv[idx])
near = d < NEAR
idx = idx[near]; d = d[near]; j = j[near]
offset = np.interp(rv[idx], [R_IN, R_CROSS, R_OUT], [-OFF, 0.0, OFF])
disp = np.zeros_like(tv)
disp[idx] = pts[j] + offset[:,None]*nrm[j] - tv[idx]
mag = np.linalg.norm(disp[idx], axis=1)
far = mag > CAP
disp[idx[far]] *= (CAP/mag[far])[:,None]
print('raw: %d verts targeted, median %.3f  p95 %.3f  max %.3f mm (capped %d)'
      % (len(idx), np.median(mag), np.quantile(mag,.95), mag.max(), int(far.sum())), flush=True)

E = np.vstack([tf[:,[0,1]], tf[:,[1,2]], tf[:,[2,0]]])
E = np.vstack([E, E[:,::-1]])
E = E[np.argsort(E[:,0], kind='stable')]
starts = np.searchsorted(E[:,0], np.arange(len(tv)+1))
deg = np.diff(starts).astype(float); deg[deg == 0] = 1
sm = disp.copy()
for _ in range(30):
    acc = np.zeros_like(sm); np.add.at(acc, E[:,0], sm[E[:,1]])
    sm = np.where(band[:,None], 0.5*sm + 0.5*(acc/deg[:,None]), 0.0)

w = np.clip((R_FREE - rv)/(R_FREE - R_FULL), 0, 1); w = w*w*(3-2*w)
tv_new = tv + sm*w[:,None]
moved = np.linalg.norm(tv_new - tv, axis=1)
print('applied: %d moved, median %.3f  p95 %.3f  max %.3f mm'
      % ((moved>1e-6).sum(), np.median(moved[moved>1e-6]), np.quantile(moved,.95), moved.max()), flush=True)
print('max move above r=%.0f: %.4f mm (must be 0)' % (R_FREE, moved[rv > R_FREE].max()), flush=True)
np.savez_compressed(JOB/'conformed.npz', tripo_v=tv_new, tripo_f=tf, tripo_c=a['tripo_c'],
                    body_v=bv, body_f=bf, body_labels=a['body_labels'])
(JOB/'conform.json').write_text(json.dumps({'z_groom':124.0,'z_bride':109.5,
    'r_in':R_IN,'r_cross':R_CROSS,'r_out':R_OUT,'r_full':R_FULL,'r_free':R_FREE,
    'offset_mm':OFF,'near_mm':NEAR,'cap_mm':CAP,'smoothing_iterations':30,
    'moved_vertices':int((moved>1e-6).sum()),'max_move_mm':float(moved.max())}, indent=2))
print('saved', flush=True)
