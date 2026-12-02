"""Register the bust's heads onto the new body's heads.

Both came from the same reference set this time, so this should land far tighter
than the 0.43 mm the old one-view body managed. The yaw is still searched: a
Tripo result can arrive facing either way, and getting that wrong silently
matches his head to hers (it did once already).
"""
from pathlib import Path
import sys, json
import numpy as np
from scipy.spatial import cKDTree
JOB = Path(__file__).resolve().parent
sys.path.insert(0, str(JOB.parents[1]/'scripts'))

def similarity(src, dst):
    a, b = src.mean(0), dst.mean(0); X, Y = src-a, dst-b
    U, S, Vt = np.linalg.svd(X.T @ Y); R = Vt.T @ U.T
    if np.linalg.det(R) < 0: Vt[-1] *= -1; R = Vt.T @ U.T
    s = np.trace((X @ R.T).T @ Y)/np.sum(X*X)
    return s, R, b - s*(a @ R.T)

B = np.load(JOB/'body.npz'); bv, bf, bc = B['v'], B['f'], B['c']
H = np.load(JOB/'head_raw.npz'); hv, hf, hc = H['v'], H['f'], H['c']
print('body %d verts (z %.1f..%.1f) | bust %d verts' % (len(bv), bv[:,2].min(), bv[:,2].max(), len(hv)))

# the body's heads: top 18% of its height
bh = bv[bv[:,2] > bv[:,2].max() - 0.18*np.ptp(bv[:,2])]
hh = hv[hv[:,2] > hv[:,2].min() + 0.50*np.ptp(hv[:,2])]
print('head sets: body %d  bust %d' % (len(bh), len(hh)))
rng = np.random.default_rng(13)
tgt = bh[rng.choice(len(bh), min(140000, len(bh)), replace=False)]
tree = cKDTree(tgt)

best = None
for name, R0 in (('as-is', np.eye(3)), ('yaw180', np.diag([-1.,-1.,1.]))):
    s0 = np.ptp(bh[:,2])/np.ptp(hh[:,2])
    src0 = hh @ R0.T
    t0 = bh.mean(0) - s0*src0.mean(0)
    p = src0[rng.choice(len(src0), min(30000, len(src0)), replace=False)]
    s, R, t = s0, np.eye(3), t0
    for i in range(70):
        d, j = tree.query(s*(p @ R.T) + t)
        keep = d < np.quantile(d, 0.78)
        ns, nR, nt = similarity(p[keep], tgt[j[keep]])
        if not (s0*0.6 < ns < s0*1.7): break
        ch = np.linalg.norm(nt-t) + abs(ns-s)*np.ptp(hh[:,2])
        s, R, t = ns, nR, nt
        if ch < 2e-4: break
    d, _ = tree.query(s*(p @ R.T) + t)
    sc = float(np.mean(np.sort(d)[:int(.78*len(d))]))
    print('  %-7s trimmed %.4f  median %.4f mm  iters %d' % (name, sc, np.median(d), i+1))
    if best is None or sc < best[0]:
        best = (sc, s*((hv @ R0.T) @ R.T) + t, name, {'scale': float(s), 'rotation': R.tolist(),
                'translation': t.tolist(), 'orientation': name, 'trimmed_mean_mm': sc})
score, aligned, how, rep = best
# Refine on the heads alone. The first pass has to use wide bands because the
# bust and the body frame different amounts of torso; once it is roughly in
# place, the heads are the part that genuinely corresponds in both.
for zmin, tag in ((118.0, 'refine z>118'), (126.0, 'refine z>126')):
    src = aligned[aligned[:,2] > zmin]
    dst = bv[bv[:,2] > zmin]
    if len(src) < 5000 or len(dst) < 5000:
        print('  %s skipped (too few points)' % tag); continue
    t2 = cKDTree(dst[rng.choice(len(dst), min(140000, len(dst)), replace=False)])
    p2 = src[rng.choice(len(src), min(30000, len(src)), replace=False)]
    s2, R2, tr2 = 1.0, np.eye(3), np.zeros(3)
    for i in range(70):
        d, j = t2.query(s2*(p2 @ R2.T) + tr2)
        keep = d < np.quantile(d, 0.75)
        ns, nR, nt = similarity(p2[keep], t2.data[j[keep]])
        if not (0.93 < ns < 1.07): break
        ch = np.linalg.norm(nt-tr2) + abs(ns-s2)*40
        s2, R2, tr2 = ns, nR, nt
        if ch < 1e-4: break
    d, _ = t2.query(s2*(p2 @ R2.T) + tr2)
    sc2 = float(np.mean(np.sort(d)[:int(.75*len(d))]))
    print('  %-12s trimmed %.4f  median %.4f  scale %.4f  iters %d'
          % (tag, sc2, np.median(d), s2, i+1), flush=True)
    if sc2 < score:
        aligned = s2*(aligned @ R2.T) + tr2; score = sc2
        rep['refine_' + tag.replace(' ', '_')] = {'trimmed_mean_mm': sc2, 'scale': float(s2)}
print('after refine: trimmed %.4f mm   bust z %.1f..%.1f'
      % (score, aligned[:,2].min(), aligned[:,2].max()))
print('chosen %s  trimmed %.4f mm   bust now z %.1f..%.1f (body top %.1f)'
      % (how, score, aligned[:,2].min(), aligned[:,2].max(), bv[:,2].max()))
np.savez_compressed(JOB/'aligned.npz', head_v=aligned, head_f=hf, head_c=hc,
                    body_v=bv, body_f=bf, body_c=bc)
(JOB/'registration.json').write_text(json.dumps(rep, indent=2))
print('saved aligned.npz')
