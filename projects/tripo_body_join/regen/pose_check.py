"""Align each head on its own. If one head can be matched but the other then
lands far away, the two busts hold genuinely different poses and no single
rigid transform can seat this bust on that body."""
from pathlib import Path
import sys, numpy as np
from scipy.spatial import cKDTree
ROOT = Path(__file__).resolve().parents[3]; JOB = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))

def similarity(src, dst):
    a,b = src.mean(0), dst.mean(0); X,Y = src-a, dst-b
    U,S,Vt = np.linalg.svd(X.T@Y); R = Vt.T@U.T
    if np.linalg.det(R) < 0: Vt[-1]*=-1; R = Vt.T@U.T
    s = np.trace((X@R.T).T@Y)/np.sum(X*X)
    return s, R, b - s*(a@R.T)

new = np.load(JOB/'v1/mesh.npz'); nv = new['v'].astype(float)
old = np.load(ROOT/'projects/tripo_body_join/aligned.npz'); ov = old['tripo_v']

def heads(v, frac):
    h = v[v[:,2] > v[:,2].min() + frac*np.ptp(v[:,2])]
    xs = h[:,0]; hist, e = np.histogram(xs, bins=60)
    k = np.argmin(hist[18:42]) + 18
    sp = (e[k]+e[k+1])/2
    return h[xs < sp], h[xs >= sp], sp

nA, nB, nsp = heads(nv, 0.62)
oA, oB, osp = heads(ov, 0.55)
print('new bust: split x=%.3f  A=%d  B=%d' % (nsp, len(nA), len(nB)))
print('old bust: split x=%.3f  A=%d  B=%d' % (osp, len(oA), len(oB)))

rng = np.random.default_rng(5)
def fit_one(src, dst, label):
    s0 = np.ptp(dst[:,2])/np.ptp(src[:,2])
    t0 = dst.mean(0) - s0*src.mean(0)
    p = src[rng.choice(len(src), min(20000,len(src)), replace=False)]
    t = dst[rng.choice(len(dst), min(90000,len(dst)), replace=False)]
    tree = cKDTree(t); s,R,tr = s0, np.eye(3), t0
    for i in range(70):
        cur = s*(p@R.T)+tr; d,j = tree.query(cur)
        keep = d < np.quantile(d,0.8)
        s,R,tr = similarity(p[keep], t[j[keep]])
    d,_ = tree.query(s*(p@R.T)+tr)
    print('  %s: scale %.4f  median %.3f mm' % (label, s, np.median(d)))
    return s,R,tr

# fit on head A, then see where head B lands
s,R,tr = fit_one(nA, oA, 'head A alone')
Bmoved = s*(nB@R.T)+tr
d,_ = cKDTree(oB).query(Bmoved[rng.choice(len(Bmoved), min(20000,len(Bmoved)), replace=False)])
print('  -> with A fitted, head B misses by median %.2f mm  p90 %.2f mm' % (np.median(d), np.quantile(d,.9)))
print('  -> B centroid offset: %.2f mm' % np.linalg.norm(Bmoved.mean(0)-oB.mean(0)))

s2,R2,tr2 = fit_one(nB, oB, 'head B alone')
Amoved = s2*(nA@R2.T)+tr2
d2,_ = cKDTree(oA).query(Amoved[rng.choice(len(Amoved), min(20000,len(Amoved)), replace=False)])
print('  -> with B fitted, head A misses by median %.2f mm  p90 %.2f mm' % (np.median(d2), np.quantile(d2,.9)))
print('\nscale ratio between the two independent fits: %.4f' % (s/s2))
