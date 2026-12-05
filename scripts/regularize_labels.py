#!/usr/bin/env python3
"""Smooth every colour boundary on the mesh surface at one scale, the way a hand-painted (Blender) model looks:
no strands, bites, specks or sawtooth narrower than ~2*radius, while designed features in --protect stay exact.

A Gaussian-weighted majority vote on the surface: label one-hot vectors diffuse over the face-adjacency graph
(area-weighted, k steps with k = (radius / mean neighbour spacing)^2, so the kernel's spread is ~radius in mm),
protected faces are reset to their own label after every step (they vote, they never change), then each face takes
the label with the most weight.  A straight boundary does not move; a curved one moves inward by ~r^2/(2R)
(0.06 mm for r 0.5, R 2 mm); a feature narrower than ~r disappears, which is the point.

    python scripts/regularize_labels.py in.npz out.npz --radius 0.45 [--protect faces.npy [--protect-parent]]
        [--only-labels 0,1] [--zone x0 x1 y0 y1 z0 z1 ...]

--zone limits the faces that may change (repeatable); --only-labels limits which labels may grow or shrink.
Measured on family 70th round 13 (2026-12-02): see docs/auto_coloring.md (EXP log) and the job's experiments/LOG.md.
"""
from __future__ import annotations

import argparse
import itertools
import sys
import time
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix, diags

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import meshops  # noqa: E402


def regularize(V, F, L, radius, protect=None, may_change=None, labels_only=None, log=print, cache=None):
    """cache: a dict reused between calls on the same mesh (adjacency, areas)."""
    cache = {} if cache is None else cache
    nf = len(F)
    if "adj" not in cache:
        _, area = meshops.face_normals_areas(V, F)
        fa, fb = meshops.face_adjacency(F, len(V))[:2]
        cen = V[F].mean(1)
        cache.update(area=area, fa=fa, fb=fb, cen=cen,
                     h=float(np.median(np.linalg.norm(cen[fa] - cen[fb], axis=1))), adj=True)
    area, fa, fb, cen, h = cache["area"], cache["fa"], cache["fb"], cache["cen"], cache["h"]
    k = int(np.clip(round((radius / h) ** 2), 1, 600))
    # work on the faces near the ones that may change (3 radii around their bounding box)
    sub = np.ones(nf, bool)
    if may_change is not None and may_change.any():
        lo = cen[may_change].min(0) - 3 * radius - 0.5
        hi = cen[may_change].max(0) + 3 * radius + 0.5
        sub = np.all((cen >= lo) & (cen <= hi), axis=1)
    ids = np.flatnonzero(sub)
    remap = -np.ones(nf, np.int64)
    remap[ids] = np.arange(len(ids))
    e = sub[fa] & sub[fb]
    ra, rb = remap[fa[e]], remap[fb[e]]
    n = len(ids)
    ar = area[ids]
    w = np.r_[ar[rb], ar[ra], ar].astype(np.float32)
    A = coo_matrix((w, (np.r_[ra, rb, np.arange(n)], np.r_[rb, ra, np.arange(n)])), shape=(n, n)).tocsr()
    A = diags(1.0 / np.asarray(A.sum(1)).ravel().astype(np.float32)) @ A
    Ls = L[ids]
    labs = np.unique(Ls)
    P = np.zeros((n, len(labs)), np.float32)
    P[np.arange(n), np.searchsorted(labs, Ls)] = 1.0
    fixed = np.zeros(n, bool) if protect is None else protect[ids].copy()
    P0 = P[fixed].copy()
    t = time.time()
    for _ in range(k):
        P = A @ P
        P[fixed] = P0
    new = labs[P.argmax(1)]
    ok = ~fixed
    if may_change is not None:
        ok &= may_change[ids]
    if labels_only is not None:
        ok &= np.isin(Ls, labels_only) & np.isin(new, labels_only)
    out = L.copy()
    out[ids[ok]] = new[ok]
    out = _keep_real_changes(out, L, cache, log)
    log(f"  regularize: spacing {h:.3f} mm, {k} steps (radius {radius} mm) on {n:,} faces, {time.time() - t:.0f} s, "
        f"{int((out != L).sum()):,} faces changed ({area[out != L].sum():.1f} mm2)")
    return out


MIN_WIDTH = 0.08     # mm: a cluster of changed faces narrower than this (area / extent) is a staircase along an
MIN_AREA = 0.02      # exact boundary (a plane-cut stripe, a contour-split highlight), not a defect: undone


def _keep_real_changes(out, L, cache, log):
    """Undo changes that only re-staircase an exact boundary: the graph diffusion counts mesh steps, so along a
    contour-split boundary made of slivers it flips thin rows of faces (seen on mom's stripes and the eye highlights,
    family 70th round 13).  A real defect (speck, strand, bite) changes a cluster at least MIN_WIDTH wide."""
    ch = np.flatnonzero(out != L)
    if not len(ch):
        return out
    fa, fb, cen, area = cache["fa"], cache["fb"], cache["cen"], cache["area"]
    m = np.zeros(len(L), bool)
    m[ch] = True
    e = m[fa] & m[fb]
    from scipy.sparse.csgraph import connected_components
    n = len(L)
    _, comp = connected_components(coo_matrix((np.ones(e.sum()), (fa[e], fb[e])), shape=(n, n)), directed=False)
    cc = comp[ch]
    u, inv = np.unique(cc, return_inverse=True)
    ar = np.bincount(inv, weights=area[ch])
    lo = np.full((len(u), 3), np.inf)
    hi = np.full((len(u), 3), -np.inf)
    np.minimum.at(lo, inv, cen[ch])
    np.maximum.at(hi, inv, cen[ch])
    ext = np.linalg.norm(hi - lo, axis=1) + 0.05
    good = (ar >= MIN_AREA) & (ar / ext >= MIN_WIDTH)
    undo = ch[~good[inv]]
    out = out.copy()
    out[undo] = L[undo]
    log(f"  kept {good.sum()} of {len(u)} changed clusters ({ar[good].sum():.1f} of {ar.sum():.1f} mm2)")
    return out


def despeck(V, F, L, min_mm2, protect=None, cache=None, rounds=4, log=print, may_change=None, labels_only=None):
    """3D islands: a connected piece of one colour smaller than min_mm2 takes the colour it shares the most edge
    length with.  Pieces holding a protected face never change.  Repeated, because merging can leave a smaller piece."""
    cache = {} if cache is None else cache
    if "adj" not in cache:
        regularize(V, F, L, 0.0001, None, np.zeros(len(F), bool), cache=cache, log=lambda *_: None)
    fa, fb, area = cache["fa"], cache["fb"], cache["area"]
    from scipy.sparse.csgraph import connected_components
    n = len(F)
    out = L.copy()
    el = np.linalg.norm(V[F[fa, 0]] - V[F[fa, 1]], axis=1) * 0 + 1.0     # equal weight per shared edge
    for rd in range(rounds):
        same = out[fa] == out[fb]
        _, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)),
                                       directed=False)
        ca = np.bincount(comp, weights=area)
        small = ca < min_mm2
        if protect is not None:
            hasp = np.bincount(comp, weights=protect.astype(float)) > 0
            small &= ~hasp
        if may_change is not None:                 # the whole piece must lie where changes are allowed
            small &= np.bincount(comp, weights=(~may_change).astype(float), minlength=len(small)) == 0
        if labels_only is not None:
            pl = np.zeros(len(small), np.int64)
            pl[comp] = out
            small &= np.isin(pl, labels_only)
        diff = ~same
        a_, b_ = fa[diff], fb[diff]
        # votes: for each small piece, neighbour labels across its border
        q = np.r_[a_, b_]
        r = np.r_[b_, a_]
        sel = small[comp[q]]
        q, r = q[sel], r[sel]
        if not len(q):
            break
        K = int(out.max()) + 1
        key = comp[q].astype(np.int64) * K + out[r]
        uk, cnt = np.unique(key, return_counts=True)
        cid, lab = uk // K, uk % K
        order = np.lexsort((-cnt, cid))
        cid, lab = cid[order], lab[order]
        first = np.r_[True, cid[1:] != cid[:-1]]
        target = dict(zip(cid[first].tolist(), lab[first].tolist()))
        ids = np.flatnonzero(small[comp])
        newl = np.array([target.get(c, -1) for c in comp[ids]])
        ok = newl >= 0
        before = out[ids[ok]].copy()
        out[ids[ok]] = newl[ok]
        nchg = int((before != newl[ok]).sum())
        log(f"  despeck round {rd}: {int(small.sum())} pieces < {min_mm2} mm2, {nchg:,} faces changed")
        if nchg == 0:
            break
    return out


def smooth_mm(V, F, L, radius, protect=None, may_change=None, labels_only=None, voters=1.0, rounds=2, cache=None,
              seed=0, log=print, compiled=False):
    """Majority vote in a 3D ball of `radius` mm (Gaussian weights, sigma = radius/2, area-weighted, same-side faces
    only: normals agreeing within ~80 deg), so it is isotropic in millimetres whatever the triangle sizes: a straight
    boundary stays straight, a bump narrower than ~radius goes.  Only faces within `radius` of a boundary are voted.
    voters < 1 samples that share of faces as voters (weights scaled) to keep large radii cheap.
    Use this instead of regularize() where boundaries are already smooth or contour-split (graph diffusion counts
    mesh steps and makes such boundaries wavy: family 70th round 13, 7 fixtures regressed on wiggle)."""
    from scipy.spatial import cKDTree
    cache = {} if cache is None else cache
    if "adj" not in cache:
        regularize(V, F, L, 0.0001, None, np.zeros(len(F), bool), cache=cache, log=lambda *_: None)
    fa, fb, area, cen = (cache[key] for key in ("fa", "fb", "area", "cen"))
    if "nrm" not in cache:
        cache["nrm"] = meshops.face_normals_areas(V, F)[0]
    nrm = cache["nrm"]
    n = len(F)
    out = L.copy()
    rng = np.random.default_rng(seed)
    may = np.ones(n, bool) if may_change is None else may_change.copy()
    if protect is not None:
        may &= ~protect
    if labels_only is not None:
        may &= np.isin(L, labels_only)
    lo = cen[may].min(0) - radius - 0.1 if may.any() else None
    if lo is None:
        return out
    hi = cen[may].max(0) + radius + 0.1
    box = np.all((cen >= lo) & (cen <= hi), axis=1)
    vid = np.flatnonzero(box & (rng.random(n) < voters))
    if compiled:
        from speed import HAVE_NUMBA
        compiled = HAVE_NUMBA
    if compiled and labels_only is not None:
        # The allowed labels are fixed for the pass, so excluded voters can never
        # gain a valid slot and do not belong in the compiled spatial index.
        vid = vid[np.isin(L[vid], labels_only)]
    tree = cKDTree(cen[vid])
    wv = area[vid] / voters
    sig2 = (radius / 2) ** 2
    if compiled:
        from ball_vote import flatten_tree, gaussian_votes, gpu_votes
        tree_data = flatten_tree(tree)
        vote_centres = cen[vid]
        vote_normals = nrm[vid]
    for rd in range(rounds):
        diff = out[fa] != out[fb]
        bnd = np.zeros(n, bool)
        bnd[fa[diff]] = True
        bnd[fb[diff]] = True
        # faces within radius of a boundary face
        bt = cKDTree(cen[bnd & box])
        near = np.zeros(n, bool)
        cand0 = np.flatnonzero(may)
        d, _ = bt.query(cen[cand0], k=1, distance_upper_bound=radius)
        near[cand0[np.isfinite(d)]] = True
        q = np.flatnonzero(near)
        if compiled and len(q):
            # Without any opposing voter in the radius, the face must keep its paint.
            possible = np.zeros(len(q), dtype=bool)
            for current in np.unique(out[q]):
                same = out[q] == current
                other = cKDTree(cen[vid[out[vid] != current]])
                distance, _ = other.query(cen[q[same]], distance_upper_bound=radius + 1e-10)
                possible[same] = np.isfinite(distance)
            q = q[possible]
        labs = np.unique(out[vid]) if labels_only is None else np.asarray(labels_only)
        lidx = np.full(max(int(out.max()), int(labs.max(initial=0))) + 1, -1)
        lidx[labs] = np.arange(len(labs))
        vl = lidx[out[vid]]
        new = out[q].copy()
        t = time.time()
        backend = "SciPy"
        if compiled and len(q):
            vote_args = (cen[q], nrm[q], vote_centres, vote_normals, wv, vl, len(labs), radius, *tree_data)
            winner = gpu_votes(*vote_args)
            backend = "CUDA"
            if winner is None:
                winner = gaussian_votes(*vote_args)
                backend = "Numba"
            found = winner >= 0
            new[found] = labs[winner[found]]
        for s0 in range(0, len(q) if not compiled else 0, 20000):
            qq = q[s0:s0 + 20000]
            lists = tree.query_ball_point(cen[qq], radius, workers=-1)
            cnt = np.fromiter((len(x) for x in lists), np.int64, len(lists))
            if cnt.sum() == 0:
                continue
            qi = np.repeat(np.arange(len(qq)), cnt)
            vj = np.fromiter(itertools.chain.from_iterable(lists), np.int64, int(cnt.sum()))
            ok = (vl[vj] >= 0) & ((nrm[qq[qi]] * nrm[vid[vj]]).sum(1) > 0.2)
            qi, vj = qi[ok], vj[ok]
            d2 = ((cen[qq[qi]] - cen[vid[vj]]) ** 2).sum(1)
            w = wv[vj] * np.exp(-d2 / (2 * sig2))
            hist = np.bincount(qi * len(labs) + vl[vj], weights=w, minlength=len(qq) * len(labs)).reshape(len(qq), -1)
            has = hist.sum(1) > 0
            new[s0:s0 + 20000][has] = labs[hist[has].argmax(1)]
        chg = new != out[q]
        out[q[chg]] = new[chg]
        log(f"  smooth_mm r {radius} round {rd}: {len(q):,} faces voted, {int(chg.sum()):,} changed, "
            f"{time.time() - t:.1f} s ({backend})")
        if not chg.any():
            break
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", type=Path)
    ap.add_argument("dst", type=Path)
    ap.add_argument("--radius", type=float, default=0.45)
    ap.add_argument("--protect", type=Path, action="append", default=[])
    ap.add_argument("--protect-parent", action="store_true")
    ap.add_argument("--only-labels", default="")
    ap.add_argument("--zone", type=float, nargs=6, action="append", default=[])
    a = ap.parse_args(argv)
    z = np.load(a.src)
    V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
    L = np.asarray(z["l"]).astype(np.int64)
    prot = np.zeros(len(F), bool)
    for p in a.protect:
        pr = np.load(p).astype(bool)
        prot |= pr[np.asarray(z["parent"])] if a.protect_parent and len(pr) != len(F) else pr
    may = None
    if a.zone:
        c = V[F].mean(1)
        may = np.zeros(len(F), bool)
        for x0, x1, y0, y1, z0, z1 in a.zone:
            may |= ((c[:, 0] >= x0) & (c[:, 0] <= x1) & (c[:, 1] >= y0) & (c[:, 1] <= y1)
                    & (c[:, 2] >= z0) & (c[:, 2] <= z1))
    only = [int(x) for x in a.only_labels.split(",")] if a.only_labels else None
    out = regularize(V, F, L, a.radius, prot, may, only)
    d = {k: z[k] for k in z.files}
    d["l"] = out.astype(z["l"].dtype)
    np.savez(a.dst, **d)
    print(f"wrote {a.dst}")


if __name__ == "__main__":
    sys.exit(main())
