"""Register the new bust to the body, via the old bust as a bridge.

The old bust is already in body coordinates (tripo_body_join/aligned.npz), and
two busts of the same couple are far easier to align to each other than a bust
is to a full body.  So: new -> old (easy ICP), then refine new -> body.
"""
from pathlib import Path
import sys, json
import numpy as np
from scipy.spatial import cKDTree
ROOT = Path(__file__).resolve().parents[3]
JOB  = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
import mesh3mf

def similarity(src, dst):
    a, b = src.mean(0), dst.mean(0)
    X, Y = src-a, dst-b
    U, S, Vt = np.linalg.svd(X.T @ Y); R = Vt.T @ U.T
    if np.linalg.det(R) < 0: Vt[-1] *= -1; R = Vt.T @ U.T
    s = np.trace((X @ R.T).T @ Y)/np.sum(X*X)
    return s, R, b - s*(a @ R.T)

def icp(src_all, src_pts, target, s0, R0, t0, label, lo=0.80, hi=1.25, iters=60):
    tree = cKDTree(target); s, R, t = s0, R0.copy(), np.array(t0, float)
    for i in range(iters):
        cur = s*(src_pts @ R.T) + t
        d, j = tree.query(cur)
        keep = d < np.quantile(d, 0.78)
        ns, nR, nt = similarity(src_pts[keep], target[j[keep]])
        if not (s0*lo < ns < s0*hi): print('  %s: scale guard at %d' % (label, i)); break
        ch = np.linalg.norm(nt-t) + abs(ns-s)*np.ptp(src_all[:,2])
        s, R, t = ns, nR, nt
        if ch < 2e-4: break
    out = s*(src_all @ R.T) + t
    d, _ = tree.query(s*(src_pts @ R.T) + t)
    print('  %s: scale %.5f  trimmed %.4f  median %.4f mm  iters %d'
          % (label, s, np.mean(np.sort(d)[:int(.78*len(d))]), np.median(d), i+1))
    return out, {'scale': float(s), 'rotation': R.tolist(), 'translation': t.tolist(),
                 'trimmed_mean_mm': float(np.mean(np.sort(d)[:int(.78*len(d))])),
                 'median_mm': float(np.median(d)), 'iterations': i+1}

new = np.load(JOB/'v1/mesh.npz')
nv, nf, nc = new['v'].astype(float), new['f'], new['col'].astype(float)
old = np.load(ROOT/'projects/tripo_body_join/aligned.npz')
ov = old['tripo_v']; bv, bf, bi = old['body_v'], old['body_f'], old['body_labels']
print('new bust %d verts (z %.1f..%.1f) | old bust in body coords (z %.1f..%.1f)'
      % (len(nv), nv[:,2].min(), nv[:,2].max(), ov[:,2].min(), ov[:,2].max()))

# Match HEADS to HEADS: the two crops frame different amounts of chest, so
# whole-bust matching is misleading, but the heads are the same object.
rng = np.random.default_rng(9)
nh = nv[nv[:,2] > nv[:,2].min() + 0.50*np.ptp(nv[:,2])]      # new bust, heads
oh = ov[ov[:,2] > ov[:,2].min() + 0.42*np.ptp(ov[:,2])]      # old bust, heads
print('head sets: new %d  old %d' % (len(nh), len(oh)))
pts = nh[rng.choice(len(nh), min(30000, len(nh)), replace=False)]
tgt = oh[rng.choice(len(oh), min(140000, len(oh)), replace=False)]
s0 = np.ptp(oh[:,2])/np.ptp(nh[:,2])
t0 = [oh[:,0].mean()-s0*nh[:,0].mean(), oh[:,1].mean()-s0*nh[:,1].mean(),
      oh[:,2].mean()-s0*nh[:,2].mean()]
# The bust can come back facing either way; fit_to_body.py started from
# diag([-1,-1,1]) for this reason. Try both and keep whichever fits better.
best = None
for name, R0 in (('as-is', np.eye(3)), ('yaw180', np.diag([-1.,-1.,1.]))):
    t0r = [oh[:,0].mean()-s0*(nh@R0.T)[:,0].mean(),
           oh[:,1].mean()-s0*(nh@R0.T)[:,1].mean(),
           oh[:,2].mean()-s0*(nh@R0.T)[:,2].mean()]
    out, rep = icp(nv, pts, tgt, s0, R0, t0r, 'new heads -> old heads [%s]' % name, lo=0.55, hi=1.8)
    if best is None or rep['trimmed_mean_mm'] < best[1]['trimmed_mean_mm']:
        best = (out, rep, name)
step1, r1, chosen = best
print('  chosen orientation: %s' % chosen)
r1['orientation'] = chosen

# refine against the body's own heads, with the scale essentially pinned
hm = step1[:,2] > 112
ids = rng.choice(np.flatnonzero(hm), min(30000, int(hm.sum())), replace=False)
tgt2 = bv[bv[:,2] > 112]
tgt2 = tgt2[rng.choice(len(tgt2), min(140000, len(tgt2)), replace=False)]
final, r2 = icp(step1, step1[ids], tgt2, 1.0, np.eye(3), np.zeros(3),
                'refine -> body heads', lo=0.97, hi=1.03)
print('final bust in body coords: z %.2f .. %.2f' % (final[:,2].min(), final[:,2].max()))

np.savez_compressed(JOB/'v1/aligned.npz', tripo_v=final, tripo_f=nf, tripo_c=nc,
                    body_v=bv, body_f=bf, body_labels=bi)
(JOB/'v1/registration.json').write_text(json.dumps({'new_to_old': r1, 'refine_to_body': r2}, indent=2))
print('saved v1/aligned.npz')
