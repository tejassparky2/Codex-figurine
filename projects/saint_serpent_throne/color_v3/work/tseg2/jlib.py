"""tseg2 shared: height-field joints along any direction d (front part leaves along +d), min-cut optimised
(scripts/joint_minwall.py), normal-offset clearance that fades to RIM at the visible outline, exact booleans with labels."""
import sys, time, os
import numpy as np, manifold3d as m3
from scipy import ndimage
from scipy.spatial import cKDTree
sys.path[:0] = ["..", "../tools", "../../../../../scripts", "../../../../../scripts/f1"]
import pal, meshops, joint_minwall as jm
def rot(d):
    d = np.asarray(d, float); d = d / np.linalg.norm(d); a = np.array([1.0, 0, 0]) if abs(d[0]) < 0.95 else np.array([0, 0, 1.0])
    if np.allclose(d, [0, -1, 0]): return np.eye(3)
    u = a - d * (a @ d); u /= np.linalg.norm(u); y = -d; w = np.cross(u, y); return np.stack([u, y, w])      # rows; local = R @ p
def mk(v, f, fid=None):
    kw = {} if fid is None else {"face_id": np.array(fid, np.uint32, order="C")}
    return m3.Manifold(m3.Mesh(vert_properties=np.array(v, np.float32, order="C"), tri_verts=np.array(f, np.uint32, order="C"), **kw))
def oid(M): return int(np.asarray(M.to_mesh().run_original_id)[0])
def to_np(M, ids):
    """v, f, src (index into ids of the mesh each face comes from, -1 other), fid"""
    o = M.to_mesh(); v = np.asarray(o.vert_properties)[:, :3].astype(float); f = np.asarray(o.tri_verts).astype(np.int64); fid = np.asarray(o.face_id).astype(np.int64)
    orig = np.repeat(np.asarray(o.run_original_id).astype(np.int64), np.diff(np.asarray(o.run_index).astype(np.int64)) // 3); s = np.full(len(f), -1)
    for k, i in enumerate(ids): s[orig == i] = k
    return v, f, s, fid
np.seterr(invalid="ignore")
def bounds(c, ny, front, back, xs, zs, gap=0.15, deep=1.3):
    """lo/hi per node from the outer faces that must stay on the front / back part (4-node rule of r9_joint.py v5)"""
    G = xs[1] - xs[0]; NX, NZ = len(xs), len(zs); ix = np.floor((c[:, 0] - xs[0]) / G).astype(int); iz = np.floor((c[:, 2] - zs[0]) / G).astype(int)
    ok = (ix >= 0) & (ix < NX) & (iz >= 0) & (iz < NZ); a = front & ok; b = back & ok
    S = np.full((NX, NZ), -np.inf); np.maximum.at(S, (ix[a], iz[a]), c[a, 1]); P = np.full((NX, NZ), np.inf); np.minimum.at(P, (ix[b], iz[b]), c[b, 1])
    S4 = ndimage.maximum_filter(S, size=2, origin=0, mode="nearest"); P4 = ndimage.minimum_filter(P, size=2, origin=0, mode="nearest")
    conf = S4 + 2 * gap > P4; room = np.where(np.isfinite(S4) & np.isfinite(P4), np.maximum((P4 - S4) / 2, gap), np.inf)
    # `deep` mm of own material behind a face that has it behind (front part: faces looking forward; back part: faces looking back)
    def ext(sel, op, fill, filt):
        m = np.full((NX, NZ), fill); op.at(m, (ix[sel], iz[sel]), c[sel, 1]); return filt(m, size=2, origin=0, mode="nearest")
    Sf = ext(a & (ny < -0.35), np.maximum, -np.inf, ndimage.maximum_filter); Pb = ext(b & (ny > 0.35), np.minimum, np.inf, ndimage.minimum_filter)
    lo = np.where(np.isfinite(S4), S4 + gap, -np.inf); hi = np.where(np.isfinite(P4), P4 - gap, np.inf)
    nP = ndimage.minimum_filter(P4, 3); nS = ndimage.maximum_filter(S4, 3)                       # only where the other part shows no face near: flaps of colour on the other part's wall
    lo = np.where(np.isfinite(Sf) & ~np.isfinite(nP), np.maximum(lo, Sf + deep), lo); hi = np.where(np.isfinite(Pb) & ~np.isfinite(nS), np.minimum(hi, Pb - deep), hi)
    # conflict nodes (the outline runs through the cell): the node's own nearest cell decides; still both -> the larger area
    jx = np.rint((c[:, 0] - xs[0]) / G).astype(int); jz = np.rint((c[:, 2] - zs[0]) / G).astype(int); ok = (jx >= 0) & (jx < NX) & (jz >= 0) & (jz < NZ); a = front & ok; b = back & ok
    S1 = np.full((NX, NZ), -np.inf); np.maximum.at(S1, (jx[a], jz[a]), c[a, 1]); P1 = np.full((NX, NZ), np.inf); np.minimum.at(P1, (jx[b], jz[b]), c[b, 1])
    nf = np.zeros((NX, NZ)); np.add.at(nf, (jx[a], jz[a]), 1); nb = np.zeros((NX, NZ)); np.add.at(nb, (jx[b], jz[b]), 1)
    l1 = np.where(np.isfinite(S1), S1 + 0.05, -np.inf); h1 = np.where(np.isfinite(P1), P1 - 0.05, np.inf); both = l1 > h1
    l1 = np.where(both & (nb > nf), -np.inf, l1); h1 = np.where(both & (nb <= nf), np.inf, h1)
    return np.where(conf, l1, lo), np.where(conf, h1, hi), conf
def sheet(xs, zs, h, yfront, N=None, on=None):
    """closed solid {y < h} down to the plane y = yfront, sheet vertices first (NX*NZ).  N = node positions (snapped), on = nodes lying on the
    outline: each cell takes the diagonal that joins two outline nodes (else the one with the smaller y step), so the seam follows the outline"""
    NX, NZ = len(xs), len(zs); XX, ZZ = np.meshgrid(xs, zs, indexing="ij"); T = (np.stack([XX, h, ZZ], -1) if N is None else N).reshape(-1, 3); idx = np.arange(NX * NZ).reshape(NX, NZ)
    a0, a1, a2, a3 = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
    if on is None: fl = np.zeros(len(a0), bool)
    else:
        o = on.ravel(); d02, d13 = o[a0] & o[a2], o[a1] & o[a3]; y = T[:, 1]; st = np.abs(y[a1] - y[a3]) < np.abs(y[a0] - y[a2]); fl = np.where(d02 == d13, d02 & st, d13)
    Ft = np.r_[np.where(fl[:, None], np.c_[a0, a3, a1], np.c_[a0, a2, a1]), np.where(fl[:, None], np.c_[a1, a3, a2], np.c_[a0, a3, a2])]                      # normal +y
    rim = np.r_[idx[:, 0], idx[-1, 1:], idx[-2::-1, -1], idx[0, -2:0:-1]]; n = NX * NZ; B = T[rim].copy(); B[:, 1] = yfront; m = len(rim); ctr = np.array([[xs.mean(), yfront, zs.mean()]])
    r0, r1 = np.arange(m), (np.arange(m) + 1) % m; Fs = np.r_[np.c_[rim[r0], rim[r1], n + r1], np.c_[rim[r0], n + r1, n + r0], np.c_[n + r0, n + r1, np.full(m, n + m)]]
    return np.r_[T, B, ctr], np.r_[Ft, Fs], n
def solid(v, f):
    M = mk(v, f)
    return M if M.volume() > 0 else mk(v, f[:, ::-1])
def rim_points(V, F, own, A, B, step=0.08):
    """points every `step` mm on the mesh edges between faces owned by A (list) and B (list): the visible outline"""
    e = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); o2 = np.tile(own, 3); k = e[:, 0].astype(np.int64) * len(V) + e[:, 1]; o = np.argsort(k, kind="stable"); k = k[o]; s = np.flatnonzero(k[1:] == k[:-1]); x, y = o2[o[s]], o2[o[s + 1]]
    m = (np.isin(x, A) & np.isin(y, B)) | (np.isin(x, B) & np.isin(y, A)); E = e[o[s[m]]]; p, q = V[E[:, 0]], V[E[:, 1]]; n = np.maximum(1, np.ceil(np.linalg.norm(q - p, axis=1) / step).astype(int)); i = np.repeat(np.arange(len(E)), n); t = (np.arange(len(i)) - np.repeat(np.cumsum(n) - n, n)) / n[i]
    return p[i] + (q - p)[i] * t[:, None]
def snap(xs, zs, h, P, lim=0.46):
    """sheet nodes within `lim` cell of the outline curve move onto it (same y or the closest y of the curve there)"""
    G = xs[1] - xs[0]; XX, ZZ = np.meshgrid(xs, zs, indexing="ij"); N = np.stack([XX, h, ZZ], -1); i = np.rint((P[:, 0] - xs[0]) / G).astype(int); k = np.rint((P[:, 2] - zs[0]) / G).astype(int)
    ok = (i > 0) & (i < len(xs) - 1) & (k > 0) & (k < len(zs) - 1); P, i, k = P[ok], i[ok], k[ok]; dx = P[:, 0] - xs[i]; dz = P[:, 2] - zs[k]; m = (np.abs(dx) < lim * G) & (np.abs(dz) < lim * G); P, i, k, dx, dz = (q[m] for q in (P, i, k, dx, dz))
    # columns where the curve runs along y: keep h if it lies inside the curve's y span
    y0 = np.full(h.shape, np.inf); y1 = np.full(h.shape, -np.inf); np.minimum.at(y0, (i, k), P[:, 1]); np.maximum.at(y1, (i, k), P[:, 1]); tgt = np.clip(h, y0, y1)
    cost = np.hypot(dx, dz) + 0.5 * np.abs(P[:, 1] - tgt[i, k]); o = np.argsort(-cost); N[i[o], k[o]] = P[o]; done = np.zeros(h.shape, bool); done[i, k] = True; return N, done
def offset_nodes(xs, zs, N, c, lim=0.475):
    """nodes moved by c mm against the sheet normal (into the front part); total lateral shift < lim cell: single-valued"""
    G = xs[1] - xs[0]; n = np.zeros_like(N); a, b, d, e = N[:-1, :-1], N[1:, :-1], N[1:, 1:], N[:-1, 1:]
    for (p, q, r, idx) in ((a, d, b, ((0, 0), (1, 1), (1, 0))), (a, e, d, ((0, 0), (0, 1), (1, 1)))):
        t = np.cross(q - p, r - p); t /= np.maximum(np.linalg.norm(t, axis=-1, keepdims=True), 1e-12)
        for i, k in idx: n[i:n.shape[0] - 1 + i, k:n.shape[1] - 1 + k] += t
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12); Q = N - c[..., None] * n; XX, ZZ = np.meshgrid(xs, zs, indexing="ij"); Q[..., 0] = np.clip(Q[..., 0], XX - lim * G, XX + lim * G); Q[..., 2] = np.clip(Q[..., 2], ZZ - lim * G, ZZ + lim * G); return Q
def micro_clean(v, f, tol=0.003, rounds=6):
    """slicer-safe mesh: collapse edges shorter than `tol` mm (link condition: stays manifold), then part vertices that still weld together
    at 0.1 um but are not joined.  -> v, f, index of the kept faces (for the per-face arrays)"""
    v = np.array(v, float); f = np.array(f, np.int64); src = np.arange(len(f)); rep = []
    for _ in range(rounds):
        e = np.sort(np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1); L = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1); r4 = np.round(v, 4); sh = e[(L < tol) | (r4[e[:, 0]] == r4[e[:, 1]]).all(1)]; sh = np.unique(sh, axis=0)
        # needle faces: collapse their shortest edge too when the height is < tol / 3
        if not len(sh): break
        touch = np.zeros(len(v), bool); touch[sh] = True; near = touch[f].any(1); nb = np.zeros(len(v), bool); nb[f[near].ravel()] = True; fi = np.flatnonzero(nb[f].any(1)); VF = {}
        for i in fi:
            for x in f[i]: VF.setdefault(int(x), set()).add(int(i))
        dead = set(); done = 0
        for a, b in sh.tolist():
            if a not in VF or b not in VF: continue
            sh_f = VF[a] & VF[b]
            if len(sh_f) != 2: continue
            na = {int(x) for i in VF[a] for x in f[i]} - {a, b}; nb_ = {int(x) for i in VF[b] for x in f[i]} - {a, b}; opp = {int(x) for i in sh_f for x in f[i]} - {a, b}
            if (na & nb_) != opp or len(opp) != 2: continue
            for i in sh_f:
                dead.add(i)
                for x in f[i]: VF[int(x)].discard(i)
            for i in VF[b]: f[i][f[i] == b] = a; VF[a].add(i)
            VF.pop(b); done += 1
        keep = np.ones(len(f), bool); keep[list(dead)] = False; f = f[keep]; src = src[keep]; rep.append(done)
        if not done: break
    used, inv = np.unique(f, return_inverse=True); v = v[used]; f = inv.reshape(-1, 3)
    for _ in range(4):
        pr = cKDTree(v).query_pairs(0.0004, output_type="ndarray"); dup = np.unique(pr)          # vertices the slicer may weld (the export shifts them, so a plain rounding test is not enough)
        if not len(dup): break
        ds = set(dup.tolist()); m = np.isin(f, dup).any(1); acc = {}
        for t in f[m].tolist():
            for x in t:
                if x in ds: acc.setdefault(x, []).extend(y for y in t if y != x)
        for x, ys in acc.items():
            g = v[ys].mean(0) - v[x]; v[x] += g / max(np.linalg.norm(g), 1e-9) * 0.0012
    return v, f, src, rep
