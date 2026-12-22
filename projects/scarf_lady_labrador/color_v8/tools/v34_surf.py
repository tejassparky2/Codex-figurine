"""v34_surf.py IN OUT CONFIG.py [name,..] : colour contest ON THE SURFACE (2026-12-22, replaces view-by-view repaint, which bled onto things
behind and left scraps).  Every region = a 3D box; seeds per label are picked on grid pictures (view, displayed xy) and dropped on the first
surface hit; every vertex goes to the label whose seed is nearest ALONG the mesh, where crossing a groove is expensive, so edges land in the
deepest line of the clay crease.  Soft edges with no crease = LINE: a row of seeds on both sides.  Edges are cut into the triangles.
CONFIG: VIEWS = {v: ((yaw, elev), centre, (hw, hh), ppm, k)};  REG = [dict(name, box=(x0,x1,y0,y1,z0,z1), seeds={label: {v: [(x,y)..]}},
lines=[(v, label_left_of_travel, label_right, pts, off_mm)], frozen=(labels never touched), K=40, smooth=3)]"""
import sys, runpy
from pathlib import Path
import numpy as np, cv2, scipy.sparse as sp
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
import face_trace as FT
a = sys.argv; cfg = runpy.run_path(a[3]); VW = cfg["VIEWS"]; only = a[4].split(",") if len(a) > 4 else None
d = np.load(a[1], allow_pickle=True); V, F, L = d["v"].astype(float), d["f"].astype(np.int64), d["l"].astype(int).copy()
ex = {k: d[k] for k in d.files if k not in "vfl"}; fa = [k for k in ex if ex[k].ndim and len(ex[k]) == len(F)]
NM = ["skin", "black", "white", "blue", "yellow", "grey", "cream", "pink"]
for R in cfg["REG"]:
    if only and R["name"] not in only: continue
    E = RD.EmbreeIds(V, F); E.scene; b = R["box"]; hides = R.get("hide", {})
    def hit(v, pts):
        (yaw, el), c, (hw, hh), ppm, k = VW[v]; dr, s, u = RD.basis(RD.view_dir(yaw, el)); p = np.atleast_2d(np.array(pts, float)) * k
        o = np.array(c, float) + ((p[:, :1] + 0.5) / ppm - hw) * s + (hh - (p[:, 1:] + 0.5) / ppm) * u - dr * 1000; hl = hides.get(v)
        EE = E if hl is None else RD.EmbreeIds(V, F[~np.isin(L, hl)])
        pr, t = EE.cast(o, np.repeat(dr[None], len(o), 0)); good = pr >= 0
        if (~good).any(): print("   MISS", v, p[~good] / k)
        return (o + dr * np.where(good, t, 0)[:, None])[good]
    S = {}
    for lab, vs in R["seeds"].items():
        for v, pts in vs.items(): S.setdefault(lab, []).append(np.array(pts, float) if v == 'xyz' else hit(v, pts))   # 'xyz' = plain 3D points
    for v, A, B, pts, off in R.get("lines", []):
        (_, _, _, ppm, k) = VW[v]; P = np.array(pts, float); n = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        q = np.linspace(0, n[-1], max(3, int(n[-1] * k / ppm / 0.12))); Q = np.c_[np.interp(q, n, P[:, 0]), np.interp(q, n, P[:, 1])]
        T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.c_[T[:, 1], -T[:, 0]] * off * ppm / k   # left of travel on the picture (y down)
        S.setdefault(A, []).append(hit(v, Q + N)); S.setdefault(B, []).append(hit(v, Q - N))
    inb = ((V >= np.array(b[::2])) & (V <= np.array(b[1::2]))).all(1); fs = np.flatnonzero(inb[F].all(1)); vs_ = np.unique(F[fs]); mp = np.full(len(V), -1); mp[vs_] = np.arange(len(vs_))
    X = V[vs_]; f = mp[F[fs]]; T = X[f]; fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); vn = np.zeros_like(X)
    for i in range(3): np.add.at(vn, f[:, i], fn)
    vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
    # groove depth: how far the point lies below the mean of its 0.45 mm surroundings (area-even samples)
    cell = np.unique(np.floor(X / 0.1).astype(np.int64), axis=0, return_index=True)[1]; Y, Yn = X[cell], vn[cell]; tr = cKDTree(Y); dep = np.zeros(len(X)); rad = R.get("rad", 0.45)
    for i0 in range(0, len(X), 20000):
        m = tr.query_ball_point(X[i0:i0 + 20000], rad, workers=-1); ln = np.array([len(t) for t in m]); j = np.concatenate([np.asarray(t, int) for t in m]); r = np.repeat(np.arange(len(m)), ln)
        w = (np.einsum("ij,ij->i", vn[i0:i0 + 20000][r], Yn[j]) > -0.3).astype(float); q = np.einsum("ij,ij->i", Y[j] - X[i0:i0 + 20000][r], vn[i0:i0 + 20000][r]) * w
        dep[i0:i0 + 20000] = np.bincount(r, q, len(m)) / np.maximum(np.bincount(r, w, len(m)), 1)
    e = np.unique(np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0); ln = np.linalg.norm(X[e[:, 0]] - X[e[:, 1]], axis=1)
    A_ = sp.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (len(X),) * 2).tocsr(); A_ = A_ + sp.eye(len(X)); A_ = sp.diags(1 / np.asarray(A_.sum(1)).ravel()) @ A_
    for _ in range(3): dep = A_ @ dep
    cs = ln * (1 + R.get("K", 40) * np.clip((dep[e].mean(1) - 0.015) / 0.05, 0, 3)); G = sp.coo_matrix((np.r_[cs, cs], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (len(X),) * 2).tocsr()
    tx = cKDTree(X); labs = sorted(S); D = np.empty((len(X), len(labs)))
    for i, lab in enumerate(labs):
        P = np.vstack(S[lab]); dd, ix = tx.query(P); far = dd > 0.3
        if far.any(): print(f"   {NM[lab]}: {far.sum()} seeds outside the box", P[far][:4].round(1).tolist())
        D[:, i] = dijkstra(G, indices=np.unique(ix[~far]), min_only=True)
    D = np.minimum(D, 1e4)
    for _ in range(R.get("smooth", 3)): D = A_ @ D
    # cut along every pair border, distances carried as extra vertex columns
    full = np.full((len(V), len(labs)), np.nan); full[vs_] = D; VV = np.hstack([V, full]); nc = 0; arrs = [L] + [ex[k] for k in fa]; tag = np.zeros(len(F), bool); tag[fs] = True; arrs.append(tag)
    for i in range(len(labs)):
        Di = VV[:, 3:]; fld = np.delete(Di, i, 1).min(1) - Di[:, i]; fld[np.abs(fld) > 50] = np.nan
        VV, F, arrs, n = FT.cut_split(VV, F, fld, arrs); nc += n
    V = VV[:, :3]; L = arrs[0]; [ex.__setitem__(k, t) for k, t in zip(fa, arrs[1:-1])]; tag = arrs[-1]
    fs = np.flatnonzero(tag); DF = VV[F[fs]][:, :, 3:].mean(1); ok = np.isfinite(DF).all(1) & (DF.min(1) < 9e3) & ~np.isin(L[fs], R.get("frozen", ())); new = np.array(labs)[DF.argmin(1)]
    if "near" in R: Cn = V[F[fs]].mean(1); ok &= np.any([np.linalg.norm(Cn - np.array(q[:3]), axis=1) < q[3] for q in R["near"]], axis=0)   # change only near these points
    if "band" in R: ok &= cKDTree(np.vstack([np.vstack(S[l_]) for l_ in S])).query(V[F[fs]].mean(1))[0] < R["band"]                       # redraw one edge only: faces close to the line seeds
    if "only" in R: ok &= np.any([(L[fs] == p_) & (new == q_) for p_, q_ in R["only"]], axis=0)                                        # change only these colour pairs
    old = L[fs].copy(); L[fs[ok]] = new[ok]; ch = ok & (old != new); T = V[F[fs]]; ar = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2
    print(f"{R['name']}: {len(X)} points, cut {nc}, changed " + ", ".join(f"{NM[p]}->{NM[q]} {ar[ch & (old == p) & (new == q)].sum():.2f}" for p in range(8) for q in range(8) if (ch & (old == p) & (new == q)).any()) + " mm2")
np.savez(a[2], v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(d["l"].dtype), **ex)
