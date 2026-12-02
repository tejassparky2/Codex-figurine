"""Sink the body's own head inside the bust instead of cutting the body.

Cutting the body on any field leaves a flat shelf wherever the body has
material the bust does not -- the groom's draped shawl and the bride's braid at
the shoulder tips (check2: 12.6% of the cap exposed, all at |x| extremes).

So nothing is cut.  The body's old head is pushed to sit at least SINK mm
inside the bust, and the bust's chest is already inside the body (conform2).
Union of the two closed solids then keeps the bust's head and the body's
shoulders automatically, with no caps anywhere.  Only body vertices already
close to the bust surface are moved, so the shawl and braid never shift.
"""
from pathlib import Path
import sys, json
import numpy as np
from scipy.spatial import cKDTree
JOB = Path(__file__).resolve().parent; sys.path.insert(0, str(JOB))
from cutfield import r as rfield

SINK, TAPER_LO, TAPER_HI = 1.6, 0.5, 3.0
R_LO, R_HI = -1.0, 1.5

a = np.load(JOB/'conformed.npz')
tv, tf = a['tripo_v'], a['tripo_f']
bv, bf = a['body_v'].copy(), a['body_f']

tri = tv[tf]
n = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
ln = np.linalg.norm(n, axis=1); k = ln > 1e-12
tri, nn, ar = tri[k], n[k]/ln[k,None], 0.5*ln[k]
rng = np.random.default_rng(31)
per = np.clip(np.round(ar/(ar.mean()*0.25)).astype(int), 1, 12)
rep = np.repeat(np.arange(len(tri)), per)
u1, u2 = rng.random(len(rep)), rng.random(len(rep))
bad = u1+u2 > 1; u1[bad], u2[bad] = 1-u1[bad], 1-u2[bad]
pts = tri[rep,0] + u1[:,None]*(tri[rep,1]-tri[rep,0]) + u2[:,None]*(tri[rep,2]-tri[rep,0])
nrm = nn[rep]
tree = cKDTree(pts)
print('bust surface sampled with %d points' % len(pts), flush=True)

rb = rfield(bv)
cand = np.flatnonzero(rb > R_LO - 1.0)
d, j = tree.query(bv[cand])
s = ((bv[cand] - pts[j])*nrm[j]).sum(1)        # + = outside the bust
print('body head-region vertices: %d   signed distance to bust: '
      'median %+.2f  p90 %+.2f  p99 %+.2f  max %+.2f mm'
      % (len(cand), np.median(s), np.quantile(s,.90), np.quantile(s,.99), s.max()), flush=True)
print('  within +%.1f mm of the bust (treated as old head): %.1f%%'
      % (TAPER_HI, 100*(s < TAPER_HI).mean()), flush=True)

# Smoothing dilutes exactly the peaks that need the most movement, so sink
# repeatedly and re-measure instead of trying to get it right in one pass.
E = np.vstack([bf[:,[0,1]], bf[:,[1,2]], bf[:,[2,0]]])
E = np.vstack([E, E[:,::-1]]); E = E[np.argsort(E[:,0], kind='stable')]
starts = np.searchsorted(E[:,0], np.arange(len(bv)+1))
deg = np.diff(starts).astype(float); deg[deg == 0] = 1
touch = np.zeros(len(bv), bool); touch[cand] = True
wr = np.clip((rb[cand] - R_LO)/(R_HI - R_LO), 0, 1); wr = wr*wr*(3 - 2*wr)

bv_new = bv.copy()
for it in range(12):
    dd, jj = tree.query(bv_new[cand])
    ss = ((bv_new[cand] - pts[jj])*nrm[jj]).sum(1)
    need = np.maximum(0.0, ss + SINK)
    if need.max() < 1e-3: break
    disp = np.zeros_like(bv)
    disp[cand] = -(need*wr)[:,None]*nrm[jj]
    sm = disp.copy()
    for _ in range(3):
        acc = np.zeros_like(sm); np.add.at(acc, E[:,0], sm[E[:,1]])
        sm = np.where(touch[:,None], 0.7*sm + 0.3*(acc/deg[:,None]), 0.0)
    bv_new = bv_new + sm
    print('  sink pass %d: still outside %.2f%%  max %+.2f mm'
          % (it+1, 100*(ss > 0).mean(), ss.max()), flush=True)
moved = np.linalg.norm(bv_new - bv, axis=1)
print('sunk: %d verts, median %.3f  p95 %.3f  max %.3f mm'
      % ((moved>1e-6).sum(), np.median(moved[moved>1e-6]) if (moved>1e-6).any() else 0,
         np.quantile(moved,.95), moved.max()), flush=True)
print('max move below r=%.1f: %.4f mm (shawl/braid must not move)'
      % (R_LO, moved[rb < R_LO].max()), flush=True)

d2, j2 = tree.query(bv_new[cand])
s2 = ((bv_new[cand] - pts[j2])*nrm[j2]).sum(1)
head = s < TAPER_HI
print('old head after sinking: outside the bust %.2f%%  max %+.2f mm'
      % (100*(s2[head] > 0).mean(), s2[head].max()), flush=True)

np.savez_compressed(JOB/'ready.npz', tripo_v=tv, tripo_f=tf, tripo_c=a['tripo_c'],
                    body_v=bv_new, body_f=bf, body_labels=a['body_labels'])
(JOB/'sink.json').write_text(json.dumps({'sink_mm':SINK,'taper_lo':TAPER_LO,
    'taper_hi':TAPER_HI,'r_lo':R_LO,'r_hi':R_HI,'moved':int((moved>1e-6).sum()),
    'max_move_mm':float(moved.max())}, indent=2))
print('saved ready.npz', flush=True)
