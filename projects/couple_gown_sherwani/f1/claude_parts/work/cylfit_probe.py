import sys, numpy as np, r6, crop
import speed
from scipy.optimize import least_squares
part, at, R = sys.argv[1], np.array([float(x) for x in sys.argv[2].split(',')]), float(sys.argv[3])
d = r6.load(f'out/t4/{part}.npz')
V, F, fid, vid = speed.crop(d['v'], d['f'], at, 12.0)
cap = d['cap'][fid]; L = d['l'][fid]
cen = V[F].mean(1); N, A = r6.normals(V, F)
sel = np.flatnonzero(r6.ball(V, F, at, R, cen) & ~cap)
P = cen[sel]; w = A[sel]
print('faces', len(sel))
def unit(th, ph): return np.array([np.cos(th)*np.cos(ph), np.sin(th)*np.cos(ph), np.sin(ph)])
def res(q):
    dd = unit(q[3], q[4]); a = q[:3]; W = P - a; r = np.linalg.norm(W - np.outer(W @ dd, dd), axis=1)
    return (r - q[5]) * np.sqrt(w / w.mean())
C = (N[sel] * w[:, None]).T @ N[sel]; ew, ev = np.linalg.eigh(C)
_, _, Vt = np.linalg.svd(P - P.mean(0))
cands = [('normal-eig', ev[:, 0])] + [(f'pca{i}', Vt[i]) for i in range(3)]
capf = np.flatnonzero(r6.ball(V, F, at, R + 2, cen) & cap)
if len(capf): 
    cn = (N[capf] * A[capf, None]).sum(0); cands.append(('cap', cn / np.linalg.norm(cn))); print('cap faces', len(capf))
for nm, d0 in cands:
    th = np.arctan2(d0[1], d0[0]); ph = np.arcsin(np.clip(d0[2], -1, 1))
    # initial axis point: the centroid pushed inward along the mean normal by r0
    best = None
    for r0 in (1.0, 2.0, 3.0):
        nm_ = (N[sel] * w[:, None]).sum(0); nm_ /= np.linalg.norm(nm_)
        a0 = P.mean(0) - r0 * nm_
        q = least_squares(res, np.r_[a0, th, ph, r0], loss='soft_l1', f_scale=0.1)
        if best is None or q.cost < best.cost: best = q
    q = best.x; dd = unit(q[3], q[4]); rr = np.abs(res(q)) / np.sqrt(w / w.mean())
    print(f'{nm:10s} dir {dd.round(3)} r {q[5]:.2f} cost {best.cost:.1f} inliers(<0.1) {np.mean(rr < 0.1):.2f}  a {q[:3].round(2)}')
print('cap normal', cands[-1][1].round(3) if cands[-1][0]=='cap' else None)
