"""Heightfield glue joint with a minimum wall on BOTH sides (RULES 8.9: strong by default, hidden from the front).

A split along a heightfield y = h(x, z) (part A = solid n {y < h}, part B = solid n {y > h}) always slides apart
along +y.  A joint that was only fitted between the two outer surfaces runs, here and there, just UNDER an outer
surface (a ramp between two grid rows under a coil top, a robe fold, the back of an arm) and slices a 0.3-1 mm
shelf off: thin on one part, and a matching thin lip on the other.  Local repairs (push the column, node targets,
moving voxel shelves) move the ramp to the next cell or break the slide (saint r8, 2026-12-15: 5 methods failed).

This tool finds the WHOLE joint at once as a minimum cut (Ishikawa graph: one chain of nodes per column, exact):
  cost = sum over joint area of  w(depth)        depth = distance to the solid's outer surface
         w = K   inside the solid, nearer than `wall` to the surface   (a joint parallel to the surface is dear,
         w = 1   deep inside the solid                                  a perpendicular crossing is cheap)
         w = eps in air                                                 (free: nothing is cut there)
       + Cs x area of `soft` faces that end on the far side (faces that prefer part A but may move, e.g. hidden ones;
         `soft_far` the same for faces that prefer part B)
  hard: lo <= h <= hi per node (colour ownership), nodes outside `free` keep h0.
The result is still a heightfield, so the slide is kept by construction.

Library:  h, rep = optimise(V, F, xs, zs, h0, lo, hi, free, ...)
          shallow_joint_area(V, F, xs, zs, h, wall)   -> mm2 of joint inside the solid nearer than `wall` to its surface
Selftest: python scripts/joint_minwall.py --selftest   (needs PyMaxflow, scipy; no mesh files)
"""
import sys, time
import numpy as np
from scipy.spatial import cKDTree

INF = 1e9


def column_crossings(V, F, xs, zs, jitter=1.3e-5):
    """Crossings of the lines (x_i, *, z_k) with the triangles: arrays (i, k, y, s), s = +1 entering the solid along +y."""
    V = np.asarray(V, float); F = np.asarray(F, np.int64)
    G = xs[1] - xs[0]; x0 = xs[0] + jitter; z0 = zs[0] + jitter * 0.7
    P = V[F]; a, b, c = P[:, 0], P[:, 1], P[:, 2]
    n_y = (b[:, 2] - a[:, 2]) * (c[:, 0] - a[:, 0]) - (b[:, 0] - a[:, 0]) * (c[:, 2] - a[:, 2])   # y part of (b-a) x (c-a)
    lo_i = np.ceil((P[:, :, 0].min(1) - x0) / G).astype(int); hi_i = np.floor((P[:, :, 0].max(1) - x0) / G).astype(int)
    lo_k = np.ceil((P[:, :, 2].min(1) - z0) / G).astype(int); hi_k = np.floor((P[:, :, 2].max(1) - z0) / G).astype(int)
    lo_i = np.maximum(lo_i, 0); lo_k = np.maximum(lo_k, 0); hi_i = np.minimum(hi_i, len(xs) - 1); hi_k = np.minimum(hi_k, len(zs) - 1)
    ok = (hi_i >= lo_i) & (hi_k >= lo_k) & (np.abs(n_y) > 1e-14)
    out = []
    idx = np.flatnonzero(ok)
    si = (hi_i - lo_i)[idx]; sk = (hi_k - lo_k)[idx]
    for di in range(int(si.max()) + 1 if len(idx) else 0):
        m1 = si >= di
        for dk in range(int(sk[m1].max()) + 1 if m1.any() else 0):
            t = idx[m1 & (sk >= dk)]
            if not len(t): continue
            ii = lo_i[t] + di; kk = lo_k[t] + dk
            px = x0 + G * ii; pz = z0 + G * kk
            ax, az, bx, bz, cx, cz = a[t, 0], a[t, 2], b[t, 0], b[t, 2], c[t, 0], c[t, 2]
            d = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
            u = ((bz - cz) * (px - cx) + (cx - bx) * (pz - cz)) / d
            v = ((cz - az) * (px - cx) + (ax - cx) * (pz - cz)) / d
            w = 1 - u - v
            ins = (u >= 0) & (v >= 0) & (w >= 0)
            y = u * a[t, 1] + v * b[t, 1] + w * c[t, 1]
            out.append((ii[ins], kk[ins], y[ins], np.where(n_y[t][ins] < 0, 1, -1)))
    if not out: return (np.zeros(0, int),) * 2 + (np.zeros(0),) + (np.zeros(0, int),)
    return tuple(np.concatenate([o[q] for o in out]) for q in range(4))


def lattice(V, F, xs, zs, ys, wall):
    """inside[i, k, j] and depth[i, k, j] (distance to the surface, capped at wall + 1) at the points (x_i, y_j, z_k)."""
    NX, NZ, J = len(xs), len(zs), len(ys); dy = ys[1] - ys[0]
    ii, kk, y, s = column_crossings(V, F, xs, zs)
    jb = np.clip(np.ceil((y - ys[0]) / dy).astype(int), 0, J)          # first level at or after the crossing
    d = np.zeros((NX, NZ, J + 1), np.int32); np.add.at(d, (ii, kk, jb), s)
    inside = np.cumsum(d, 2)[:, :, :J] > 0
    P = np.asarray(V, float)[np.asarray(F, np.int64)]
    G = xs[1] - xs[0]
    lo = np.array([xs[0], ys[0], zs[0]]) - wall - 2; hi = np.array([xs[-1], ys[-1], zs[-1]]) + wall + 2
    cen = P.mean(1); near = np.all((cen > lo) & (cen < hi), 1)
    pts = np.concatenate([cen[near], P[near].reshape(-1, 3), 0.5 * (P[near][:, [0, 1, 2]] + P[near][:, [1, 2, 0]]).reshape(-1, 3)])
    depth = np.full((NX, NZ, J), wall + 1.0, np.float32)
    if inside.any() and len(pts):
        qi, qk, qj = np.nonzero(inside)
        dd = cKDTree(pts).query(np.c_[xs[qi], ys[qj], zs[qk]], distance_upper_bound=wall + 1.0, workers=-1)[0]
        depth[qi, qk, qj] = np.minimum(dd, wall + 1.0)
    return inside, depth


def _weights(inside, depth, wall, K, eps):
    return np.where(inside, np.where(depth < wall, K, 1.0), eps)


def shallow_joint_area(V, F, xs, zs, h, wall, dy=0.1, sel=None):
    """mm2 of joint (h) that lies inside the solid nearer than `wall` to its outer surface (the thin-wall measure this
    tool minimises; a perpendicular crossing of the surface adds about wall x its length)."""
    hh = h if sel is None else h[sel]
    ys = np.arange(np.floor(hh.min()) - 1, np.ceil(hh.max()) + 1 + dy, dy)
    inside, depth = lattice(V, F, xs, zs, ys, wall)
    sh = inside & (depth < wall); G = xs[1] - xs[0]
    j = np.clip(np.round((h - ys[0]) / dy).astype(int), 0, len(ys) - 1)
    flat = np.take_along_axis(sh, j[:, :, None], 2)[:, :, 0]
    if sel is not None: flat = flat & sel
    area = flat.sum() * G * G
    cs = np.cumsum(sh, 2)
    for ax in (0, 1):
        ja = j if ax == 0 else j; jn = np.roll(j, -1, ax)
        a_, b_ = np.minimum(ja, jn), np.maximum(ja, jn)
        both = np.minimum(cs, np.roll(cs, -1, ax))        # counts are only a proxy across two columns: use each, take the smaller
        n = np.take_along_axis(both, b_[:, :, None], 2)[:, :, 0] - np.take_along_axis(both, a_[:, :, None], 2)[:, :, 0]
        valid = np.ones_like(n, bool)
        if ax == 0: valid[-1, :] = False
        else: valid[:, -1] = False
        if sel is not None: valid &= sel | np.roll(sel, -1, ax)
        area += float((n * valid).sum()) * dy * G
    return float(area)


def optimise(V, F, xs, zs, h0, lo, hi, free, wall=1.5, dy=0.1, K=25.0, eps=0.02, yrange=None,
             soft=None, soft_far=None, Cs=5.0, verbose=False):
    """Minimum-cut heightfield.  xs, zs: node coordinates (uniform, same step).  h0, lo, hi, free: (NX, NZ) arrays
    (lo/hi may be -inf/inf).  soft = (i, k, y, area): faces that should stay on the y < h side, at cost Cs per mm2 when
    they do not; soft_far = the same for faces that should stay on the y > h side.  Nodes outside `free`, nodes with lo > hi and nodes whose h0 lies outside yrange keep h0.
    Returns h (NX, NZ) and a report dict."""
    import maxflow
    t0 = time.time(); xs = np.asarray(xs, float); zs = np.asarray(zs, float); G = xs[1] - xs[0]
    free = np.asarray(free, bool)
    fi, fk = np.nonzero(free)
    if not len(fi): return h0.copy(), {"free_nodes": 0}
    i0, i1 = max(fi.min() - 1, 0), min(fi.max() + 2, len(xs)); k0, k1 = max(fk.min() - 1, 0), min(fk.max() + 2, len(zs))
    sl = (slice(i0, i1), slice(k0, k1))
    H0 = np.asarray(h0, float)[sl]; LO = np.asarray(lo, float)[sl]; HI = np.asarray(hi, float)[sl]; FR = free[sl].copy()
    if yrange is None:
        yrange = (float(min(H0.min(), LO[np.isfinite(LO)].min() if np.isfinite(LO).any() else H0.min())) - 1.0,
                  float(max(H0.max(), HI[np.isfinite(HI)].max() if np.isfinite(HI).any() else H0.max())) + 1.0)
    ys = np.arange(yrange[0], yrange[1] + dy / 2, dy); J = len(ys)
    FR &= ~(LO > HI) & (H0 > ys[0] + dy) & (H0 < ys[-1] - dy)
    FR &= (np.maximum(LO, ys[0]) <= np.minimum(HI, ys[-1]))
    X, Z = xs[i0:i1], zs[k0:k1]; NX, NZ = len(X), len(Z)
    inside, depth = lattice(V, F, X, Z, ys, wall)
    w = _weights(inside, depth, wall, K, eps)
    rep = {"nodes": int(NX * NZ * J), "free_nodes": int(FR.sum()), "levels": J, "lattice_sec": round(time.time() - t0, 1)}
    # chain capacities: edge j -> j+1 means h = ys[j] + dy/2
    hm = ys[:-1] + dy / 2
    cap = (G * G * np.minimum(w[:, :, :-1], w[:, :, 1:])).astype(np.float64)
    if soft is not None and len(soft[0]):
        si, sk, sy, sa = soft; si = np.asarray(si) - i0; sk = np.asarray(sk) - k0
        m = (si >= 0) & (si < NX) & (sk >= 0) & (sk < NZ)
        hist = np.zeros((NX, NZ, J), np.float64)
        jb = np.clip(np.ceil((np.asarray(sy)[m] - hm[0]) / dy).astype(int), 0, J - 1)   # cut edges j < jb leave the face on the far side
        np.add.at(hist, (si[m], sk[m], jb), np.asarray(sa)[m] * Cs)
        above = np.cumsum(hist[:, :, ::-1], 2)[:, :, ::-1]               # sum over bins >= j
        cap += above[:, :, 1:] if J > 1 else 0                           # edge j is cut -> faces with bin > j are lost
    if soft_far is not None and len(soft_far[0]):                        # faces that prefer the y > h side
        si, sk, sy, sa = soft_far; si = np.asarray(si) - i0; sk = np.asarray(sk) - k0
        m = (si >= 0) & (si < NX) & (sk >= 0) & (sk < NZ)
        hist = np.zeros((NX, NZ, J), np.float64)
        jb = np.clip(np.ceil((np.asarray(sy)[m] - hm[0]) / dy).astype(int), 0, J - 1)   # cut edges j >= jb put the face on the near side
        np.add.at(hist, (si[m], sk[m], jb), np.asarray(sa)[m] * Cs)
        cap += np.cumsum(hist, 2)[:, :, :-1]
    bad = (hm[None, None, :] < (LO - dy)[:, :, None]) | (hm[None, None, :] > (HI + dy)[:, :, None])
    jfix = np.clip(np.round((H0 - hm[0]) / dy).astype(int), 0, J - 2)
    fixbad = np.arange(J - 1)[None, None, :] != jfix[:, :, None]
    bad = np.where(FR[:, :, None], bad, fixbad)
    cap[bad] = INF
    g = maxflow.Graph[float](NX * NZ * J, NX * NZ * J * 3)
    ids = g.add_grid_nodes((NX, NZ, J))
    st = np.zeros((3, 3, 3)); st[1, 1, 2] = 1
    cfull = np.zeros((NX, NZ, J)); cfull[:, :, :-1] = cap
    g.add_grid_edges(ids, weights=cfull, structure=st, symmetric=False)
    st = np.zeros((3, 3, 3)); st[1, 1, 0] = 1
    g.add_grid_edges(ids, weights=INF, structure=st, symmetric=False)
    wx = np.zeros((NX, NZ, J)); wx[:-1] = dy * G * np.minimum(w[:-1], w[1:])
    st = np.zeros((3, 3, 3)); st[2, 1, 1] = 1
    g.add_grid_edges(ids, weights=wx, structure=st, symmetric=True)
    wz = np.zeros((NX, NZ, J)); wz[:, :-1] = dy * G * np.minimum(w[:, :-1], w[:, 1:])
    st = np.zeros((3, 3, 3)); st[1, 2, 1] = 1
    g.add_grid_edges(ids, weights=wz, structure=st, symmetric=True)
    src = np.zeros((NX, NZ, J)); src[:, :, 0] = INF; snk = np.zeros((NX, NZ, J)); snk[:, :, -1] = INF
    g.add_grid_tedges(ids, src, snk)
    del cfull, wx, wz, src, snk
    rep["flow"] = float(g.maxflow())
    seg = g.get_grid_segments(ids)                                       # True = sink side (y > h)
    nsrc = (~seg).sum(2)
    hn = ys[0] + (nsrc - 1) * dy + dy / 2
    hn = np.where(FR, np.clip(hn, np.where(np.isfinite(LO), LO, -np.inf), np.where(np.isfinite(HI), HI, np.inf)), H0)
    h = np.asarray(h0, float).copy(); h[sl] = hn
    rep.update({"moved_nodes": int((np.abs(hn - H0) > dy).sum()), "max_move_mm": round(float(np.abs(hn - H0).max()), 2),
                "sec": round(time.time() - t0, 1), "yrange": [round(float(ys[0]), 2), round(float(ys[-1]), 2)]})
    if verbose: print("joint_minwall", rep, flush=True)
    return h, rep


def slab(xs, zs, h, yback):
    """Closed triangle mesh of {y > h(x, z)} up to the plane y = yback (for an exact boolean cut)."""
    NX, NZ = len(xs), len(zs); XX, ZZ = np.meshgrid(xs, zs, indexing="ij")
    Vf = np.stack([XX, h, ZZ], -1).reshape(-1, 3); Vb = Vf.copy(); Vb[:, 1] = yback
    idx = np.arange(NX * NZ).reshape(NX, NZ); a0 = idx[:-1, :-1].ravel(); a1 = idx[1:, :-1].ravel(); a2 = idx[1:, 1:].ravel(); a3 = idx[:-1, 1:].ravel()
    Ff = np.r_[np.c_[a0, a2, a1], np.c_[a0, a3, a2]]; Fb = np.r_[np.c_[a0, a1, a2], np.c_[a0, a2, a3]] + NX * NZ
    rim = np.r_[idx[:, 0], idx[-1, 1:], idx[-2::-1, -1], idx[0, -2:0:-1]]
    r0 = rim; r1 = np.roll(rim, -1); Fs = np.r_[np.c_[r0, r1, r1 + NX * NZ], np.c_[r0, r1 + NX * NZ, r0 + NX * NZ]]
    return np.r_[Vf, Vb], np.r_[Ff, Fb, Fs]


def _selftest():
    import manifold3d as m3
    ok = 0; tot = 0
    def check(name, cond, info=""):
        nonlocal ok, tot; tot += 1; ok += bool(cond); print(("PASS " if cond else "FAIL ") + name, info)
    def box(a, b):
        return m3.Manifold.cube(np.array(b, float) - np.array(a, float)).translate(a)
    # body (front, tall) + coil (behind, lower: its top is the floor of an air pocket) + back wall
    U = box([-6, 0, 0], [6, 4, 12]) + box([-6, 4, 0], [6, 12, 6.3]) + box([-6, 12, 0], [6, 14, 12])
    U = U.refine_to_length(0.35)
    o = U.to_mesh(); V = np.asarray(o.vert_properties)[:, :3].astype(float); F = np.asarray(o.tri_verts).astype(np.int64)
    G = 0.4; xs = -8 + G * np.arange(41); zs = -1 + G * np.arange(36)
    ZZ = np.meshgrid(xs, zs, indexing="ij")[1]
    # the faulty joint: y = 5 through the coil, then a jump to 11.5 in the pocket ONE row below the coil top:
    h0 = np.where(ZZ < 5.75, 5.0, 11.5)                                 # a 0.4-0.6 mm shelf of coil top (y 5..11.5) lands on the front part
    lo = np.full(h0.shape, 4.2); hi = np.where(ZZ < 5.0, 6.0, 11.8)           # the coil body below z 5 belongs to the rear part
    free = np.zeros(h0.shape, bool); free[2:-2, 2:-2] = True
    a0 = shallow_joint_area(V, F, xs, zs, h0, 1.5)
    h, rep = optimise(V, F, xs, zs, h0, lo, hi, free, wall=1.5, dy=0.1)
    a1 = shallow_joint_area(V, F, xs, zs, h, 1.5)
    check("shallow joint area falls", a1 < 0.6 * a0 and a0 > 60, f"{a0:.1f} -> {a1:.1f} mm2")
    check("bounds kept", (h >= lo - 1e-9).all() and (h <= hi + 1e-9).all())
    check("fixed nodes kept", np.array_equal(h[~free], h0[~free]))
    # the shelf: front-part material above z 5.9 behind y 5.6 (the coil top slice) must be gone
    def shelf_vol(hh):
        Sv, Sf = slab(xs, zs, hh, 20.0)
        R = m3.Manifold(m3.Mesh(vert_properties=np.array(Sv, np.float32), tri_verts=np.array(Sf, np.uint32)))
        if R.volume() < 0: R = m3.Manifold(m3.Mesh(vert_properties=np.array(Sv, np.float32), tri_verts=np.array(Sf[:, ::-1], np.uint32)))
        A = U - R; B = U ^ R
        return (A ^ box([-5, 5.6, 5.0], [5, 11.9, 7])).volume(), A.volume() + B.volume(), len(A.decompose()), len(B.decompose())
    v0, s0, _, _ = shelf_vol(h0); v1, s1, na, nb = shelf_vol(h)
    check("thin shelf removed from the front part", v0 > 20 and v1 < 0.05 * v0, f"{v0:.1f} -> {v1:.2f} mm3")
    check("volumes conserved, one body each", abs(s1 - U.volume()) < 0.5 and na == 1 and nb == 1, f"{s1:.1f} vs {U.volume():.1f}, bodies {na}/{nb}")
    # soft faces: a hidden patch on the coil top prefers the front part; at Cs < K it is given up, at a huge Cs it is kept
    c = V[F].mean(1); P = V[F]; ar = 0.5 * np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
    top = (np.abs(c[:, 2] - 6.3) < 1e-3) & (c[:, 1] > 4.2) & (c[:, 1] < 11.5) & (np.abs(c[:, 0]) < 4)
    soft = (np.floor((c[top, 0] - xs[0]) / G).astype(int), np.floor((c[top, 2] - zs[0]) / G).astype(int), c[top, 1], ar[top])
    h2, _ = optimise(V, F, xs, zs, h0, lo, hi, free, soft=soft, Cs=5.0)
    h3, _ = optimise(V, F, xs, zs, h0, lo, hi, free, soft=soft, Cs=500.0)
    k = int(np.floor((6.3 - zs[0]) / G)); mid = slice(12, 28)
    check("soft faces given up at Cs 5", np.median(h2[mid, k]) < 7.0, f"h {np.median(h2[mid, k]):.2f}")
    check("soft faces kept at Cs 500", np.median(h3[mid, k]) > 11.0, f"h {np.median(h3[mid, k]):.2f}")
    h4, _ = optimise(V, F, xs, zs, h0, lo, np.full(h0.shape, 11.8), free, soft_far=soft, Cs=500.0)
    check("soft_far faces kept on the rear part", np.median(h4[mid, k]) < 7.0, f"h {np.median(h4[mid, k]):.2f}")
    print(f"joint_minwall selftest {ok}/{tot}"); return ok == tot


if __name__ == "__main__":
    if "--selftest" in sys.argv: sys.exit(0 if _selftest() else 1)
    print(__doc__)
