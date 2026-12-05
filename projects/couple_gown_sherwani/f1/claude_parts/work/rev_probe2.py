import sys, numpy as np, r6, crop, revaxis
import speed
part, at = sys.argv[1], np.array([float(x) for x in sys.argv[2].split(',')])
d = r6.load(sys.argv[4] if len(sys.argv) > 4 else f'out/t4/{part}.npz')
V, F, fid, vid = speed.crop(d['v'], d['f'], at, 12.0)
cap = d['cap'][fid]; cen = V[F].mean(1); N, A = r6.normals(V, F)
sel = np.flatnonzero(r6.ball(V, F, at, 2.5, cen) & ~cap)
a, dd, wt, res = revaxis.fit(cen[sel], N[sel], A[sel])
W = cen[sel] - a; t = W @ dd; r = np.linalg.norm(W - np.outer(t, dd), axis=1); rr = np.median(r[wt > 0.5])
for it in range(6):
    t0 = (at - a) @ dd; c = a + t0 * dd
    W = cen - a; t = W @ dd; r = np.linalg.norm(W - np.outer(t, dd), axis=1)
    sel = np.flatnonzero((np.abs(t - t0) < float(sys.argv[3])) & (r < 1.5 * rr) & (r > 0.5 * rr) & ~cap)
    a, dd, wt, res = revaxis.fit(cen[sel], N[sel], A[sel])
    W = cen[sel] - a; t = W @ dd; r = np.linalg.norm(W - np.outer(t, dd), axis=1); rr = np.median(r[wt > 0.5])
    print(f'it {it}: dir {dd.round(3)} a {a.round(2)} r {rr:.2f} faces {len(sel)} inl {np.mean(wt>0.5):.2f}')
np.save(sys.argv[5] if len(sys.argv) > 5 else 'work/axisL.npy', np.r_[a, dd, rr])
