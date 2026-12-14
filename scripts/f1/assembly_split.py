#!/usr/bin/env python3
"""Make a two-part split ASSEMBLABLE along one slide direction (saint | serpent fan, 2026-12-14).

A split can pass the overlap test (0.000 mm3) and still be impossible to put together: Tripo fuses touching bodies, a
distance-field split then leaves wedges of one part inside the other (saint wedges inside serpent strands: >= 257 mm3
of overlap after a 2 mm slide in every direction). B comes off A along +dir (slides on along -dir). The joint is
assemblable when, along every line parallel to dir, no A material lies after (in +dir) any B material.

Method (exact geometry, voxel decision):
  1 columns along dir on a --h grid; per column the A and B material intervals from ray parity (both parts closed);
  2 violating columns (A after B, > 0.02 mm), grown by --ring mm = the working set W;
  3 voxels of the W columns: a min-cut (PyMaxflow) labels every voxel A or B with
      - hard monotone edges along dir (once B, B to the end of the column): the cut is a height field t = s(u, w);
      - cost to change a material voxel (1, +--surf-cost on the surface), INFINITE when a surface voxel would carry a
        colour the receiving part may not print (--to-b / --to-a label lists; colour = nearest face of its part);
      - Potts smoothness --lam between neighbouring columns (smooth seams);
  4 s smoothed inside its feasible band (never crosses a material voxel's decision by more than h/2);
  5 delta regions from the height field: R_AB = W-prism beyond s, R_BA = W-prism before s (marching cubes), and
    exact manifold3d booleans: A' = (A - R_AB) u (B n R_BA), B' = (B - R_BA) u (A n R_AB). Labels carried by face_id;
    new interface faces are caps (label = nearest original face).
  6 report: moved volume and moved SURFACE area per colour, bodies, open edges, and the slide test (exact overlap of
    A' and B' moved 0.5 / 2 / 5 / 10 / 20 / 40 mm along dir).

usage: assembly_split.py A.npz B.npz OUT_A.npz OUT_B.npz --dir x,y,z [--h 0.25] [--ring 2.0] [--lam 0.6]
                         [--to-b 1,3,4] [--to-a 1,3] [--surf-cost 4] [--json out.json]
npz keys: v, f, l, cap. Both parts in the assembled frame."""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import manifold3d as m3
from scipy import ndimage
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import meshops  # noqa: E402
from pin_holes import frame, mk, to_np, bodies  # noqa: E402


def column_hits(V, F, R, o, h, nu, nw):
    """ray parity hits of a closed mesh on the column grid: returns (column index, t) for every triangle crossing."""
    P = (V - o) @ R.T                                   # (u, w, t)
    T = P[F]; u = T[:, :, 0] / h - 0.5 + 1e-4 * 0.6180339; w = T[:, :, 1] / h - 0.5 + 1e-4 * 0.4142135
    i0 = np.ceil(u.min(1)).astype(np.int64); i1 = np.floor(u.max(1)).astype(np.int64)
    j0 = np.ceil(w.min(1)).astype(np.int64); j1 = np.floor(w.max(1)).astype(np.int64)
    cols, ts = [], []
    for di in range(int(max(0, (i1 - i0).max())) + 1):
        for dj in range(int(max(0, (j1 - j0).max())) + 1):
            k = np.flatnonzero((i1 - i0 >= di) & (j1 - j0 >= dj))
            if not len(k):
                continue
            ci = i0[k] + di; cj = j0[k] + dj
            x0, y0 = u[k, 0], w[k, 0]; x1, y1 = u[k, 1], w[k, 1]; x2, y2 = u[k, 2], w[k, 2]
            d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            ok = np.abs(d) > 1e-15
            a = ((y1 - y2) * (ci - x2) + (x2 - x1) * (cj - y2)) / np.where(ok, d, 1)
            b = ((y2 - y0) * (ci - x2) + (x0 - x2) * (cj - y2)) / np.where(ok, d, 1)
            c = 1 - a - b
            ins = ok & (a >= 0) & (b >= 0) & (c >= 0) & (ci >= 0) & (ci < nu) & (cj >= 0) & (cj < nw)
            if not ins.any():
                continue
            kk = k[ins]; t = a[ins] * T[kk, 0, 2] + b[ins] * T[kk, 1, 2] + c[ins] * T[kk, 2, 2]
            cols.append(ci[ins] * nw + cj[ins]); ts.append(t)
    return np.concatenate(cols), np.concatenate(ts)


def intervals(col, t, ncol):
    """sorted hits per column -> (starts, ends, column) of inside intervals; odd columns reported."""
    o = np.lexsort((t, col)); col, t = col[o], t[o]
    first = np.r_[True, col[1:] != col[:-1]]; idx = np.arange(len(col)) - np.maximum.accumulate(np.where(first, np.arange(len(col)), 0))
    cnt = np.bincount(col, minlength=ncol); odd = np.flatnonzero(cnt % 2 == 1)
    good = ~np.isin(col, odd)
    col, t, idx = col[good], t[good], idx[good]
    s = idx % 2 == 0
    return t[s], t[~s], col[s], len(odd)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("a"); ap.add_argument("b"); ap.add_argument("out_a"); ap.add_argument("out_b")
    ap.add_argument("--dir", required=True); ap.add_argument("--h", type=float, default=0.25)
    ap.add_argument("--ring", type=float, default=2.0); ap.add_argument("--lam", type=float, default=0.6)
    ap.add_argument("--to-b", default="1,3,4"); ap.add_argument("--to-a", default="1,3")
    ap.add_argument("--surf-cost", type=float, default=4.0); ap.add_argument("--json")
    ap.add_argument("--dry", action="store_true", help="only count the violations")
    ap.add_argument("--soft", type=float, default=0.0, help="if the colour rules make it infeasible: re-cut with this "
                    "finite cost per forbidden voxel and REPORT which colours would have to move where (outputs are a "
                    "proposal, not printable as-is)")
    a = ap.parse_args(); t0 = time.time()
    import maxflow
    d = np.array([float(x) for x in a.dir.split(",")]); d /= np.linalg.norm(d)
    u_, w_, _ = frame(d); R = np.c_[u_, w_, d].T                      # world -> (u, w, t)
    A = np.load(a.a); B = np.load(a.b); h = a.h
    VA, FA, LA, CA = A["v"].astype(float), A["f"].astype(np.int64), A["l"].astype(np.int64), A["cap"].astype(bool)
    VB, FB, LB, CB = B["v"].astype(float), B["f"].astype(np.int64), B["l"].astype(np.int64), B["cap"].astype(bool)
    P = np.vstack([VA, VB]) @ R.T; o3 = P.min(0) - 2 * h; o = o3 @ R              # grid origin (world)
    nu, nw = int(np.ceil((P[:, 0].max() - o3[0]) / h)) + 2, int(np.ceil((P[:, 1].max() - o3[1]) / h)) + 2
    ncol = nu * nw
    rep = {"dir": d.round(4).tolist(), "h_mm": h, "grid_cols": [nu, nw]}
    ca, ta = column_hits(VA, FA, R, o, h, nu, nw); cb, tb = column_hits(VB, FB, R, o, h, nu, nw)
    sA, eA, kA, oddA = intervals(ca, ta, ncol); sB, eB, kB, oddB = intervals(cb, tb, ncol)
    rep["odd_columns_A_B"] = [oddA, oddB]
    lastA = np.full(ncol, -np.inf); np.maximum.at(lastA, kA, eA)
    firstB = np.full(ncol, np.inf); np.minimum.at(firstB, kB, sB)
    viol = (firstB < lastA - 0.02)
    # violating volume per column: A length after firstB
    vlen = np.zeros(ncol); m = viol[kA]
    np.add.at(vlen, kA[m], np.clip(eA[m] - np.maximum(sA[m], firstB[kA[m]]), 0, None))
    rep["violating_columns"] = int(viol.sum()); rep["A_after_B_volume_mm3"] = round(float(vlen.sum() * h * h), 2)
    print(json.dumps(rep), f"{time.time()-t0:.0f}s", flush=True)
    if a.dry or not viol.any():
        if a.json: json.dump(rep, open(a.json, "w"), indent=1)
        return 0
    V2 = viol.reshape(nu, nw)
    ring = int(np.ceil(a.ring / h)); W2 = ndimage.binary_dilation(V2, iterations=ring)
    Wc = np.flatnonzero(W2.ravel()); nW = len(Wc)
    # t range of the working columns
    inW = np.zeros(ncol, bool); inW[Wc] = True
    tlo = min(sA[inW[kA]].min() if inW[kA].any() else np.inf, sB[inW[kB]].min() if inW[kB].any() else np.inf) - 2 * h
    thi = max(eA[inW[kA]].max() if inW[kA].any() else -np.inf, eB[inW[kB]].max() if inW[kB].any() else -np.inf) + 2 * h
    nt = int(np.ceil((thi - tlo) / h)) + 1
    rep["working_columns"] = nW; rep["voxels"] = int(nW * nt)
    print("W", nW, "nt", nt, "voxels", nW * nt, flush=True)
    pos = -np.ones(ncol, np.int64); pos[Wc] = np.arange(nW)
    occ = np.zeros((nW, nt), np.int8)                                     # 0 air, 1 A, 2 B
    for s_, e_, k_, lab in ((sA, eA, kA, 1), (sB, eB, kB, 2)):
        m = inW[k_]
        for s1, e1, p1 in zip(s_[m], e_[m], pos[k_[m]]):
            i0 = int(np.ceil((s1 - tlo) / h - 0.5)); i1 = int(np.floor((e1 - tlo) / h - 0.5))
            if i1 >= i0: occ[p1, max(i0, 0):min(i1 + 1, nt)] = lab
    # surface voxels + colours (nearest face of their own part)
    ci, cj = np.divmod(Wc, nw)
    air = occ == 0
    nb_air = np.zeros_like(air)
    nb_air[:, 1:] |= air[:, :-1]; nb_air[:, :-1] |= air[:, 1:]
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        q = pos[np.clip((ci + di), 0, nu - 1) * nw + np.clip(cj + dj, 0, nw - 1)]
        okq = q >= 0
        nb_air[okq] |= air[q[okq]]
    surf = (occ > 0) & nb_air
    allowB = set(int(x) for x in a.to_b.split(",")); allowA = set(int(x) for x in a.to_a.split(","))
    INF = 1e9
    cost_ch = np.where(occ > 0, 1.0, 0.0) + np.where(surf, a.surf_cost, 0.0)
    forb = np.zeros_like(surf)
    for lab, Vx, Fx, Lx, Cx, allow in ((1, VA, FA, LA, CA, allowB), (2, VB, FB, LB, CB, allowA)):
        pp, it = np.nonzero(surf & (occ == lab))
        if not len(pp): continue
        X = np.c_[(ci[pp] + 0.5) * h, (cj[pp] + 0.5) * h, tlo + (it + 0.5) * h] @ R + o
        vis = ~Cx; cen = Vx[Fx[vis]].mean(1); lab_near = Lx[vis][cKDTree(cen).query(X, workers=-1)[1]]
        bad = ~np.isin(lab_near, list(allow)); forb[pp[bad], it[bad]] = True
    rep["forbidden_surface_voxels"] = int(forb.sum())
    # graph
    n = nW * nt; idx = np.arange(n).reshape(nW, nt)
    e1 = idx[:, 1:].ravel(); e0 = idx[:, :-1].ravel()                     # monotone: B at t => B at t+1 (edge t+1 -> t, INF)
    def cut(fcost):
        g = maxflow.Graph[float](n, n * 4); g.add_nodes(n)
        cB = np.where(occ == 1, np.where(forb, fcost, cost_ch), 0.0)
        cA = np.where(occ == 2, np.where(forb, fcost, cost_ch), 0.0)
        cA[:, -1] = INF; cB[:, 0] = INF
        g.add_grid_tedges(idx.ravel(), cB.ravel(), cA.ravel())
        g.add_edges(e1, e0, np.full(len(e1), INF), np.zeros(len(e1)))
        for p1, p2 in smooth_pairs:
            g.add_edges(p1, p2, np.full(len(p1), a.lam), np.full(len(p1), a.lam))
        return g.maxflow(), g.get_grid_segments(idx.ravel()).reshape(nW, nt)
    smooth_pairs = []
    for di, dj in ((1, 0), (0, 1)):
        q = pos[np.clip(ci + di, 0, nu - 1) * nw + np.clip(cj + dj, 0, nw - 1)]
        okq = (q >= 0) & (ci + di < nu) & (cj + dj < nw)
        smooth_pairs.append((idx[np.flatnonzero(okq)].ravel(), idx[q[okq]].ravel()))
    flow, lab = cut(INF)                                                  # lab True = B
    rep["maxflow"] = round(float(flow), 2)
    if flow >= INF / 2:
        rep["result"] = "INFEASIBLE: the colour rules leave no assemblable cut (forbidden voxels must move)"
        if a.soft <= 0:
            print(json.dumps(rep, indent=1))
            if a.json: json.dump(rep, open(a.json, "w"), indent=1)
            return 2
        flow, lab = cut(a.soft); rep["soft_cost"] = a.soft; rep["soft_maxflow"] = round(float(flow), 2)
        # what would have to move against the colour rules: per side and colour, area ~ voxels * h^2, and where
        mv = []
        for side, lab_side, Lx, Vx, Fx, Cx, cond in (("saint->serpent", 1, LA, VA, FA, CA, lab), ("serpent->saint", 2, LB, VB, FB, CB, ~lab)):
            pp, it = np.nonzero(forb & (occ == lab_side) & cond)
            if not len(pp): continue
            X = np.c_[(ci[pp] + 0.5) * h, (cj[pp] + 0.5) * h, tlo + (it + 0.5) * h] @ R + o
            vis = ~Cx; cen = Vx[Fx[vis]].mean(1); ln = Lx[vis][cKDTree(cen).query(X, workers=-1)[1]]
            for k in np.unique(ln):
                Xk = X[ln == k]
                cells = np.floor(Xk / 5.0).astype(int); uc, inv, cnt = np.unique(cells, axis=0, return_inverse=True, return_counts=True)
                top = np.argsort(-cnt)[:6]
                mv.append({"move": side, "label": int(k), "area_mm2_approx": round(float(len(Xk) * h * h), 1),
                           "where_5mm_cells_xyz": [[*(np.round(Xk[inv.ravel() == t].mean(0), 1).tolist()), int(cnt[t])] for t in top]})
        rep["forbidden_moves"] = mv
    else:
        rep["result"] = "feasible"
    sidx = np.argmax(lab, axis=1)                                          # first B voxel per column
    mvAB = (occ == 1) & lab; mvBA = (occ == 2) & ~lab
    rep["moved_A_to_B_mm3"] = round(float(mvAB.sum() * h ** 3), 2); rep["moved_B_to_A_mm3"] = round(float(mvBA.sum() * h ** 3), 2)
    rep["moved_surface_voxels_A_to_B"] = int((mvAB & surf).sum()); rep["moved_surface_voxels_B_to_A"] = int((mvBA & surf).sum())
    print("cut", json.dumps({k: rep[k] for k in ("maxflow", "moved_A_to_B_mm3", "moved_B_to_A_mm3")}), f"{time.time()-t0:.0f}s", flush=True)
    # height field s on the W footprint (u, w grid), smoothed inside its feasible band
    S = np.full((nu, nw), np.nan); S.ravel()[Wc] = tlo + sidx * h                  # boundary between voxel sidx-1 and sidx
    lastAv = np.where((occ == 1) & ~lab, np.arange(nt)[None], -1).max(1)
    firstBv = np.where((occ == 2) | ((occ == 1) & lab), np.arange(nt)[None], nt).min(1)
    lo = tlo + (lastAv + 1) * h - 0.5 * h; hi = tlo + firstBv * h + 0.5 * h
    LO = np.full((nu, nw), -np.inf); HI = np.full((nu, nw), np.inf); LO.ravel()[Wc] = lo; HI.ravel()[Wc] = hi
    Wm = W2
    Sf = np.where(Wm, S, 0.0)
    for _ in range(30):
        num = ndimage.gaussian_filter(np.where(Wm, Sf, 0.0), 1.0); den = ndimage.gaussian_filter(Wm.astype(float), 1.0)
        Sf = np.where(Wm, np.clip(num / np.maximum(den, 1e-9), LO, HI), 0.0)
    # delta regions by marching cubes over the W bbox
    from skimage.measure import marching_cubes
    ii, jj = np.nonzero(Wm); bi0, bi1, bj0, bj1 = ii.min() - 2, ii.max() + 3, jj.min() - 2, jj.max() + 3
    sub = Sf[bi0:bi1, bj0:bj1]; wsub = Wm[bi0:bi1, bj0:bj1]
    tt = tlo - h + np.arange(nt + 3) * h
    regs = {}
    for name, sign in (("AB", 1.0), ("BA", -1.0)):
        fld = np.clip(sign * (tt[None, None, :] - sub[:, :, None]), -h, h)  # > 0 inside the region
        fld = np.where(wsub[:, :, None], fld, -h)                           # outside W: not in the region
        fld[:, :, 0] = -h; fld[:, :, -1] = -h; fld[0] = -h; fld[-1] = -h; fld[:, 0] = -h; fld[:, -1] = -h
        vv, ff, _, _ = marching_cubes(fld.astype(np.float32), 0.0, spacing=(h, h, h))
        vv = vv + np.array([(bi0 + 0.5) * h, (bj0 + 0.5) * h, tt[0]])
        Xw = vv @ R + o
        regs[name] = m3.Manifold(m3.Mesh(vert_properties=np.array(Xw, np.float32), tri_verts=np.array(ff[:, ::-1], np.uint32)))
        if regs[name].volume() < 0:
            regs[name] = m3.Manifold(m3.Mesh(vert_properties=np.array(Xw, np.float32), tri_verts=np.array(ff, np.uint32)))
        rep[f"R_{name}_volume_mm3"] = round(regs[name].volume(), 2)
    MA = mk(VA, FA, np.arange(len(FA))); MB = mk(VB, FB, np.arange(len(FB)))
    idA = int(np.asarray(MA.to_mesh().run_original_id)[0]); idB = int(np.asarray(MB.to_mesh().run_original_id)[0])
    A2 = (MA - regs["AB"]) + (MB ^ regs["BA"]); B2 = (MB - regs["BA"]) + (MA ^ regs["AB"])
    out = {}
    cenA, cenB = VA[FA].mean(1), VB[FB].mean(1)
    allc = np.vstack([cenA, cenB]); alll = np.r_[LA, LB]; T_all = cKDTree(allc)
    for tag, M2 in (("A", A2), ("B", B2)):
        v, f, fid, orig = to_np(M2)
        l = np.full(len(f), -1, np.int64); cap = np.zeros(len(f), bool)
        mA = orig == idA; mB = orig == idB
        l[mA] = LA[np.clip(fid[mA], 0, len(LA) - 1)]; cap[mA] = CA[np.clip(fid[mA], 0, len(CA) - 1)]
        l[mB] = LB[np.clip(fid[mB], 0, len(LB) - 1)]; cap[mB] = CB[np.clip(fid[mB], 0, len(CB) - 1)]
        new = ~(mA | mB); c2 = v[f].mean(1)
        l[new] = alll[T_all.query(c2[new], workers=-1)[1]]; cap[new] = True
        nb, oe, nm = bodies(f, len(v))
        out[tag] = (v, f, l, cap, mA, mB)
        ar = meshops.face_areas(v, f)
        rep[f"{tag}_check"] = {"faces": int(len(f)), "bodies": nb, "open_edges": oe, "nonmanifold_edges": nm, "volume_mm3": round(M2.volume(), 1),
                               "colours_mm2_noncap": {int(k): round(float(ar[(l == k) & ~cap].sum()), 1) for k in np.unique(l)}}
    # surface that changed part (non-cap faces of B that came from A and vice versa), per colour
    for tag, src, other in (("B", "A", "mA"), ("A", "B", "mB")):
        v, f, l, cap, mA, mB = out[tag]; mm = (mA if src == "A" else mB) & ~cap; ar = meshops.face_areas(v, f)
        rep[f"surface_moved_{src}_to_{tag}_mm2"] = {int(k): round(float(ar[mm & (l == k)].sum()), 2) for k in np.unique(l[mm])}
    sl = {}
    for mv in (0.5, 2.0, 5.0, 10.0, 20.0, 40.0):
        sl[f"{mv}mm"] = round(abs((A2 ^ B2.translate((mv * d).tolist())).volume()), 3)
    rep["slide_overlap_mm3"] = sl; rep["assemblable"] = bool(max(sl.values()) <= 0.5)
    rep["overlap_at_rest_mm3"] = round(abs((A2 ^ B2).volume()), 4)
    for tag, path in (("A", a.out_a), ("B", a.out_b)):
        v, f, l, cap, _, _ = out[tag]
        np.savez(path, v=v, f=f.astype(np.int32), l=l.astype(np.int8), cap=cap)
    rep["seconds"] = round(time.time() - t0, 1)
    print(json.dumps(rep, indent=1))
    if a.json: json.dump(rep, open(a.json, "w"), indent=1)
    return 0 if rep["assemblable"] else 1


if __name__ == "__main__":
    sys.exit(main())
