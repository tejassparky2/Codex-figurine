"""Mom for the reprint: Tripo's broken forearm + hand is taken off her hip, the shorts under it are closed, and a whole arm goes round dad's back
(her own sculpted hand turned 90 deg, a smooth forearm from her own elbow).  -> mom2.npz (v, f, l, cap, protect)"""
import sys, numpy as np, scipy.sparse as sp, manifold3d as m3
from scipy.sparse.csgraph import connected_components as cc
from scipy.spatial import cKDTree, Delaunay
from scipy.interpolate import RBFInterpolator
from skimage.measure import marching_cubes
import arm_pieces as A; nd = A.nd
G = A.G; O = A.O; z = np.load(A.J / 'parts5/mom.npz'); V = z['v'].astype(float); F = z['f'].astype(np.int64); L = z['l'].copy(); X = {k: z[k] for k in ('cap', 'protect')}
def arm_faces():
    C = V[F].mean(1); m = L == 0; f = F[m]; e = np.r_[f[:, [0, 1]], f[:, [1, 2]]]; c = cc(sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(V),) * 2), directed=False)[1]
    k = c[f[np.argmin(np.linalg.norm(C[m] - [10, 10, 55], axis=1)), 0]]; return m & (c[F[:, 0]] == k)
def ccw(Q): R_ = np.roll(Q, -1, 0); return (Q[:, 0] * R_[:, 1] - Q[:, 1] * R_[:, 0]).sum() > 0
def inpoly(P, q):
    a, b = P, np.roll(P, -1, 0); x, y = q[:, 0][:, None], q[:, 1][:, None]; c = (a[:, 1] > y) != (b[:, 1] > y)
    with np.errstate(divide='ignore', invalid='ignore'): t = x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1]) + a[:, 0]
    return (c & t).sum(1) % 2 == 1
def refine(Q, D, m, h=.3):
    """split every inner edge longer than h (outline edges stay), relax the new points"""
    P = Q.copy(); out = {tuple(sorted((i, (i + 1) % m))) for i in range(m)}
    for _ in range(9):
        E = np.sort(np.r_[D[:, [0, 1]], D[:, [1, 2]], D[:, [2, 0]]], 1); U, inv = np.unique(E, axis=0, return_inverse=True); inv = inv.reshape(3, -1).T; ln = np.linalg.norm(P[U[:, 0]] - P[U[:, 1]], axis=1); mk = (ln > h) & np.array([tuple(e) not in out for e in U.tolist()])
        if not mk.any(): break
        mid = np.full(len(U), -1); mid[mk] = len(P) + np.arange(mk.sum()); P = np.r_[P, P[U[mk]].mean(1)]; T = []
        for (a, b, c), (x, y, w) in zip(D.tolist(), mid[inv].tolist()):
            for _ in range(3):                                         # rotate so that a marked edge comes first
                if x >= 0 and not (w >= 0 and y < 0): break
                a, b, c, x, y, w = b, c, a, y, w, x
            if x < 0: T.append((a, b, c))
            elif y < 0 and w < 0: T += [(a, x, c), (x, b, c)]
            elif w < 0: T += [(x, b, y), (a, x, c), (x, y, c)]
            else: T += [(a, x, w), (x, b, y), (w, y, c), (x, y, w)]
        D = np.array(T)
        A_ = sp.coo_matrix((np.ones(3 * len(D)), (np.r_[D[:, 0], D[:, 1], D[:, 2]], np.r_[D[:, 1], D[:, 2], D[:, 0]])), shape=(len(P),) * 2); A_ = ((A_ + A_.T) > 0).astype(float).tocsr(); dg = np.asarray(A_.sum(1)).ravel()
        for _ in range(3): R_ = (A_ @ P) / dg[:, None]; R_[:m] = P[:m]; P = R_
    return P, D
def close(V, F, L, X, arm, skin=5):
    """delete the arm faces, close every hole with a thin-plate patch that carries on the cloth around it"""
    keep = ~arm; Fk = F[keep]; he = {(a, b) for a, b in np.r_[Fk[:, [0, 1]], Fk[:, [1, 2]], Fk[:, [2, 0]]].tolist()} if False else None
    E = np.r_[Fk[:, [0, 1]], Fk[:, [1, 2]], Fk[:, [2, 0]]]; n = len(V); k = E[:, 0] * n + E[:, 1]; r = E[:, 1] * n + E[:, 0]; op = E[~np.isin(k, r)]     # directed open edges
    nx = {b: a for a, b in op.tolist()}; loops = []; left = set(nx)
    while left:
        s = left.pop(); q = [s]; c = nx[s]
        while c != s: q.append(c); left.discard(c); c = nx[c]
        loops.append(np.array(q))
    Ln = L[keep]; Xn = {a: b[keep] for a, b in X.items()}; C = V[Fk].mean(1); add_f = []; V2 = [V]; nv = len(V); used = np.unique(Fk); T = cKDTree(V[used])
    for q in loops:
        P = V[q]; c = P.mean(0); w = np.linalg.svd(P - c, full_matrices=False)[2]; s2, u2, nn = w; uv = lambda p: np.c_[(p - c) @ s2, (p - c) @ u2]; Q = uv(P)
        ring = used[np.unique(np.concatenate(T.query_ball_point(P, 1.6)))]; ring = np.setdiff1d(ring, q); rp = V[ring]; h = (rp - c) @ nn; ok = np.abs(h) < 2.5
        rng = np.random.default_rng(0); i = rng.permutation(np.flatnonzero(ok))[:1500]; f = RBFInterpolator(np.r_[uv(rp[i]), Q[::2]], np.r_[h[i], ((P - c) @ nn)[::2]], kernel='thin_plate_spline', smoothing=.05)
        m = len(q); D = np.asarray(m3.triangulate([Q if ccw(Q) else Q[::-1]], 1e-9)).astype(np.int64); D = D if ccw(Q) else (m - 1 - D)[:, ::-1]
        pts, D = refine(Q, D, m); be = {tuple(sorted(e)) for e in np.r_[D[:, [0, 1]], D[:, [1, 2]], D[:, [2, 0]]].tolist()}; miss = sum(tuple(sorted((i, (i + 1) % m))) not in be for i in range(m)); g = pts[m:]
        ids = np.r_[q, nv + np.arange(len(g))]; new = c + g[:, :1] * s2 + g[:, 1:] * u2 + f(g)[:, None] * nn; V2.append(new); nv += len(g); D = ids[D]
        W = np.concatenate(V2); fn = np.cross(W[D[:, 1]] - W[D[:, 0]], W[D[:, 2]] - W[D[:, 0]]); 
        de = {(a, b) for a, b in np.r_[D[:, [0, 1]], D[:, [1, 2]], D[:, [2, 0]]].tolist()}; same = sum((int(q[i]), int(q[(i + 1) % m])) in de for i in range(m)); D = D if same > m / 2 else D[:, ::-1]
        lab = Ln[cKDTree(C).query(W[D].mean(1))[1]]; lab = np.where((lab == 0), skin, lab); print('hole', m, 'edges, patch', len(D), 'faces, boundary edges missed', miss, 'labels', np.bincount(lab)); add_f.append((D, lab))
    V = np.concatenate(V2); F = np.concatenate([Fk] + [a for a, _ in add_f]); L = np.concatenate([Ln] + [b.astype(Ln.dtype) for _, b in add_f]); k = len(F) - len(Fk); X = {a: np.r_[b, np.zeros(k, b.dtype)] for a, b in Xn.items()}; return V, F, L, X
def relax(V, F, seeds, R, it, fixed=None):
    """even out the clay within R mm of the seed points (full strength at the seeds, nothing at R)"""
    d = cKDTree(seeds).query(V, distance_upper_bound=R * 1.5, workers=-1)[0]; w = np.clip(1 - d / R, 0, 1); w = w * w * (3 - 2 * w); w[~np.isfinite(d)] = 0
    if fixed is not None: w[fixed] = 0
    a = np.flatnonzero(d < R * 1.5); idx = np.full(len(V), -1); idx[a] = np.arange(len(a)); f = F[(idx[F] >= 0).any(1)]; n = len(V); A_ = sp.coo_matrix((np.ones(3 * len(f)), (np.r_[f[:, 0], f[:, 1], f[:, 2]], np.r_[f[:, 1], f[:, 2], f[:, 0]])), shape=(n, n)).tocsr(); A_ = ((A_ + A_.T) > 0).astype(float).tocsr()[a]; dg = np.asarray(A_.sum(1)).ravel(); V = V.copy(); V0 = V.copy()
    for _ in range(it): m = (A_ @ V) / np.maximum(dg, 1)[:, None]; V[a] += (w[a] * .6)[:, None] * (m - V[a])
    print('relaxed', (w > 0).sum(), 'points, moved up to %.2f mm' % np.linalg.norm(V - V0, axis=1).max()); return V
AX0 = np.array([8., 12., 88.]); AXU = np.array([-.152, .829, -.539]); AXU /= np.linalg.norm(AXU)
def upper_faces():
    """skin faces of her upper arm (the piece the broken forearm hung on)"""
    C = V[F].mean(1); m = L == 0; f = F[m]; e = np.r_[f[:, [0, 1]], f[:, [1, 2]]]; c = cc(sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(V),) * 2), directed=False)[1]
    return m & (c[F[:, 0]] == c[f[np.argmin(np.linalg.norm(C[m] - [6.4, 27, 82], axis=1)), 0]])
def new_arm():
    """her OWN sculpted hand turned round dad's back (owner 2026-12-22: "Even mom's same like this"; the open hand copied from dad's was refused)"""
    m = arm_faces(); dg = A.Grid((3, 16, 3, 17, 47, 62)); o = dg.inside(V, F); C = V[F].mean(1); near = ((C > [0, 0, 44]) & (C < [19, 20, 65])).all(1); P = dg.pts(); t = m[near][cKDTree(C[near]).query(P[o], workers=-1)[1]]; od = np.zeros_like(o); od[o] = t
    lab, n = nd.label(od); od = lab == 1 + np.argmax(nd.sum(od, lab, range(1, n + 1))); ds = nd.gaussian_filter(A.exact(A.sdf(od), P, V, F, m & near), 1.3)
    c0 = np.array(PRM['c0']); E = np.array(PRM['E']); g = A.Grid(PRM['box']); Q = g.pts(); a, b = np.radians(PRM['yaw']), np.radians(PRM['roll'])
    q = Q - E; x = q[..., 0] * np.cos(a) + q[..., 1] * np.sin(a); y = -q[..., 0] * np.sin(a) + q[..., 1] * np.cos(a); zz = q[..., 2]; x, zz = x * np.cos(b) + zz * np.sin(b), -x * np.sin(b) + zz * np.cos(b)
    q = np.stack([c0[0] - zz, c0[1] + y, c0[2] + x]); H = nd.map_coordinates(ds, [(q[i] - dg.ax[i][0]) / G for i in range(3)], order=3, mode='nearest'); zd = c0[2] + x
    def back(h):
        k = int((h - dg.ax[2][0]) / G); i, j = np.nonzero(od[:, :, k]); cx, cy = dg.ax[0][i].mean(), dg.ax[1][j].mean(); r = np.sqrt(len(i) * G * G / np.pi); X_, Y_, Z_ = h - c0[2], cy - c0[1], c0[0] - cx; X_, Z_ = X_ * np.cos(b) - Z_ * np.sin(b), X_ * np.sin(b) + Z_ * np.cos(b)
        return tuple(E + [X_ * np.cos(a) - Y_ * np.sin(a), X_ * np.sin(a) + Y_ * np.cos(a), Z_]), r
    a0, a1 = PRM['wz']; (w1, r1), (w2, r2), (w3, r3) = back(a1), back((a0 + a1) / 2), back(a0 - .6); print('wrist', np.round(w1, 1), round(r1, 2), np.round(w3, 1), round(r3, 2))
    T = A.tube(Q, PRM['path'] + [w1, w2, w3], PRM['rad'] + [r1, r2, r3]); D = np.where(zd > a1, T, A.loft(H, T, zd, a0, a1)); wc = (np.array(w1) + w2) / 2; D = A.soften(D, Q, wc, PRM['soft'][0], PRM['soft'][1])
    # her own upper arm runs over into the new arm above the elbow (its lumpy end is gone)
    o = g.inside(V, F); C = V[F].mean(1); um = upper_faces(); near = np.linalg.norm(C - [7, 20, 83], axis=1) < 14; od = np.zeros_like(o); od[o] = um[near][cKDTree(C[near]).query(Q[o], workers=-1)[1]]; U = nd.gaussian_filter(A.exact(A.sdf(od), Q, V, F, um & near), 1.); s = (Q - AX0) @ AXU
    s0, s1 = PRM['up']; D = np.where(s < s1, A.loft(U, D, s, s0, s1) + np.interp(s, [4.8, 7., 8.6, 11.], [.5, -.15, -.15, 0]).astype(D.dtype), D); D = np.maximum(D, PRM['ucut'] - 3 - s)
    S = A.sdf(g.inside(*A.PARTS['dad'][:2])) - PRM['gap']; block = S < 0; ahead = np.flip(np.maximum.accumulate(np.flip(block, 1), 1), 1); D = np.maximum(D, -S); D[ahead] = np.maximum(D[ahead], .5)
    o = D < 0; e = nd.distance_transform_edt(o) * G > .4; o2 = o & (nd.distance_transform_edt(~e) * G <= .45); lab, n = nd.label(o2); o2 = lab == 1 + np.argmax(nd.sum(o2, lab, range(1, n + 1))); D = np.where(o & ~o2, .05, D); D = nd.gaussian_filter(D, 1.)
    v, f, _, _ = marching_cubes(np.pad(D, 1, constant_values=5.), 0.); v = (v - 1) * G + [q[0] for q in g.ax]
    if np.einsum('ij,ij->i', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum() < 0: f = f[:, ::-1]
    return v, f
PRM = dict(c0=[9.8, 9.6, 58.], E=[-8.0, 18.3, 79.5], yaw=0., roll=0., wz=(55.2, 58.6), gap=.25, box=(-24, 17, 8, 34, 68, 96), up=(8., 12.), ucut=7.8,
           path=[(8.9, 15.7, 85.8), (7.2, 19.4, 83.4), (5.0, 23.0, 80.9), (1.4, 23.7, 79.1), (-3.2, 21.4, 79.0)], rad=[4.5, 4.75, 4.75, 4.3, 3.7], soft=(4.4, 10), spots=[(8.5, 87.2, 1.6, 150), (7.2, 87.2, 1.6, 150), (-13.5, 75.3, 1.3, 40), (-13.0, 75.6, 1.3, 40)])
if __name__ == '__main__' and '--arm' in sys.argv: v, f = new_arm(); np.savez(O / 'mom_arm.npz', v=v.astype('f4'), f=f.astype('i4'), l=np.zeros(len(f), np.uint8))
elif __name__ == '__main__':
    V1, F1, L1, X1 = close(V, F, L, X, arm_faces()); uf = np.zeros(len(F1), bool); C1 = V1[F1].mean(1); k = cKDTree(V[F].mean(1)); d, q = k.query(C1); uf = (d < 1e-6) & upper_faces()[q] & ((C1 - AX0) @ AXU > PRM['ucut']); V1, F1, L1, X1 = close(V1, F1, L1, X1, uf, 0); e = np.sort(np.r_[F1[:, [0, 1]], F1[:, [1, 2]], F1[:, [2, 0]]], 1); print('open edges after closing', (np.unique(e, axis=0, return_counts=True)[1] != 2).sum())
    np.savez(O / 'mom_body.npz', v=V1.astype('f4'), f=F1.astype('i4'), l=L1)
    v, f = new_arm(); np.savez(O / 'mom_arm.npz', v=v.astype('f4'), f=f.astype('i4'), l=np.zeros(len(f), np.uint8)); i = m3.Manifold.reserve_ids(2)
    mk = lambda v, f, i: m3.Manifold(m3.Mesh(run_index=np.array([0, 3 * len(f)], 'u4'), run_original_id=np.array([i], 'u4'), vert_properties=np.ascontiguousarray(v.astype('f4')), tri_verts=np.ascontiguousarray(f.astype('u4')), face_id=np.arange(len(f), dtype='u4')))
    M, N = mk(V1, F1, i), mk(v, f, i + 1); print(M.status(), N.status()); U = M + N; print('bodies', len(U.decompose()), [round(q.volume(), 1) for q in U.decompose()][:4], 'overlap of arm and body mm3 %.1f' % (M ^ N).volume())
    o = U.to_mesh(); r = np.asarray(o.run_index) // 3; vo = np.asarray(o.vert_properties)[:, :3]; fo = np.asarray(o.tri_verts).astype('i4'); fid = np.asarray(o.face_id).astype('i8'); l = np.zeros(len(fo), L.dtype); xs = {k: np.zeros(len(fo), b.dtype) for k, b in X1.items()}
    for a, b, q in zip(r[:-1], r[1:], np.asarray(o.run_original_id)):
        if q == i: l[a:b] = L1[fid[a:b]]; [xs[k].__setitem__(slice(a, b), X1[k][fid[a:b]]) for k in xs]
    src = np.zeros(len(fo), bool)
    for a, b, q in zip(r[:-1], r[1:], np.asarray(o.run_original_id)): src[a:b] = q == i + 1
    vi = np.intersect1d(np.unique(fo[src]), np.unique(fo[~src])); vo = vo.astype(float); print('seam points', len(vi)); np.savez(O / 'mom_union.npz', v=vo, f=fo, l=l); locked = np.unique(fo[l != 0])
    vo = relax(vo, fo, vo[vi], 3.0, 200, locked)
    for x, z_, R, it in PRM['spots']:                                 # last small nicks seen from behind (x, z), nearest surface to the viewer
        k = np.flatnonzero((np.abs(vo[:, 0] - x) < .5) & (np.abs(vo[:, 2] - z_) < .4) & (vo[:, 1] > 8)); k = k[vo[k, 1] > vo[k, 1].max() - .8]; vo = relax(vo, fo, vo[k], R, it, locked)
    patch = V1[len(V):]; box = [np.unique(fo[l == q]) for q in (5, 1)]; keepv = np.setdiff1d(np.arange(len(vo)), box[0]); keepv = np.r_[keepv, np.intersect1d(box[0], box[1])]; vo = relax(vo, fo, patch, 1.5, 150, keepv)
    e = np.sort(np.r_[fo[:, [0, 1]], fo[:, [1, 2]], fo[:, [2, 0]]], 1); print('open edges', (np.unique(e, axis=0, return_counts=True)[1] != 2).sum(), 'faces', len(fo)); np.savez(O / 'mom2.npz', v=vo, f=fo, l=l, **xs)
