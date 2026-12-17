"""clay_snap.py: move every colour edge to the CLAY LINE beside it (experimental, reusable, no per-model code).

Owner: "The ART decides which colour each sculpted part gets; the CLAY decides every edge."  2026-12-15 circles on the
saree bride: a pale skin rim along the whole hairline, brow paint that stops inside the sculpted brow pad.
The sculpt has a soft VALLEY at the foot of every raised part (hair mass, brow pad, lid rim, bead).  It is invisible
to triangle angles but clear in the curvature of smoothed normals (scripts/qa/clay_lines.py).  For each colour pair
a|b, inside a band of --reach mm round the present edge:
  - the core of each side is fixed (faces deeper than the reach, or the middle of a thin part such as a brow)
  - the new edge is the cheapest line between the cores: cutting ALONG a valley costs almost nothing, across smooth
    clay the full length, along a ridge more; a small cost per mm moved keeps it at the nearest valley
  - where the clay has no line the edge stays where it is (the length term alone would shorten it: --stay)
Output keeps the faces; follow with scripts/auto/edge_cut.py for a smooth line where the clay has none.

usage: python scripts/auto/clay_snap.py IN.npz OUT.npz [--zone x0,x1,y0,y1,z0,z1] [--reach 0.9] [--sigma 0.12] [--k0 0.6]
       [--mu 0.3] [--pairs skin:black,... --palette "skin=#..,.."] [--no-protect] [--report J.json]
check only: python scripts/auto/clay_snap.py IN.npz - --dry --findings F.json [--zone ...]   (paint off the clay line, per piece)
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "qa"))
sys.path.insert(0, str(ROOT / "scripts" / "auto"))


def edge_price(ke, k0=0.6, ridge=2.0, floor=0.03):
    """cost per mm of cutting along an edge with curvature ke (1/mm): valley -> floor, flat -> 1, ridge -> up to `ridge`."""
    return np.clip(np.exp(ke / k0), floor, ridge)


def snap(P, free, reach=0.9, sigma=0.12, k0=0.6, mu=0.3, stay=0.5, pairs=None, min_len=1.0, min_valley=0.6, min_gain=0.1, skeleton=0.0, log=print):
    """-> new labels, report.  P = qa_az Part (a crop is fine)."""
    import maxflow
    import clay_lines as CL
    L = P.L.copy()
    kf, ke, E = CL.curvature(P, sigma)
    fa, fb = E["fa"], E["fb"]
    el = np.linalg.norm(P.V[E["e"][:, 0]] - P.V[E["e"][:, 1]], axis=1)
    mid = (P.V[E["e"][:, 0]] + P.V[E["e"][:, 1]]) / 2
    price = edge_price(ke, k0)
    K = int(L.max()) + 1
    be = L[fa] != L[fb]
    a_ = np.minimum(L[fa[be]], L[fb[be]]); b_ = np.maximum(L[fa[be]], L[fb[be]])
    key = a_ * K + b_; eidx = np.flatnonzero(be)
    rep = []
    spine = np.zeros(len(L), bool)
    if skeleton > 0 and len(eidx):                  # the middle line of every part stays (thin stripes, tips, lip corners are never eaten)
        dany = np.minimum(cKDTree(mid[eidx]).query(P.cent, distance_upper_bound=3.0, workers=-1)[0], 3.0)   # bound + all cores: same numbers, 2026-12-18
        from scipy.ndimage import maximum_filter
        q = np.floor((P.cent - P.cent.min(0)) / 0.35).astype(int)
        for k_ in np.unique(L):
            mk = L == k_; G = np.zeros(q.max(0) + 1, np.float32); np.maximum.at(G, tuple(q[mk].T), dany[mk])
            spine[mk] = dany[mk] >= skeleton * maximum_filter(G, 3)[tuple(q[mk].T)]
    for kk in np.unique(key):
        a, b = int(kk // K), int(kk % K)
        if pairs is not None and (a, b) not in pairs:
            continue
        e = eidx[key == kk]
        e = e[free[fa[e]] | free[fb[e]]]
        if len(e) == 0 or el[e].sum() < min_len:
            continue
        cand = np.flatnonzero((L == a) | (L == b))
        d, _ = cKDTree(mid[e]).query(P.cent[cand], distance_upper_bound=reach * 1.3, workers=-1)
        m = np.isfinite(d)
        idx, d = cand[m], d[m]
        n = len(idx)
        if n < 8:
            continue
        loc = np.full(len(L), -1, np.int64); loc[idx] = np.arange(n)
        ke_in = (loc[fa] >= 0) & (loc[fb] >= 0)
        ia, ib = loc[fa[ke_in]], loc[fb[ke_in]]
        isa = L[idx] == a
        # the core of every piece is fixed: deeper than the reach, or (thin pieces) the deepest 40 %
        same = isa[ia] == isa[ib]
        ncomp, comp = connected_components(sparse.coo_matrix((np.ones(same.sum()), (ia[same], ib[same])), shape=(n, n)), directed=False)
        dmax = np.zeros(ncomp); np.maximum.at(dmax, comp, d)
        pin = (d >= np.minimum(reach, 0.6 * dmax[comp])) | ~free[idx] | spine[idx]
        w = el[ke_in] * price[ke_in]
        # the present edge where the clay has no line: cutting there is cheaper by `stay`
        cur = isa[ia] != isa[ib]
        w = np.where(cur, w * stay, w)
        move = mu * P.area[idx] * (d + 0.02) / max(reach, 1e-6)
        BIG = 1e6
        ca = np.where(isa, 0.0, move); cb = np.where(isa, move, 0.0)          # cost of taking label a / b
        ca[pin & ~isa] = BIG; cb[pin & isa] = BIG
        g = maxflow.Graph[float](n, len(ia)); g.add_nodes(n)
        g.add_edges(ia, ib, w, w)
        g.add_grid_tedges(np.arange(n), cb, ca)        # source side = a
        g.maxflow()
        to_b = g.get_grid_segments(np.arange(n))
        new_a = ~to_b
        ch = new_a != isa
        # GUARD: a pair is moved only when the clay really has a line for it (white_tee: the black|white iris edge went
        # 29 -> 43 % on a valley and came out jagged; bride hairline 16 -> 76-90 %)
        ee0 = np.flatnonzero(ke_in)[cur]; ee1 = np.flatnonzero(ke_in)[new_a[ia] != new_a[ib]]
        s0 = el[ee0][ke[ee0] < -k0].sum() / max(el[ee0].sum(), 1e-9); s1 = el[ee1][ke[ee1] < -k0].sum() / max(el[ee1].sum(), 1e-9)
        if s1 < min_valley or s1 - s0 < min_gain:
            if ch.any():
                log(f"  pair {a}|{b}: left as it is (on a clay valley {s0:.0%} -> {s1:.0%}: the clay has no clear line here)")
                rep.append(dict(pair=[a, b], skipped=True, on_valley_before=round(float(s0), 3), on_valley_after=round(float(s1), 3)))
            continue
        if ch.any():
            L[idx[ch]] = np.where(new_a[ch], a, b)
        # how much of the edge lies in a valley, before and after
        def on_valley(Lx):
            ee = np.flatnonzero(ke_in)[(Lx[idx][ia] != Lx[idx][ib])]
            return (float(el[ee][ke[ee] < -k0].sum()), float(el[ee].sum()))
        Lold = L.copy(); Lold[idx] = np.where(isa, a, b)
        v0, l0 = on_valley(Lold); v1, l1 = on_valley(L)
        rep.append(dict(pair=[a, b], edge_mm=round(l0, 1), on_valley_before=round(v0 / max(l0, 1e-9), 3),
                        on_valley_after=round(v1 / max(l1, 1e-9), 3), edge_mm_after=round(l1, 1),
                        to_a_mm2=round(float(P.area[idx[ch & new_a]].sum()), 2), to_b_mm2=round(float(P.area[idx[ch & ~new_a]].sum()), 2)))
        log(f"  pair {a}|{b}: edge {l0:.0f} -> {l1:.0f} mm, on a clay valley {v0 / max(l0, 1e-9):.0%} -> {v1 / max(l1, 1e-9):.0%}, "
            f"{rep[-1]['to_a_mm2']} mm2 -> {a}, {rep[-1]['to_b_mm2']} mm2 -> {b}")
    return L, rep


def snap_region(V, F, L, free, margin=2.0, **kw):
    import clay_lines as CL
    from qa_az.core import Part
    idx = np.flatnonzero(free)
    if not len(idx):
        return L.copy(), []
    P = Part(V, F, L)
    lo, hi = P.cent[idx].min(0) - margin, P.cent[idx].max(0) + margin
    Q, box = CL.crop(P, lo, hi)
    Lq, rep = snap(Q, free[box], **kw)
    out = L.copy(); out[box] = Lq
    return out, rep


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--zone")
    ap.add_argument("--reach", type=float, default=0.9); ap.add_argument("--sigma", type=float, default=0.12)
    ap.add_argument("--k0", type=float, default=0.6); ap.add_argument("--mu", type=float, default=0.3)
    ap.add_argument("--stay", type=float, default=0.5)
    ap.add_argument("--skeleton", type=float, default=0.0, help="0.7 = keep the middle line of every part (thin stripes, tips); 0 = off")
    ap.add_argument("--pairs"); ap.add_argument("--palette"); ap.add_argument("--no-protect", action="store_true"); ap.add_argument("--report")
    ap.add_argument("--findings", help="CHECK: write every piece that is off the clay line (JSON)"); ap.add_argument("--dry", action="store_true")
    ap.add_argument("--min-mm2", type=float, default=0.15)
    a = ap.parse_args(argv)
    t0 = time.time()
    z = dict(np.load(a.inp))
    V, F, L = z["v"].astype(np.float64), z["f"].astype(np.int64), z["l"].astype(np.int64)
    cent = V[F].mean(1)
    free = np.ones(len(F), bool)
    if "protect" in z and not a.no_protect:
        free &= ~z["protect"].astype(bool)
    if a.zone:
        q = np.array([float(x) for x in a.zone.split(",")]).reshape(3, 2)
        free &= ((cent >= q[:, 0]) & (cent <= q[:, 1])).all(1)
    pairs = None
    if a.pairs:
        from qa_az.core import Palette
        nm = list(Palette.parse(a.palette).names)
        pairs = {tuple(sorted((nm.index(x), nm.index(y)))) for x, y in (p.split(":") for p in a.pairs.split(","))}
    L2, rep = snap_region(V, F, L, free, reach=a.reach, sigma=a.sigma, k0=a.k0, mu=a.mu, stay=a.stay, pairs=pairs, skeleton=a.skeleton)
    if a.findings:
        # CHECK mode: every piece the snap would move is a finding = paint that is off the clay line (pale rim along
        # hair, colour past the foot of a raised part).  Pieces >= --min-mm2, with place, area and colours.
        from qa_az.core import Part
        ch = np.flatnonzero(L2 != L)
        fnd = []
        if len(ch):
            vid, inv = np.unique(F[ch].ravel(), return_inverse=True)
            Q = Part(V[vid], inv.reshape(-1, 3), (L[ch] * 64 + L2[ch]))
            E = Q.edges(); same = Q.L[E["fa"]] == Q.L[E["fb"]]
            nc, comp = connected_components(sparse.coo_matrix((np.ones(same.sum()), (E["fa"][same], E["fb"][same])),
                                                              shape=(len(ch), len(ch))), directed=False)
            ar = np.bincount(comp, Q.area, nc)
            for k in np.flatnonzero(ar >= a.min_mm2):
                m = comp == k; w = Q.area[m]
                c0 = (Q.cent[m] * w[:, None]).sum(0) / w.sum()
                r = float(np.sqrt((((Q.cent[m] - c0) ** 2).sum(1) * w).sum() / w.sum()))
                fnd.append(dict(at=[round(float(x), 3) for x in c0], area_mm2=round(float(ar[k]), 3), spread_mm=round(r, 2),
                                paint=int(Q.L[m][0] // 64), clay_says=int(Q.L[m][0] % 64), kind="off clay line"))
        fnd.sort(key=lambda f: -f["area_mm2"])
        Path(a.findings).write_text(json.dumps(dict(findings=fnd, pairs=rep, total_mm2=round(sum(f["area_mm2"] for f in fnd), 2)), indent=1))
        print(f"{a.findings}: {len(fnd)} findings, {sum(f['area_mm2'] for f in fnd):.1f} mm2 off the clay line")
    if a.dry:
        print(f"dry run: {int((L2 != L).sum())} faces would change, {time.time() - t0:.1f} s"); return 0
    z["l"] = L2.astype(z["l"].dtype)
    np.savez(a.out, **z)
    if a.report:
        Path(a.report).write_text(json.dumps(rep, indent=1))
    print(f"{a.out}: {int((L2 != L).sum())} faces changed, {time.time() - t0:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
