"""cut_woman.py : her head with ALL her long hair comes off in one piece.  The hidden back of the dress is made new (nobody modelled it), the hair behind it becomes a 4 mm sheet with air all round, neck and spring seat are added.
heads/w/woman.npz + woman_vox.npz -> heads/w/w_head.npz, w_body.npz"""
import sys; sys.path[:0] = ['scripts', 'scripts/auto', 'projects/couple_remote_bag/heads']
import numpy as np, manifold3d as mf, time
from scipy.ndimage import gaussian_filter1d, median_filter
import cupy as cp, cupyx.scipy.ndimage as cn
edt = lambda a: cp.asnumpy(cn.distance_transform_edt(cp.asarray(a), float64_distances=False)).astype(np.float32)
gaussian_filter = lambda a, s: cp.asnumpy(cn.gaussian_filter(cp.asarray(a, cp.float32), s))
from skimage.measure import marching_cubes
import npz_store
from paint_bool import Paint, biggest
import seat
D = 'projects/couple_remote_bag/heads/w/'; t0 = time.time(); K = np.load(D + 'woman_vox.npz'); W, lo, R, zs, jun = K['W'], K['lo'], float(K['R']), K['zs'], K['jun']; z = np.load(D + 'woman.npz'); v, f, l = z['v'], z['f'], z['l']; nz, ny, nx = W.shape
CX, CY, ZT, SINK = seat.SEATS['w']; X = lo[0] + R * (np.arange(nx) + .5); Y = lo[1] + R * (np.arange(ny) + .5); YY, XX = np.meshgrid(Y, X, indexing='ij')
c = v[f].mean(1); hair = (l == 1) & (c[:, 1] > -6) & (c[:, 0] > -43)
def near(m):
    q = np.floor((c[m] - lo) / R).astype(int); q = q[((q >= 0) & (q < [nx, ny, nz])).all(1)]; g = np.ones(W.shape, bool); g[q[:, 2], q[:, 1], q[:, 0]] = False; return edt(g).astype(np.float32) * R
dH, dO = near(hair), near(~hair); cls = dH < dO
ok = np.isfinite(jun[:, 0]) & (zs > 51.2) & (zs < 75.5); J = np.stack([np.interp(zs, zs[ok], median_filter(jun[ok, k], 9)) for k in range(4)], 1); J = gaussian_filter1d(J, 2, axis=0)
yb = np.interp(zs, [50, 51.5, 54, 58, 62, 66, 68, 70, 72, 74, 75.2], [12.3, 11.4, 9.2, 6.6, 6.7, 8.0, 9.2, 10.0, 10.3, 10.1, 9.2]); B = np.zeros(W.shape, bool)
for i, h in enumerate(zs):
    xl, yl, xr, yr = J[i]; out = ~cls[i]
    if h < 51.2: B[i] = out | (YY < yb[i]); continue
    if h < 75.2: T = (XX - xl) / (xr - xl); yy = yl + (yr - yl) * T; mid = (yl + yr) / 2; arc = yy + max(yb[i] - mid, .3) * np.sqrt(np.clip(1 - (2 * T - 1)**2, 0, 1)); inn = (T > 0) & (T < 1); B[i] = np.where(inn, YY < arc, out); continue
    B[i] = (XX < -41.8) & (YY < -6)
XC, YC, ZA, ZB = -21.0, -1.0, 49.4, 58.0; TH = np.arctan2(YY - YC, XX - XC); RR = np.hypot(XX - XC, YY - YC); ta = np.linspace(-.35, np.pi + .35, 160); TT = np.where(TH < -np.pi / 2, TH + 2 * np.pi, TH)      # waist -> skirt: the outline of the skirt under the hair grows smoothly out of the waist
def outline(S): s = np.arange(2, 26, .1); q = np.stack([S[np.clip(((YC + s * np.sin(a) - lo[1]) / R).astype(int), 0, ny - 1), np.clip(((XC + s * np.cos(a) - lo[0]) / R).astype(int), 0, nx - 1)] for a in ta]); return gaussian_filter1d(np.array([s[np.argmin(k)] if not k.all() else s[-1] for k in q]), 3)
ia, ib = int((ZA - lo[2]) / R), int((ZB - lo[2]) / R); ra, rb = outline(W[ia]), outline(B[ib] & W[ib])
for i in range(ia, ib): u = (zs[i] - ZA) / (ZB - ZA); B[i] = (~cls[i] & (dO[i] < 3)) | ((RR < np.interp(TT, ta, ra + (rb - ra) * u)) & (TT > ta[0]) & (TT < ta[-1]))
col = (np.hypot(XX - CX, YY - CY) < 6.3) | (np.hypot(XX + 20.35, YY + .2) < 5.6)
for i, h in enumerate(zs): B[i] |= col & (h > 73.5) & (h < 75.6)
sd = gaussian_filter((edt(B) - edt(~B)).astype(np.float32) * R, 1.5)                                 # + inside the body
BW = W & B; gap = np.interp(zs, [66, 73], [4.8, 3.3])[:, None, None]; T = np.interp(zs, [66, 73, 83], [3.8, 4.4, 22.])[:, None, None] + np.maximum(0, 2 - YY)[None] * 4; eb = edt(~BW).astype(np.float32) * R; keep = gaussian_filter(np.maximum(np.minimum(eb - gap, T - dH), np.where((XX[None] < -34) & (zs[:, None, None] > 61) & (zs[:, None, None] < 73), np.minimum(1.9 - dH, eb - 3.0), -9.)), 1.0)      # never thinner than 1.9 mm where 2.4 mm air is left (29 Dec: a hole beside her arm)
keep = np.minimum(keep, zs[:, None, None] - 53.3)
E = edt(W & (keep > 0)) * R > .75; op = edt(~E) * R < 1.05; bad = (W & (keep > 0)) & ~op & (edt(~BW) * R < 7) & (zs[:, None, None] < 79); q, nq = cn.label(cp.asarray(W & (keep > 0) & ~bad)); s = cp.asnumpy(cp.bincount(q.ravel())); s[0] = 0; bad |= (W & (keep > 0)) & (cp.asnumpy(q) != s.argmax()); print('thin hair taken off', round(bad.sum() * R**3, 1), 'mm3'); keep = np.minimum(keep, gaussian_filter(np.where(bad, -1., 1.), 1.0))
def solid(F):
    F = np.pad(F, 1, constant_values=-1.); p, g, *_ = marching_cubes(F, 0.); p = (p[:, ::-1] - 1 + .5) * R + lo; m = mf.Manifold(mf.Mesh(p.astype(np.float32), g[:, ::-1].astype(np.uint32))); m = m if m.volume() > 0 else mf.Manifold(mf.Mesh(p.astype(np.float32), g.astype(np.uint32))); assert m.volume() > 0, m.status(); return m.simplify(.02)
k80 = int((80 - lo[2]) / R); top = mf.Manifold.cube((48.5, 60, 60)).translate((-42, -30, 79.5)); hairzone = solid(np.where(np.arange(nz)[:, None, None] < k80, -sd, -1.)) + top; keepzone = solid(np.where(np.arange(nz)[:, None, None] < k80, keep, -1.)) + top; print('fields', round(time.time() - t0), 's', hairzone.num_tri(), keepzone.num_tri())
def smooth(m, reach=2.4, n=140):
    """the step where the new back meets the old dress goes: only near that seam and on the new back, never at skin or bag"""
    from scipy.spatial import cKDTree; import scipy.sparse as sp
    v, f, l, new = P.out(m); l = fb(v[f].mean(1), l, new); e = np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]; A = sp.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (len(v),) * 2).tocsr(); A.data[:] = 1; d = np.asarray(A.sum(1)).ravel()
    nv = np.zeros(len(v), bool); nv[f[new].ravel()] = True; ov = np.zeros(len(v), bool); ov[f[~new].ravel()] = True; seam = v[nv & ov]; w = np.clip(1.6 - cKDTree(seam).query(v)[0] / reach, 0, 1); w[nv] = np.maximum(w[nv], .5); other = np.zeros(len(v), bool); other[f[l != 4].ravel()] = True; w *= np.clip((cKDTree(v[other]).query(v)[0] - .25) / .8, 0, 1); a = v.copy()
    for k in range(n): v = v + (w * (.5 if k % 2 == 0 else -.51 if k < n * .5 else 0))[:, None] * (A @ v / d[:, None] - v)
    print('   dress back smoothed, largest move', round(np.linalg.norm(v - a, axis=1).max(), 2), 'mm'); return P.add(v, f, l)
def fb(c, l, new): l = l.copy(); l[(l == 1) & (c[:, 1] > -6) & (c[:, 0] > -41.5)] = 4; return l
co = seat.collar(CX, CY, ZT, SINK)      # the wall round the neck hole: skin in front (under her chin), hair colour behind, with a clean edge
P = Paint(); m = P.add(v, f, l); body = smooth(biggest(m - P.solid(hairzone, 4))) - P.solid(seat.neck_shape('w', .15, 12), 4); head = biggest((m ^ P.solid(keepzone, 1)) - P.solid(seat.pocket(CX, CY, 76.5, ZT), 1)) + P.solid(co.trim_by_plane((0, -1, 0), 3.2), 0) + P.solid(co.trim_by_plane((0, 1, 0), -3.21), 1); print('cut', round(time.time() - t0), 's')
def save(name, m, fix):
    v, f, l, new = P.out(m); l = fix(v[f].mean(1), l, new); np.savez(D + name, v=v, f=f, l=l, new=new); print(name, len(f), 'faces', round(m.volume() / 1000, 2), 'cm3', [round(x, 1) for x in m.bounding_box()])
def fh(c, l, new): l = l.copy(); l[(l == 4) & ~((c[:, 1] < -8) & (c[:, 2] > 79.5) & ~new)] = 1; l[~new & (l == 0) & (c[:, 1] > -1) & (c[:, 2] < 79)] = 1; l[new & (c[:, 1] < -3.2) & (c[:, 2] < 79.5) & (np.hypot(c[:, 0] - CX, c[:, 1] - CY) < 10.35)] = 0; l[new & (c[:, 1] < -3.2) & (c[:, 2] < 84) & (np.hypot(c[:, 0] - CX, c[:, 1] - CY) > 9.3) & (np.hypot(c[:, 0] - CX, c[:, 1] - CY) < 12.5)] = 0; return l
save('w_body.npz', body, fb); save('w_neck.npz', P.solid(seat.neck_part('w'), 0), lambda c, l, n: l); save('w_head.npz', head, fh); print('air between head and body', round(head.simplify(.05).min_gap(body.simplify(.05), 6), 2), 'mm', round(time.time() - t0), 's')
