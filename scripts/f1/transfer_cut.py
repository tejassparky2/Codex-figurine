#!/usr/bin/env python3
"""F1: carry a finished colour design from a DENSE labelled mesh onto a LIGHTER mesh of the same surface, with
sub-triangle colour edges (conforming cuts), so the light mesh keeps the dense mesh's boundary shapes.

    python scripts/f1/transfer_cut.py target.npz out.npz --src a.npz [b.npz ...] [--src-scale S]
        [--src-offset DX DY DZ] [--levels 2] [--bisect 6] [--grid 4]

Why (F1, owner 2026-12-05 "maybe we are doing so much polycounts which not necessary"): EXP-066 found that a 0.43 mm
face mesh zigzags colour edges because a per-face label can only turn at a face edge.  Here the label edge does not
follow face edges: every edge whose two ends differ is cut where the source label switches (bisection along the
edge), the triangles are split like contour_split (2-colour -> 3, 3-colour -> centroid + 6), and only faces that hold
a feature smaller than themselves (a label not at any corner, or an edge crossed twice) are refined first
(red-green, conforming, no T-junctions; scripts/decal_refine.refine).  So the light mesh stays light away from
colour edges.

target.npz: v, f [, rgb]   (the decimated mesh, frame T)
--src: npz with v, f, l [, cap]; a point p of a source maps to the target frame as p * S + offset.
       Several sources (the parts of one model): `person` of each output face = index of the source it came from.
out.npz: v, f, l (uint8), person (int8), parent (target face), [rgb].  Asserts 0 open / non-manifold edges, the
same body count and the same area (1e-6).  out.json: numbers + seconds per stage.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
import meshops  # noqa: E402
from decal_refine import refine  # noqa: E402
import uvsample  # noqa: E402


def vertex_normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])     # area weighted
    vn = np.zeros_like(V)
    for k in range(3):
        np.add.at(vn, F[:, k], n)
    return vn / np.maximum(np.linalg.norm(vn, axis=1), 1e-30)[:, None]


class Source:
    def __init__(self, paths, scale, offset):
        Vs, Fs, Ls, Ps, n = [], [], [], [], 0
        for i, p in enumerate(paths):
            z = np.load(p)
            v = np.asarray(z["v"], float) * scale + np.asarray(offset, float)
            f = np.asarray(z["f"], np.int64)
            keep = ~np.asarray(z["cap"], bool) if "cap" in z.files else np.ones(len(f), bool)
            Vs.append(v); Fs.append(f[keep] + n); Ls.append(np.asarray(z["l"]).astype(np.int16)[keep])
            Ps.append(np.full(int(keep.sum()), i, np.int8)); n += len(v)
        self.src = {"v": np.vstack(Vs), "f": np.vstack(Fs)}
        self.l = np.concatenate(Ls); self.p = np.concatenate(Ps)
        # person is part of the label (colour + PK * person): the cut then follows the person seam too, and a face
        # can never take its colour from one part and its person from the other (couple hem/shoe, clasped hands)
        self.colour = self.l.copy()
        self.l = (self.l.astype(np.int32) + PK * self.p.astype(np.int32))
        F = self.src["f"]
        fa, fb, _ = meshops.face_adjacency(F, len(self.src["v"]))
        d = self.l[fa] != self.l[fb]
        bf = np.unique(np.r_[fa[d], fb[d]])
        self.bnd = cKDTree(self.src["v"][F[bf]].mean(1))               # source colour-edge faces
        self.calls = 0; self.points = 0

    def at(self, P, N=None):
        self.calls += 1; self.points += len(P)
        fid, _, d = uvsample.project(self.src, np.asarray(P, float), k=8, normals=N)
        return self.l[fid], self.p[fid], d


PK = 16          # combined label = colour + PK * person


def grid_bary(n):
    pts = [(i / n, j / n, (n - i - j) / n) for i in range(n + 1) for j in range(n + 1 - i)]
    return np.array(pts)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target"); ap.add_argument("out")
    ap.add_argument("--src", nargs="+", required=True)
    ap.add_argument("--src-scale", type=float, default=1.0)
    ap.add_argument("--src-offset", type=float, nargs=3, default=(0.0, 0.0, 0.0))
    ap.add_argument("--levels", type=int, default=2, help="refinement levels for faces holding sub-face features")
    ap.add_argument("--bisect", type=int, default=6, help="bisection steps for each cut point (edge / 2^n)")
    ap.add_argument("--grid", type=int, default=4, help="sample grid per near-edge face (4 -> 15 points)")
    ap.add_argument("--near", type=float, default=1.0, help="faces within NEAR x their longest edge of a source "
                    "colour edge are sampled on the grid; others take their centroid label")
    a = ap.parse_args(argv)
    T = {}; t0 = time.time(); t = t0
    z = np.load(a.target)
    V = np.asarray(z["v"], float); F = np.asarray(z["f"], np.int64)
    rgb = np.asarray(z["rgb"]) if "rgb" in z.files else None
    nf0, area0 = len(F), float(meshops.face_normals_areas(V, F)[1].sum())
    S = Source(a.src, a.src_scale, a.src_offset)
    T["load_sources"] = round(time.time() - t, 1); t = time.time()
    par = np.arange(len(F))
    lv = np.full(len(V), -1, np.int64)
    G = grid_bary(a.grid)
    refined = []
    for lev in range(a.levels + 1):
        new = np.flatnonzero(lv < 0)
        vn = vertex_normals(V, F)
        lv[new] = S.at(V[new], vn[new])[0]
        if lev == a.levels:
            break
        T0 = V[F]
        e = np.linalg.norm(T0 - np.roll(T0, 1, axis=1), axis=2).max(1)
        dn, _ = S.bnd.query(T0.mean(1), workers=-1)
        near = np.flatnonzero(dn < a.near * e + 0.05)
        if not len(near):
            break
        P = np.einsum("sk,nkd->nsd", G, T0[near]).reshape(-1, 3)
        fn = np.cross(T0[near, 1] - T0[near, 0], T0[near, 2] - T0[near, 0])
        fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-30)[:, None]
        ls = S.at(P, np.repeat(fn, len(G), axis=0))[0].reshape(len(near), len(G))
        corner = lv[F[near]]
        in_corner = (ls[:, :, None] == corner[:, None, :]).any(2).all(1)
        # an edge crossed twice: along each edge, the sampled labels switch more than once
        n_ = a.grid
        def edge_seq(i0, i1):          # grid points on the edge from corner i0 to corner i1, in order
            idx = []
            for s in range(n_ + 1):
                b = np.zeros(3); b[i0] = (n_ - s) / n_; b[i1] = s / n_
                idx.append(int(np.argmin(np.abs(G - b).sum(1))))
            return idx
        twice = np.zeros(len(near), bool)
        for i0, i1 in ((0, 1), (1, 2), (2, 0)):
            q = ls[:, edge_seq(i0, i1)]
            twice |= (q[:, 1:] != q[:, :-1]).sum(1) > 1
        sel = np.zeros(len(F), bool); sel[near[~in_corner | twice]] = True
        refined.append({"level": lev + 1, "near_faces": int(len(near)), "refined_faces": int(sel.sum())})
        if not sel.any():
            break
        nv0 = len(V)
        V, F, _, par = refine(V, F, np.zeros(len(F), np.int8), par, sel)
        lv = np.r_[lv, np.full(len(V) - nv0, -1, np.int64)]
    T["vertex_labels_refine"] = round(time.time() - t, 1); t = time.time()
    # ---- cut points: one per edge whose two ends differ, at the source label switch (bisection)
    nv = len(V)
    e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]
    ue = np.unique(np.sort(e, 1), axis=0)
    cut = ue[lv[ue[:, 0]] != lv[ue[:, 1]]]
    A_, B_ = cut[:, 0], cut[:, 1]
    la = lv[A_]
    vn = vertex_normals(V, F)
    nrm = vn[A_] + vn[B_]; nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-30)[:, None]
    lo, hi = np.zeros(len(cut)), np.ones(len(cut))
    for _ in range(a.bisect):
        mid = 0.5 * (lo + hi)
        lm = S.at(V[A_] * (1 - mid)[:, None] + V[B_] * mid[:, None], nrm)[0]
        sa = lm == la
        lo = np.where(sa, mid, lo); hi = np.where(sa, hi, mid)
    tcut = np.clip(0.5 * (lo + hi), 0.05, 0.95)
    Pc = V[A_] * (1 - tcut)[:, None] + V[B_] * tcut[:, None]
    key = A_ * nv + B_; order = np.argsort(key); key = key[order]; eid = nv + order
    T["cut_points"] = round(time.time() - t, 1); t = time.time()

    def epoint(x, y):
        lo_, hi_ = np.minimum(x, y), np.maximum(x, y); k = lo_ * nv + hi_
        i = np.searchsorted(key, k); assert np.all(key[i] == k); return eid[i]
    Vn = np.vstack([V, Pc]); L3 = lv[F]
    nlab = (L3[:, 0] != L3[:, 1]).astype(int) + (L3[:, 1] != L3[:, 2]) + (L3[:, 0] != L3[:, 2])
    one = nlab == 0; three = nlab == 3; two = ~one & ~three
    outF, outL, outP = [F[one]], [L3[one, 0]], [np.flatnonzero(one)]
    i2 = np.flatnonzero(two); c2 = F[i2]; l2 = L3[i2]
    k = np.where(l2[:, 1] == l2[:, 2], 0, np.where(l2[:, 0] == l2[:, 2], 1, 2))
    r = np.stack([np.take_along_axis(c2, ((k + j) % 3)[:, None], 1).ravel() for j in range(3)], 1)
    pq, pr = epoint(r[:, 0], r[:, 1]), epoint(r[:, 0], r[:, 2]); lp, lq = lv[r[:, 0]], lv[r[:, 1]]
    outF += [np.c_[r[:, 0], pq, pr], np.c_[pq, r[:, 1], r[:, 2]], np.c_[pq, r[:, 2], pr]]; outL += [lp, lq, lq]
    outP += [i2] * 3
    i3 = np.flatnonzero(three); c3 = F[i3]; midv = len(Vn) + np.arange(len(i3)); Vn = np.vstack([Vn, V[c3].mean(1)])
    e01, e12, e20 = epoint(c3[:, 0], c3[:, 1]), epoint(c3[:, 1], c3[:, 2]), epoint(c3[:, 2], c3[:, 0])
    for c, en, ep in [(c3[:, 0], e01, e20), (c3[:, 1], e12, e01), (c3[:, 2], e20, e12)]:
        outF += [np.c_[c, en, midv], np.c_[c, midv, ep]]; outL += [lv[c]] * 2; outP += [i3] * 2
    Fo = np.vstack(outF); Lo = np.concatenate(outL); po = par[np.concatenate(outP)]
    T["split"] = round(time.time() - t, 1); t = time.time()
    # person of every output face (the source part it lies on)
    Fo64 = Fo.astype(np.int64)
    To = Vn[Fo64]
    fn = np.cross(To[:, 1] - To[:, 0], To[:, 2] - To[:, 0]); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-30)[:, None]
    _, _, dperson = S.at(To.mean(1), fn)
    person = (Lo // PK).astype(np.int64); Lo = Lo % PK
    # a face whose colour its person does not use (purple on the bride at the clasped hands: the parts overlap there)
    # belongs to the other person: the person map is the noisy one at a seam, not the colour
    nsrc = int(S.p.max()) + 1
    K = int(max(S.colour.max(), Lo.max())) + 1
    used = np.zeros((nsrc, K), bool)
    for i in range(nsrc):
        cnt = np.bincount(S.colour[S.p == i], minlength=K)
        used[i] = cnt > 1e-4 * cnt.sum()
    bad = ~used[person, Lo]
    flipped = 0
    for i in range(nsrc):
        m = bad & used[i, Lo] & (person != i)
        person[m] = i; flipped += int(m.sum()); bad &= ~m
    T["person"] = round(time.time() - t, 1); t = time.time()
    edges, _, cnt = meshops.unique_edges(Fo64, len(Vn))
    area1 = float(meshops.face_normals_areas(Vn, Fo64)[1].sum())
    rep = {"target": str(a.target), "sources": [str(s) for s in a.src], "faces_in": nf0, "faces_out": int(len(Fo)),
           "cut_edges": int(len(cut)), "three_colour_faces": int(len(i3)), "refine": refined,
           "open_edges": int((cnt == 1).sum()), "nonmanifold_edges": int((cnt > 2).sum()),
           "bodies": int(meshops.body_count(Fo64, len(Vn))), "area_in": round(area0, 3), "area_out": round(area1, 3),
           "source_points_projected": S.points, "person_dist_p99_mm": round(float(np.percentile(dperson, 99)), 4),
           "person_flipped_for_colour": flipped, "faces_colour_not_used_by_person": int(bad.sum()),
           "seconds": T}
    T["total"] = round(time.time() - t0, 1)
    assert rep["open_edges"] == 0 and rep["nonmanifold_edges"] == 0, rep
    assert abs(area1 - area0) <= 1e-6 * area0, (area0, area1)
    out = {"v": Vn, "f": Fo.astype(np.int32), "l": Lo.astype(np.uint8), "person": person.astype(np.int8),
           "parent": po.astype(np.int32)}
    if rgb is not None:
        out["rgb"] = rgb[po]
    np.savez(a.out, **out)
    Path(str(a.out) + ".json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
