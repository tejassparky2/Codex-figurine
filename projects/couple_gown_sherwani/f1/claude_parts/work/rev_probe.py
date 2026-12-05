import sys, numpy as np, r6, crop, revaxis
import speed
part, at = sys.argv[1], np.array([float(x) for x in sys.argv[2].split(',')])
d = r6.load(f'out/t4/{part}.npz')
V, F, fid, vid = speed.crop(d['v'], d['f'], at, 12.0)
cap = d['cap'][fid]; cen = V[F].mean(1); N, A = r6.normals(V, F)
for R in (2.0, 2.5, 3.0, 4.0, 5.0):
    sel = np.flatnonzero(r6.ball(V, F, at, R, cen) & ~cap)
    a, dd, wt, res = revaxis.fit(cen[sel], N[sel], A[sel])
    W = cen[sel] - a; t = W @ dd; r = np.linalg.norm(W - np.outer(t, dd), axis=1)
    inl = wt > 0.5
    print(f'R {R}: dir {dd.round(3)} a {a.round(2)} inliers {inl.mean():.2f}  r inl p10/50/90 {np.percentile(r[inl],[10,50,90]).round(2)} t range {np.percentile(t[inl],[2,98]).round(2)}')
