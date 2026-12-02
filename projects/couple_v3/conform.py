"""Bend the bust's shoulders onto the body so the union has no ledge.

Two independent generations of the same couple differ by a millimetre or two all
over the torso, so a plain boolean leaves whichever one happens to be outside
standing proud at the cut. The offset ramps from 0.9 mm INSIDE the body at the
bust's cut, through zero, to 0.9 mm OUTSIDE at the body's cut, so the two
surfaces cross exactly once: below the crossing the body is the outer skin,
above it the bust is, they coincide at it, and each cut cap is buried.
"""
from pathlib import Path
import sys, json
import numpy as np
from scipy.spatial import cKDTree
JOB = Path(__file__).resolve().parent
sys.path.insert(0, str(JOB))
from cutfield import r as rfield

R_IN, R_CROSS, R_OUT = -5.0, -1.5, 0.5
R_FULL, R_FREE = 0.0, 3.0
OFF, NEAR, CAP = 0.9, 9.0, 9.0

a = np.load(JOB/'aligned.npz')
hv, hf, hc = a['head_v'].copy(), a['head_f'], a['head_c']
bv, bf, bc = a['body_v'], a['body_f'], a['body_c']

bcen = bv[bf].mean(1)
tor = bf[rfield(bcen) < 2.0]
tri = bv[tor]
n = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
ln = np.linalg.norm(n, axis=1); k = ln > 1e-12
tri, nn, ar = tri[k], n[k]/ln[k,None], 0.5*ln[k]
rng = np.random.default_rng(29)
per = np.clip(np.round(ar/(ar.mean()*0.25)).astype(int), 1, 12)
rep = np.repeat(np.arange(len(tri)), per)
u1, u2 = rng.random(len(rep)), rng.random(len(rep))
bad = u1+u2 > 1; u1[bad], u2[bad] = 1-u1[bad], 1-u2[bad]
pts = tri[rep,0] + u1[:,None]*(tri[rep,1]-tri[rep,0]) + u2[:,None]*(tri[rep,2]-tri[rep,0])
nrm = nn[rep]
print('body surface below the cut: %d sample points' % len(pts), flush=True)
tree = cKDTree(pts)

rv = rfield(hv)
band = rv < R_FREE + 1.0
idx = np.flatnonzero(band)
d, j = tree.query(hv[idx])
near = d < NEAR
idx, d, j = idx[near], d[near], j[near]
offset = np.interp(rv[idx], [R_IN, R_CROSS, R_OUT], [-OFF, 0.0, OFF])
disp = np.zeros_like(hv)
disp[idx] = pts[j] + offset[:,None]*nrm[j] - hv[idx]
mag = np.linalg.norm(disp[idx], axis=1)
far = mag > CAP
disp[idx[far]] *= (CAP/mag[far])[:,None]
print('raw displacement: %d verts, median %.3f  p95 %.3f  max %.3f mm (capped %d)'
      % (len(idx), np.median(mag), np.quantile(mag,.95), mag.max(), int(far.sum())), flush=True)

E = np.vstack([hf[:,[0,1]], hf[:,[1,2]], hf[:,[2,0]]])
E = np.vstack([E, E[:,::-1]]); E = E[np.argsort(E[:,0], kind='stable')]
deg = np.bincount(E[:,0], minlength=len(hv)).astype(float); deg[deg == 0] = 1
sm = disp.copy()
for _ in range(30):
    acc = np.zeros_like(sm); np.add.at(acc, E[:,0], sm[E[:,1]])
    sm = np.where(band[:,None], 0.5*sm + 0.5*(acc/deg[:,None]), 0.0)
w = np.clip((R_FREE - rv)/(R_FREE - R_FULL), 0, 1); w = w*w*(3-2*w)
hv_new = hv + sm*w[:,None]
moved = np.linalg.norm(hv_new - hv, axis=1)
print('applied: %d moved, median %.3f  p95 %.3f  max %.3f mm'
      % ((moved>1e-6).sum(), np.median(moved[moved>1e-6]), np.quantile(moved,.95), moved.max()), flush=True)
print('max move above r=%.0f: %.4f mm (faces must not move)' % (R_FREE, moved[rv > R_FREE].max()), flush=True)
np.savez_compressed(JOB/'conformed.npz', head_v=hv_new, head_f=hf, head_c=hc,
                    body_v=bv, body_f=bf, body_c=bc)
(JOB/'conform.json').write_text(json.dumps({'r_in':R_IN,'r_cross':R_CROSS,'r_out':R_OUT,
    'r_full':R_FULL,'r_free':R_FREE,'offset_mm':OFF,'near_mm':NEAR,'cap_mm':CAP,
    'moved':int((moved>1e-6).sum()),'max_move_mm':float(moved.max())}, indent=2))
print('saved conformed.npz', flush=True)
