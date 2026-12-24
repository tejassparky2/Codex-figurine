#!/usr/bin/env python3
"""Fragile-feature gate: will every thin part survive support removal and shipping?

    python scripts/fragile_gate.py part.3mf|part.npz -o out_dir [--slice] [--tilt-x DEG]
                                   [--frame-labels 1 3] [--print-3mf part.3mf]

Exit code 0 = PASS, 1 = FAIL.  Writes out_dir/fragile.json and out_dir/fragile.png (failing features circled).

Why this exists (owner, 2026-12-02: "add the gate for checking object like glasses or anything so thin which could
break while removing support or shipping"): family #00025 v11 lost a 26-hour print when the glasses snapped as the
tree supports were pulled off.  scripts/strength_check.py had said "OK to print": it compared wall THICKNESS with an
earlier print (r3) that happened to survive, and guessed the supports from downward faces.  Measured afterwards, r3
and v11 have the same glasses: free rings 1.2 x 1.65 mm standing 2.4-2.9 mm off the face, held only at the nose
(12-17 % of the rim), 68-77 mm of free rim.  Thickness was never the question; what holds the thin part, and what
the supports do to it, is.  This gate measures that, in any colour: rims, arms, fingers, staffs, garland strands,
hair locks.

How it finds features (no slicer needed):
  1. voxelise the solid (--vox, default 0.2 mm);
  2. the BODY is the solid opened with a ball of radius --core (1.75 mm): everything at least 3.5 mm thick;
  3. a thin FEATURE is a connected piece of the rest that stands more than --stick (1.0 mm) clear of the body;
  4. for every feature voxel, the PATH length through material back to the body (geodesic).  A point is JOINED when
     that path is at most --join (6 mm: a rim 1-2 mm deep plus a join of up to 5 mm, as fuse70.py makes them);
     everything further is FREE;
  5. along the feature's centre line (3D skeleton): % joined, the longest connected free stretch, and the true
     cross-section (the solid cut perpendicular to the centre line) on the free stretches;
  6. shipping lever: the breaking force of the weakest free section at the feature's reach
     (30 MPa x section^1.5 / 6 / reach; PLA across the layers), reported, not gated.

With --slice (Orca, U1 0.20 mm, tree(auto), build plate only, 30 deg - scripts/slice_cli.py), the real G-code:
  7. every support-interface move is mapped back to the model: does it touch a thin feature, is the feature joined
     there, and is the support TRAPPED: inside an opening of that feature (a lens, a ring, a loop - the same
     feature on both sides of the support along a horizontal axis), where the branch has to be levered out
     through the ring;
  8. the longest straight bridge the slicer prints on a thin feature.

Thresholds, and the measurement behind each (2026-12-02, scratchpad "fable" study; SESSION_LOG):
  joined >= 70 % of the centre line   70th grandpa/grandma/boy after fuse70 joins measure 71-83 %; r3 12-17 % and
                                      v11 (same glasses, BROKE) are the failing reference.  Applied when a free
                                      stretch is longer than 6 mm.
  free span <= 13 mm                  grandpa's remaining free stretches (outer rim ends, held by the arm) are
                                      12.2-12.5 mm; r3/v11 had 68-77 mm.
  free section >= 1.9 mm2 (median)    r3 rims 1.9-2.0 mm2 and 70th free stretches 1.9-2.4 mm2; the glued v3 pair
                                      that BROKE was 1.95 mm2 at its weakest with only 26-30 mm2 of contact, so
                                      1.9 is the floor only together with the two rules above.
  thinnest section >= 1.5 mm2         frames and any centre line >= 25 mm, 5th percentile over the WHOLE centre line.  "Joined" is a path length, so a
                                      0.4 mm2 arm root and 0.45 mm wide side rims passed on 2026-12-17 (three men).
  0 trapped support touches           grandpa had 188 interface moves under the lens tops, inside the rings; with
                                      the lintel + support blockers (fragile_fix.py) it is 0.  One or two stray
                                      moves are mapping noise (a hair curl gave 1), so the gate fails from 3.
  >= 95 % of touches on joined        grandpa 61 % before, 96-99 % with blockers.  Applied from 10 touches.
  bridges <= 12 mm on thin features   the lintel prints as 11.1-11.3 mm bridges anchored at both ends (G-code).
Known limits of the ruler: at 0.2 mm voxels a cross-section reads within about 15 %; the bridge length is measured
on voxels and reads up to 25 % short (8.3 mm for an 11.3 mm bridge in the G-code); G2/G3 arcs are followed as
chords (the older support_contacts.py / support_joined.py skip arcs, so their touch counts are about half).
A geodesic measure is not the same ruler as the face-on one used in that study (frame_measure.py), so the trial
numbers in projects/family_70th_birthday/color/fragile_trial/ are the calibration for THIS tool.

Fix failing features with scripts/fragile_fix.py.  This gate replaces scripts/strength_check.py.
No trimesh; numpy / scipy / scikit-image / Pillow only (the slice step calls scripts/slice_cli.py).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
from scipy import ndimage, sparse
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

TH = {"joined_pct": 70.0, "free_span_mm": 13.0, "free_section_mm2": 1.9, "trapped_touches": 2,
      "touch_joined_pct": 95.0, "bridge_mm": 12.0,
      "neck_mm2": 1.5}            # 2026-12-17: thinnest section ANYWHERE on a frame, joined or not (three men: arm root 0.4, rims 0.84 passed)
MAX_VOX = 9.0e7                 # voxel budget (about 2 GB of working memory)
SIGMA = 30.0                    # MPa, PLA across layers (conservative)
DEFAULT_HEX = ["#DEA485", "#141414", "#F4F4F2", "#7FB2E5", "#A0A0A0", "#3A2A22", "#C8202C", "#D9A520", "#C49A6C",
               "#F08CAA"]


# ---------------------------------------------------------------- loading
def load_model(path):
    """(V, F, label per face, hex per label or None).  npz: v, f, l.  3MF: build space, label = filament slot."""
    path = Path(path)
    if path.suffix.lower() == ".npz":
        z = np.load(path)
        return z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64), None
    import pause_plan
    V, F, S, hexes = pause_plan.load_painted(path)
    return np.asarray(V, float), np.asarray(F, np.int64), np.asarray(S, np.int64), [""] + list(hexes)


def tilt_x(V, deg):
    if not deg:
        return V
    a = np.radians(deg)
    R = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    return V @ R.T


# ---------------------------------------------------------------- voxels
def voxelize(V, F, vx, box=None):
    """Solid occupancy by z-column parity.  Returns (solid[nx, ny, nz] bool, origin); cell centre = origin + (i+.5)vx."""
    lo_, hi_ = V.min(0), V.max(0)
    if box is not None:
        b = np.asarray(box, float).reshape(3, 2)
        lo_, hi_ = np.maximum(lo_, b[:, 0]), np.minimum(hi_, b[:, 1])
        keep = ((V[F].max(1)[:, :2] >= lo_[:2] - 4 * vx) & (V[F].min(1)[:, :2] <= hi_[:2] + 4 * vx)).all(1)
        F = F[keep]                                    # whole z columns are needed for the parity
        lo_[2], hi_[2] = V[:, 2].min(), V[:, 2].max()
    org = lo_ - 2.5 * vx - np.array([1.234e-4, 2.345e-4, 0.0])
    n = np.ceil((hi_ - org) / vx + 2.5).astype(int)
    T = V[F]
    A, B, C = T[:, 0], T[:, 1], T[:, 2]
    den = (B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (C[:, 0] - A[:, 0]) * (B[:, 1] - A[:, 1])
    lo = np.ceil((T[:, :, :2].min(1) - org[:2]) / vx - 0.5).astype(np.int64)
    hi = np.floor((T[:, :, :2].max(1) - org[:2]) / vx - 0.5).astype(np.int64)
    wh = hi - lo + 1
    ok = (np.abs(den) > 1e-14) & (wh > 0).all(1)
    flat = []

    def emit(idx, ci, cj):
        px = org[0] + (ci + 0.5) * vx
        py = org[1] + (cj + 0.5) * vx
        a, b, c, d_ = A[idx], B[idx], C[idx], den[idx]
        w1 = ((px - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (py - a[:, 1])) / d_
        w2 = ((b[:, 0] - a[:, 0]) * (py - a[:, 1]) - (px - a[:, 0]) * (b[:, 1] - a[:, 1])) / d_
        ins = (w1 >= 0) & (w2 >= 0) & (w1 + w2 <= 1) & (ci >= 0) & (cj >= 0) & (ci < n[0]) & (cj < n[1])
        zz = a[ins, 2] + w1[ins] * (b[ins, 2] - a[ins, 2]) + w2[ins] * (c[ins, 2] - a[ins, 2])
        k = np.clip(np.ceil((zz - org[2]) / vx - 0.5).astype(np.int64), 0, n[2])
        flat.append((ci[ins] * n[1] + cj[ins]) * (n[2] + 1) + k)

    small = ok & (wh <= 3).all(1)
    for dx in range(3):
        for dy in range(3):
            m = np.flatnonzero(small & (wh[:, 0] > dx) & (wh[:, 1] > dy))
            if len(m):
                emit(m, lo[m, 0] + dx, lo[m, 1] + dy)
    for i in np.flatnonzero(ok & ~small):
        gi, gj = np.meshgrid(np.arange(lo[i, 0], hi[i, 0] + 1), np.arange(lo[i, 1], hi[i, 1] + 1), indexing="ij")
        emit(np.full(gi.size, i), gi.ravel(), gj.ravel())
    flat = np.concatenate(flat) if flat else np.zeros(0, np.int64)
    u, cnt = np.unique(flat, return_counts=True)
    tog = np.zeros(n[0] * n[1] * (n[2] + 1), np.uint8)
    tog[u] = (cnt & 1).astype(np.uint8)
    solid = (np.cumsum(tog.reshape(n[0], n[1], n[2] + 1), axis=2, dtype=np.uint8) & 1).astype(bool)[:, :, :n[2]]
    if box is not None:                                # cut the z range after the parity fill
        k0 = max(0, int((b[2, 0] - org[2]) / vx) - 2); k1 = min(n[2], int((b[2, 1] - org[2]) / vx) + 3)
        solid = solid[:, :, k0:k1].copy(); org = org + np.array([0, 0, k0 * vx])
    return solid, org


def _edt(mask, vx):
    return ndimage.distance_transform_edt(mask, sampling=vx).astype(np.float32)


OFF13 = [(dx, dy, dz) for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1) if (dx, dy, dz) > (0, 0, 0)]


def _curve_skeleton(si, free, vx, r=1.0, iters=3, width=0.6):
    """Collapse sheet-like stretches of a voxel skeleton onto their centre curve.

    A rim deeper than it is wide (deepen_frame.py: 1.1 x 2.6 mm) skeletonises to a narrow SHEET, not a line, and
    summing neighbour pairs over a sheet counts its area as length (grandma 70th: centre line 68 -> 544 mm, free span
    5 -> 76 mm for a rim that only gained material). Each point whose neighbourhood (radius r mm) spreads more than
    `width` voxels across its main direction moves to the local centre, across the direction only, never along it.
    A line skeleton is left as it is. Returns (points, free) with points as int voxel coords, deduplicated; a merged
    point is free when at least half of the points that landed on it were free."""
    P = si.astype(np.float64)
    moved = False
    for _ in range(iters):
        T = cKDTree(P)
        nb = T.query_ball_point(P, r / vx)
        Q = P.copy()
        for i, n in enumerate(nb):
            if len(n) < 6:
                continue
            X = P[n]
            m = X.mean(0)
            w, v = np.linalg.eigh(np.cov((X - m).T))
            if np.sqrt(max(w[1], 0.0)) < width:
                continue                                   # already a line here
            t = v[:, 2]
            d = m - P[i]
            Q[i] = P[i] + d - (d @ t) * t
            moved = True
        P = Q
    if not moved:
        return si, free
    R = np.round(P).astype(np.int64)
    U, inv = np.unique(R, axis=0, return_inverse=True)
    inv = inv.ravel()
    fr = np.bincount(inv, weights=free.astype(float), minlength=len(U)) / np.bincount(inv, minlength=len(U))
    return U, fr >= 0.5


def analyse(V, F, L, vx=0.2, core_r=1.75, stick=1.0, join=6.0, min_vol=1.5, log=print, box=None):
    """Find thin features and measure them.  Returns (features, ctx); ctx carries the voxel fields for the slice step."""
    from skimage.morphology import skeletonize
    ext = np.ptp(V, 0) if box is None else np.minimum(np.ptp(V, 0), np.ptp(np.asarray(box, float).reshape(3, 2), 1))
    while np.prod(ext / vx + 5) > MAX_VOX:
        vx = round(vx + 0.05, 2)
        log(f"  model too large for the voxel budget: voxel size raised to {vx} mm (use --box for full detail)")
    solid, org = voxelize(V, F, vx, box)
    if not solid.any():             # 2026-12-24: files with a strength box were read twice, the solid came out empty and the gate had nothing to test
        raise SystemExit("FAIL: the model came out empty (read twice, or not closed): nothing was tested")
    shp = solid.shape
    log(f"  voxels {shp[0]} x {shp[1]} x {shp[2]} at {vx} mm; solid {solid.sum() * vx ** 3 / 1000:.1f} cm3")
    vol = abs(np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum()) / 6
    if box is None and solid.sum() * vx ** 3 < .5 * vol:   # 2026-12-22: a 3MF with a modifier box was read twice, cancelled out, and "passed" with 0 parts
        raise SystemExit("FRAGILE GATE FAIL: the model was not read as a solid (modifier boxes in the 3MF?): pass the .npz + --print-3mf")
    e1 = _edt(solid, vx)
    er = e1 > core_r
    del e1
    core = solid & (_edt(~er, vx) <= core_r + 0.5 * vx) if er.any() else np.zeros_like(solid)
    del er
    thin = solid & ~core
    dcore = _edt(~core, vx) if core.any() else np.full(shp, 1e3, np.float32)
    seeds = thin & (dcore > stick)
    lab, nlab = ndimage.label(seeds, structure=np.ones((3, 3, 3)))
    vol = np.bincount(lab.ravel(), minlength=nlab + 1) * vx ** 3
    keep = np.flatnonzero(vol >= min_vol)
    keep = keep[keep > 0]
    # geodesic path length to the body through thin material
    tidx = np.flatnonzero(thin.ravel())
    g_thin = np.full(len(tidx), np.inf, np.float32)
    if len(tidx):
        strides = np.array([shp[1] * shp[2], shp[2], 1])
        rows, cols, wts = [], [], []
        ti, tj, tk = np.unravel_index(tidx, shp)
        for o in OFF13:
            okb = ((ti + o[0] < shp[0]) & (tj + o[1] < shp[1]) & (tj + o[1] >= 0) & (tk + o[2] < shp[2]) & (tk + o[2] >= 0))
            nb = tidx[okb] + int(np.dot(o, strides))
            pos = np.searchsorted(tidx, nb)
            pos[pos >= len(tidx)] = 0
            hit = tidx[pos] == nb
            rows.append(np.flatnonzero(okb)[hit])
            cols.append(pos[hit])
            wts.append(np.full(int(hit.sum()), vx * float(np.linalg.norm(o)), np.float32))
        n = len(tidx)
        src = np.flatnonzero(dcore.ravel()[tidx] <= vx * 1.01)
        r_ = np.concatenate(rows + [np.full(len(src), n)])
        c_ = np.concatenate(cols + [src])
        w_ = np.concatenate(wts + [dcore.ravel()[tidx][src]])
        G = sparse.csr_matrix((w_, (r_, c_)), shape=(n + 1, n + 1))
        g_thin = dijkstra(G, directed=False, indices=n)[:n].astype(np.float32)
    # label per voxel from the surface faces (for colour and the picture)
    cen = V[F].mean(1)
    cidx = np.floor((cen - org) / vx).astype(np.int64)
    inb_ = ((cidx >= 0) & (cidx < np.array(shp))).all(1)
    cflat = np.ravel_multi_index(cidx[inb_].T, shp)
    vlab = np.full(solid.size, 255, np.uint8)
    vlab[cflat] = np.clip(L[inb_], 0, 254).astype(np.uint8)
    feats = []
    ctree = None
    fid_of = np.zeros(nlab + 1, np.int32)
    slices = ndimage.find_objects(lab)
    for k in keep:
        sl = slices[k - 1]
        pad = int(np.ceil(3.4 / vx))
        sl2 = tuple(slice(max(0, s.start - pad), min(d, s.stop + pad)) for s, d in zip(sl, shp))
        o2 = np.array([s.start for s in sl2])
        comp = lab[sl2] == k
        ci = np.argwhere(comp)
        fl = np.ravel_multi_index((ci + o2).T, shp)
        gv = g_thin[np.searchsorted(tidx, fl)]
        reach = float(np.nanmax(np.where(np.isfinite(gv), gv, np.nan))) if np.isfinite(gv).any() else float("inf")
        labs = vlab[fl]
        labs = labs[labs != 255]
        if len(labs) < 20:                                     # coarse mesh: few face centres fall in the feature
            if ctree is None:
                ctree = cKDTree(cen)
            pick = ci[:: max(1, len(ci) // 200)]
            labs = np.clip(L[ctree.query(org + (pick + o2 + 0.5) * vx)[1]], 0, 254)
        colour = int(np.bincount(labs).argmax()) if len(labs) else -1
        sk = skeletonize(comp)
        si = np.argwhere(sk)
        f = {"id": len(feats) + 1, "label": colour, "volume_mm3": round(float(vol[k]), 1),
             "centre": [round(float(x), 1) for x in org + (ci.mean(0) + o2 + 0.5) * vx],
             "bbox_min": [round(float(x), 1) for x in org + (ci.min(0) + o2) * vx],
             "bbox_max": [round(float(x), 1) for x in org + (ci.max(0) + o2 + 1) * vx],
             "reach_mm": round(reach, 1)}
        fid_of[k] = f["id"]
        if len(si) >= 2:
            sg = g_thin[np.searchsorted(tidx, np.ravel_multi_index((si + o2).T, shp))]
            free = ~(sg <= join)
            si, free = _curve_skeleton(si, free, vx)
            pairs = cKDTree(si).query_pairs(1.75, output_type="ndarray")
            plen = np.linalg.norm((si[pairs[:, 0]] - si[pairs[:, 1]]).astype(float), axis=1) * vx if len(pairs) else np.zeros(0)
            total = float(plen.sum()) or len(si) * vx
            bothfree = free[pairs[:, 0]] & free[pairs[:, 1]] if len(pairs) else np.zeros(0, bool)
            span = 0.0
            if bothfree.any():
                A_ = sparse.coo_matrix((np.ones(int(bothfree.sum())), (pairs[bothfree, 0], pairs[bothfree, 1])),
                                       shape=(len(si),) * 2)
                ncomp, cl = sparse.csgraph.connected_components(A_, directed=False)
                span = float(np.bincount(cl[pairs[bothfree, 0]], weights=plen[bothfree], minlength=ncomp).max())
            free_len = float(plen[bothfree].sum())
            # true cross-sections on the centre line
            near = (_edt(~comp, vx) <= 3.2) & solid[sl2]
            pts = np.argwhere(near).astype(np.float32) * vx
            tree = cKDTree(pts)
            sktree = cKDTree(si * vx)
            step = max(1, int(round(0.6 / vx)))
            order = np.arange(0, len(si), step)
            secs, sfree, sq = [], [], []
            for q in order:
                c0 = si[q] * vx
                nbr = sktree.query_ball_point(c0, 1.5)
                if len(nbr) < 4:
                    continue
                P = si[nbr] * vx
                w, v = np.linalg.eigh(np.cov((P - P.mean(0)).T))
                if w[2] < 4 * max(w[1], 1e-9) and len(nbr) > 40:
                    continue                                   # sheet-like skeleton (a plate): not a strut
                t = v[:, 2]
                b = np.array(tree.query_ball_point(c0, 3.0))
                if not len(b):
                    continue
                dvec = pts[b] - c0
                along = dvec @ t
                m = np.abs(along) < 2 * vx                     # triangular weight: unbiased on the voxel lattice
                if not m.any():
                    continue
                u_ = v[:, 0]; v_ = v[:, 1]
                gi = np.round(dvec[m] @ u_ / vx).astype(int); gj = np.round(dvec[m] @ v_ / vx).astype(int)
                R_ = int(3.0 / vx) + 1
                img = np.zeros((2 * R_ + 1, 2 * R_ + 1), np.float64)
                np.add.at(img, (gi + R_, gj + R_), 1.0 - np.abs(along[m]) / (2 * vx))
                l2, _ = ndimage.label(img > 0, structure=np.ones((3, 3)))
                c_lab = l2[R_, R_]
                if c_lab == 0:
                    d2 = ndimage.distance_transform_edt(l2 == 0, return_distances=False, return_indices=True)
                    c_lab = l2[d2[0][R_, R_], d2[1][R_, R_]]
                selc = l2 == c_lab
                area = float(img[selc].sum()) * vx * vx / 2.0
                rr = np.hypot(*(np.argwhere(selc) - R_).T).max() * vx
                if rr > 2.7:
                    area = max(area, 12.0)                     # runs into the body: not a thin section
                secs.append(min(area, 12.0)); sfree.append(bool(free[q])); sq.append(q)
            secs = np.array(secs); sfree = np.array(sfree, bool)
            # where to reinforce: the thinnest sections and the free centre line, in model mm
            xyz = lambda q_: [round(float(c), 2) for c in org + (si[q_] + o2 + 0.5) * vx]
            f["weak_points"] = [xyz(sq[i]) + [round(float(secs[i]), 2), bool(sfree[i])] for i in np.argsort(secs)[:8]]
            fq = np.flatnonzero(free)
            f["free_xyz"] = [xyz(q_) for q_ in fq[:: max(1, len(fq) // 60)]]
            f.update({"centre_line_mm": round(total, 1), "joined_pct": round(100 * (1 - free_len / total), 0),
                      "free_span_mm": round(span, 1), "free_len_mm": round(free_len, 1)})
            if len(secs):
                f["section_min_mm2"] = round(float(np.percentile(secs, 5)), 2)
                f["section_median_mm2"] = round(float(np.median(secs)), 2)
            if sfree.any():
                f["free_section_median_mm2"] = round(float(np.median(secs[sfree])), 2)
                f["free_section_min_mm2"] = round(float(np.percentile(secs[sfree], 5)), 2)
                a_ = f["free_section_min_mm2"]
                f["lever_break_N"] = round(SIGMA * a_ ** 1.5 / 6.0 / max(reach, 1.0), 2)
                f["slenderness"] = round(span / max(np.sqrt(f["free_section_median_mm2"]), 1e-6), 1)
        else:
            f.update({"centre_line_mm": 0.0, "joined_pct": 100.0, "free_span_mm": 0.0, "free_len_mm": 0.0})
        feats.append(f)
    ctx = dict(solid=solid, org=org, vx=vx, lab=lab, fid_of=fid_of, tidx=tidx, g_thin=g_thin, join=join, vlab=vlab,
               shape=shp)
    return feats, ctx


def judge(feats, frame_labels=()):
    """Add 'fail' reasons per feature (geometry rules)."""
    for f in feats:
        why = []
        span, fl = f.get("free_span_mm", 0.0), f.get("free_len_mm", 0.0)
        if span > TH["free_span_mm"]:
            why.append(f"free span {span} mm > {TH['free_span_mm']}")
        if span > 6.0 and f.get("joined_pct", 100) < TH["joined_pct"]:
            why.append(f"joined {f['joined_pct']:.0f} % < {TH['joined_pct']:.0f} %")
        if fl >= 2.0 and f.get("free_section_median_mm2", 99) < TH["free_section_mm2"]:
            why.append(f"free section {f['free_section_median_mm2']} mm2 < {TH['free_section_mm2']}")
        if (f["label"] in tuple(frame_labels) or f.get("centre_line_mm", 0) >= 25) and f.get("section_min_mm2", 99) < TH["neck_mm2"]:
            why.append(f"thinnest section {f['section_min_mm2']} mm2 < {TH['neck_mm2']} (joined parts count too)")
        f["fail"] = why
        f["frame"] = f["label"] in tuple(frame_labels)
    return feats


# ---------------------------------------------------------------- slicer
def parse_gcode(path, only=""):
    """[(type, z, [(x, y), ...]), ...] for every extruding path (only = paths whose type starts with this, lower case)."""
    import fast3mf                                            # machine-code reader, same answer (selftest_fast3mf.py)
    g = fast3mf.gcode(path)
    if g is not None:
        x, y, br = g["x"].copy(), g["y"].copy(), g["kind"] == -2
        i = np.arange(len(x)); i[br] = 0; i = np.maximum.accumulate(i); x, y = x[i], y[i]
        px, py = np.r_[np.nan, x[:-1]], np.r_[np.nan, y[:-1]]
        ext = g["moved"] & (g["e"] > 0) & np.isfinite(px)
        st = np.flatnonzero(ext & ~np.r_[False, ext[:-1]]); en = np.flatnonzero(ext & ~np.r_[ext[1:], False]) + 1
        nm = g["kinds"] + [""]; keep = np.array([n.lower().startswith(only) for n in nm])
        return [[nm[g["kind"][u]], float(g["z"][u]), [(float(px[u]), float(py[u]))] + list(zip(x[u:v].tolist(), y[u:v].tolist()))]
                for u, v in zip(st, en) if keep[g["kind"][u]]]
    paths, cur, zc, typ, x, y = [], None, 0.0, "", None, None
    for line in open(path, encoding="utf-8", errors="ignore"):
        if line.startswith(";Z:"):
            zc = float(line[3:]); cur = None; continue
        if line.startswith(";TYPE:"):
            typ = line[6:].strip(); cur = None; continue
        if line.startswith(("G1 ", "G0 ", "G2 ", "G3 ")):       # arcs are taken as their chord
            mx, my, me = re.search(r"X([-\d.]+)", line), re.search(r"Y([-\d.]+)", line), re.search(r"E([-\d.]+)", line)
            px, py = x, y
            if mx: x = float(mx.group(1))
            if my: y = float(my.group(1))
            if me and float(me.group(1)) > 0 and (mx or my) and px is not None:
                if cur is None:
                    cur = [typ, zc, [(px, py)]]; paths.append(cur)
                cur[2].append((x, y))
            else:
                cur = None
    return paths


def gcode_to_model(slice_dir, V):
    """Function mapping G-code points to the coordinates of V (the sliced object is V rotated/translated)."""
    z = zipfile.ZipFile(Path(slice_dir) / "sliced.3mf")
    tr = re.findall(r'<item objectid="\d+"[^>]*transform="([^"]+)"', z.read("3D/3dmodel.model").decode())[0]
    t = np.array([float(v) for v in tr.split()]).reshape(4, 3)
    R, T = t[:3], t[3]
    lo, hi = None, None
    for n in sorted(n for n in z.namelist() if n.startswith("3D/Objects/")) or ["3D/3dmodel.model"]:
        xml = z.read(n)
        import fast3mf
        fast = fast3mf.parse_mesh(xml) if xml.count(b"<object") == 1 else None
        vs = fast[0] if fast is not None else np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', xml), float)
        if len(vs):
            lo = vs.min(0) if lo is None else np.minimum(lo, vs.min(0))
            hi = vs.max(0) if hi is None else np.maximum(hi, vs.max(0))
    off = V.min(0) - lo                       # same geometry: a translation between the file's object and V
    Ri = np.linalg.inv(R)
    return lambda G: (np.asarray(G, float) - T) @ Ri + off


def slice_check(model3mf, V, feats, ctx, out, tilt=0.0, log=print, slice_set=()):
    sd = Path(out) / "slice"
    cmd = [sys.executable, str(HERE / "slice_cli.py"), str(model3mf), "-o", str(sd),
           "--set", "process.enable_support=1", "--set", "process.support_type=tree(auto)",
           "--set", "process.support_on_build_plate_only=1", "--set", "process.support_threshold_angle=30",
           "--label", "fragile"]
    for s in slice_set:                 # e.g. the owner's own settings: process.support_on_build_plate_only=0
        cmd += ["--set", s]
    if tilt:
        cmd += ["--tilt-x", str(tilt)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    (Path(out) / "slice.log").write_text(r.stdout + r.stderr, encoding="utf-8")
    gc = sd / "plate_1.gcode"
    if r.returncode or not gc.is_file():
        return {"error": "slice failed, see slice.log"}
    return contacts_check(gc, sd, V, feats, ctx, log)


def contacts_check(gcode, slice_dir, V, feats, ctx, log=print):
    solid, org, vx, lab, shp = ctx["solid"], ctx["org"], ctx["vx"], ctx["lab"], ctx["shape"]
    conv = gcode_to_model(slice_dir, V)
    paths = parse_gcode(gcode, "support interface") + parse_gcode(gcode, "bridge")   # the two kinds used below
    sup = [conv(np.c_[np.array(p[1:]), np.full(len(p) - 1, zc)]) for typ, zc, p in paths
           if typ.lower().startswith("support interface")]
    P = np.vstack(sup) if sup else np.zeros((0, 3))
    res = {"support_interface_moves": int(len(P)), "touch_thin": 0, "touch_thin_free": 0, "trapped": 0, "per_feature": {}}
    byf = {f["id"]: f for f in feats}
    for f in feats:
        f.update({"touches": 0, "touches_free": 0, "touches_trapped": 0})
    if len(P):
        ijk = np.floor((P - org) / vx).astype(np.int64)
        inb = ((ijk >= 0) & (ijk < np.array(shp) - 6)).all(1)
        ijk = ijk[inb]
        fid = np.zeros(len(ijk), np.int32); gval = np.zeros(len(ijk), np.float32); kz = np.full(len(ijk), -1)
        for dk in range(0, 6):                                 # the model starts within ~1 mm above the interface
            todo = kz < 0
            s_ = solid[ijk[todo, 0], ijk[todo, 1], ijk[todo, 2] + dk]
            idx = np.flatnonzero(todo)[s_]
            kz[idx] = ijk[idx, 2] + dk
        hit = kz >= 0
        hi = ijk[hit]; hk = kz[hit]
        res["touch_model"] = int(hit.sum())
        # the touched voxel may be skin-thin: take the feature of any seed voxel within 3 cells above
        f_here = np.zeros(len(hi), np.int32)
        for dk in range(0, 4):
            l_ = ctx["fid_of"][lab[hi[:, 0], hi[:, 1], np.minimum(hk + dk, shp[2] - 1)]]
            f_here = np.where(f_here == 0, l_, f_here)
        flat = np.ravel_multi_index((hi[:, 0], hi[:, 1], hk), shp)
        pos = np.clip(np.searchsorted(ctx["tidx"], flat), 0, max(0, len(ctx["tidx"]) - 1))
        isthin = len(ctx["tidx"]) > 0
        g = np.where((ctx["tidx"][pos] == flat) if isthin else False, ctx["g_thin"][pos] if isthin else 0, 0.0)
        free = g > ctx["join"]
        # trapped = the touch is INSIDE AN OPENING of its own thin feature (a lens, a ring, a loop): from the air
        # just under the touch, along a horizontal axis the first solid met on BOTH sides (within 15 mm) is the
        # SAME thin feature (eight axes tried).  The support branch there has to be levered out through the ring.
        trapped = np.zeros(len(hi), bool)
        cand = np.flatnonzero(f_here > 0)
        if len(cand):
            fgrid = ctx["fid_of"]
            steps = int(15.0 / vx)
            hi_b = np.array(shp) - 1
            for drop in (1, 3, 5):
                start = np.c_[hi[cand, 0], hi[cand, 1], np.maximum(ijk[hit][cand, 2] - drop, 0)]
                for ang in np.radians(np.arange(0, 180, 22.5)):          # eight horizontal axes
                    got = []
                    for sgn in (-1, 1):
                        fpos = start.astype(float); alive = ~solid[start[:, 0], start[:, 1], start[:, 2]]
                        found = np.zeros(len(cand), bool)
                        dstep = sgn * np.array([np.cos(ang), np.sin(ang), 0.0])
                        for _ in range(steps):
                            fpos[alive] += dstep
                            pos = np.round(fpos).astype(np.int64)
                            alive &= ((pos >= 0) & (pos <= hi_b)).all(1)
                            pc = np.clip(pos, 0, hi_b)
                            s_ = solid[pc[:, 0], pc[:, 1], pc[:, 2]] & alive
                            found |= s_ & (fgrid[lab[pc[:, 0], pc[:, 1], pc[:, 2]]] == f_here[cand])
                            alive &= ~s_
                            if not alive.any():
                                break
                        got.append(found)
                    trapped[cand] |= got[0] & got[1]
        on = f_here > 0
        res.update({"touch_thin": int(on.sum()), "touch_thin_free": int((on & free).sum()), "trapped": int(trapped.sum()),
                    "touch_joined_pct": round(100.0 * float((on & ~free).sum()) / max(1, int(on.sum())), 0)})
        for fi in np.unique(f_here[on]):
            m = f_here == fi
            byf[int(fi)].update({"touches": int(m.sum()), "touches_free": int((m & free).sum()),
                                 "touches_trapped": int((m & trapped).sum())})
        # where the bad touches are, in model mm (voxel centres): fragile_fix / a blocker patch can aim at them
        bad = on & (free | trapped)
        res["bad_touch_xyz"] = [[round(float(c), 2) for c in org + (np.r_[i_, j_, k_] + 0.5) * vx] + [int(fi_)]
                                for (i_, j_), k_, fi_ in zip(hi[bad, :2], hk[bad], f_here[bad])][:500]
    # bridges printed on thin features
    longest = 0.0
    stree = cKDTree(P) if len(P) else None
    for typ, zc, p in paths:
        if typ != "Bridge":
            continue
        G = conv(np.c_[np.array(p), np.full(len(p), zc)])
        seg = np.linalg.norm(np.diff(G, axis=0), axis=1)
        if seg.sum() < 3.0:
            continue
        # sample the whole path; the longest stretch with nothing under it (no model 1-2 layers below, no support
        # interface), broken at every turn of the zigzag
        qs, brk = [], []
        for s_i in range(len(seg)):
            m_ = max(1, int(np.ceil(seg[s_i] / 0.15)))
            qs.append(G[s_i] + (np.arange(m_)[:, None] + 0.5) / m_ * (G[s_i + 1] - G[s_i]))
            turn = False
            if s_i:
                a_, b_ = G[s_i] - G[s_i - 1], G[s_i + 1] - G[s_i]
                turn = float(a_ @ b_) < 0.7 * float(np.linalg.norm(a_) * np.linalg.norm(b_) + 1e-12)
            brk.append(np.r_[turn, np.zeros(m_ - 1, bool)])
        q = np.vstack(qs); brk = np.concatenate(brk)
        ds = np.r_[0.0, np.linalg.norm(np.diff(q, axis=0), axis=1)]
        qi = np.floor((q - [0, 0, 0.7] - org) / vx).astype(int)
        okq = ((qi >= 1) & (qi < np.array(shp) - 4)).all(1)
        if not okq.any():
            continue
        fq = np.zeros(len(q), np.int32)
        for dk in (2, 3, 4):                                    # the line itself, in the model
            fq[okq] = np.maximum(fq[okq], ctx["fid_of"][lab[qi[okq, 0], qi[okq, 1], qi[okq, 2] + dk]])
        if not (fq > 0).any():
            continue
        under = ~okq
        under[okq] |= solid[qi[okq, 0], qi[okq, 1], qi[okq, 2]]
        if stree is not None:
            under |= stree.query(q - [0, 0, 0.3])[0] < 0.7
        run_ = best = 0.0
        hasf = False; bestf = 0
        for u_, b_, d_, f_ in zip(under, brk, ds, fq):
            if u_ or b_:
                run_ = 0.0; hasf = False
            if not u_:
                run_ += d_; hasf = hasf or f_ > 0
                if hasf and run_ > best:
                    best = run_; bestf = int(f_) or bestf
        if best > 0:
            longest = max(longest, float(best))
            fi = bestf or int(fq[fq > 0][0])
            byf[fi]["bridge_mm"] = round(max(byf[fi].get("bridge_mm", 0.0), float(best)), 1)
    res["longest_bridge_on_thin_mm"] = round(longest, 1)
    for f in feats:
        if f.get("touches_trapped", 0) > TH["trapped_touches"]:
            f["fail"].append(f"{f['touches_trapped']} support touches trapped inside an opening")
        if f.get("touches", 0) >= 10 and 100.0 * (f["touches"] - f["touches_free"]) / f["touches"] < TH["touch_joined_pct"]:
            f["fail"].append(f"only {100 * (f['touches'] - f['touches_free']) // f['touches']} % of {f['touches']} "
                             f"support touches on joined material")
        if f.get("bridge_mm", 0) > TH["bridge_mm"]:
            f["fail"].append(f"bridge {f['bridge_mm']} mm > {TH['bridge_mm']}")
    return res


# ---------------------------------------------------------------- picture
def picture(feats, ctx, hexes, out_png):
    from PIL import Image, ImageDraw
    solid, org, vx, lab, shp = ctx["solid"], ctx["org"], ctx["vx"], ctx["lab"], ctx["shape"]
    hexes = hexes or DEFAULT_HEX
    pal = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] if h else [200, 200, 200]
                    for h in (list(hexes) + DEFAULT_HEX)[:255]] + [[200, 200, 200]] * 256, float)[:256]
    vl = ctx["vlab"].reshape(shp)
    failing = {f["id"]: f for f in feats if f["fail"]}
    fmask = np.isin(ctx["fid_of"][lab], list(failing)) if failing else np.zeros(shp, bool)
    S = 2 if max(shp) * 2 * 4 < 5200 else 1
    try:
        from PIL import ImageFont
        font = ImageFont.truetype("arial.ttf", 15)
    except OSError:
        font = None
    tiles = []
    for name, ax, flip in (("front (-y)", 1, False), ("right (+x)", 0, True), ("back (+y)", 1, True), ("left (-x)", 0, False)):
        s = solid if not flip else np.flip(solid, axis=ax)
        first = np.argmax(s, axis=ax); anyh = s.any(axis=ax)
        vls = vl if not flip else np.flip(vl, axis=ax)
        fms = fmask if not flip else np.flip(fmask, axis=ax)
        colr = np.take_along_axis(vls, np.expand_dims(first, ax), ax).squeeze(ax)
        unk = (colr == 255) & anyh
        if unk.any() and (~unk & anyh).any():           # voxels without a face centre: nearest labelled pixel
            ii = ndimage.distance_transform_edt(unk | ~anyh, return_distances=False, return_indices=True)
            colr = colr[ii[0], ii[1]]
        red = np.zeros_like(anyh)
        for dd in range(0, 4):                          # failing feature at (or just under) the visible surface
            red |= np.take_along_axis(fms, np.expand_dims(np.minimum(first + dd, s.shape[ax] - 1), ax), ax).squeeze(ax)
        red &= anyh
        dz = np.gradient(first.astype(float))
        shade = np.clip(1.0 - 0.12 * np.hypot(dz[0], dz[1]), 0.45, 1.0)
        img = pal[colr] * shade[..., None]
        img[red] = img[red] * 0.35 + np.array([255, 40, 20]) * 0.65
        img[~anyh] = 238
        img = np.transpose(img, (1, 0, 2))[::-1]            # rows = z down, cols = horizontal
        mirror = (ax == 1 and flip) or (ax == 0 and not flip)
        if mirror:
            img = img[:, ::-1]
        im = Image.fromarray(img.clip(0, 255).astype(np.uint8)).resize((img.shape[1] * S, img.shape[0] * S), Image.NEAREST)
        dr = ImageDraw.Draw(im)
        hax = 0 if ax == 1 else 1
        for f in failing.values():
            lo_ = (np.array(f["bbox_min"]) - org) / vx; hi_ = (np.array(f["bbox_max"]) - org) / vx
            h0, h1 = lo_[hax], hi_[hax]
            if mirror:
                h0, h1 = shp[hax] - hi_[hax], shp[hax] - lo_[hax]
            z0, z1 = shp[2] - hi_[2], shp[2] - lo_[2]
            cx, cy = 0.5 * (h0 + h1) * S, 0.5 * (z0 + z1) * S
            rad = max(0.5 * np.hypot(h1 - h0, z1 - z0) * S + 6, 14)
            dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(255, 0, 0), width=3)
            dr.text((cx + rad * 0.72, cy - rad * 0.72 - 14), str(f["id"]), fill=(255, 0, 0), font=font)
        dr.text((6, 4), name, fill=(0, 0, 0), font=font)
        tiles.append(im)
    W = sum(t.size[0] for t in tiles) + 8 * (len(tiles) - 1); H = max(t.size[1] for t in tiles)
    lines = [f"{f['id']}: " + "; ".join(f["fail"]) for f in failing.values()] or ["no failing thin feature"]
    sheet = Image.new("RGB", (W, H + 20 * len(lines) + 10), "white")
    x = 0
    for t in tiles:
        sheet.paste(t, (x, 0)); x += t.size[0] + 8
    dr = ImageDraw.Draw(sheet)
    for i, ln in enumerate(lines):
        dr.text((6, H + 4 + 20 * i), ln[:220], fill=(160, 0, 0) if failing else (0, 110, 0), font=font)
    sheet.save(out_png)


# ---------------------------------------------------------------- main
def run(model, out, slice_=False, tilt=0.0, frame_labels=(), print_3mf=None, vox=0.2, core=1.75, stick=1.0, join=6.0,
        log=print, gcode_dir=None, box=None, slice_set=()):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    V, F, L, hexes = load_model(model)
    feats, ctx = analyse(V, F, L, vox, core, stick, join, log=log, box=box)
    vox = ctx["vx"]
    judge(feats, frame_labels)
    sres = None
    three = Path(print_3mf) if print_3mf else (Path(model) if Path(model).suffix.lower() == ".3mf" else None)
    if gcode_dir:
        sres = contacts_check(Path(gcode_dir) / "plate_1.gcode", gcode_dir, V, feats, ctx, log)
    elif slice_:
        if three is None:
            raise SystemExit("--slice needs the print 3MF: pass a .3mf, or --print-3mf with an .npz")
        sres = slice_check(three, V, feats, ctx, out, tilt, log, slice_set)
    bad = [f for f in feats if f["fail"]]
    rep = {"model": str(model), "pass": not bad and not (sres or {}).get("error"), "thresholds": TH,
           "settings": {"vox": vox, "core": core, "stick": stick, "join": join, "tilt_x": tilt, "sliced": sres is not None},
           "features_found": len(feats), "failing": [f["id"] for f in bad], "slice": sres, "features": feats}
    (out / "fragile.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    try:
        picture(feats, ctx, hexes, out / "fragile.png")
    except Exception as e:                                     # the picture never decides the gate
        log(f"  picture failed: {e}")
    show = sorted(feats, key=lambda f: (not f["fail"], -f.get("free_len_mm", 0)))
    for f in show[:14]:
        if not f["fail"] and f.get("free_len_mm", 0) < 2 and not f.get("touches"):
            continue
        t = (f" touches {f.get('touches', 0)} (free {f.get('touches_free', 0)}, trapped {f.get('touches_trapped', 0)})"
             if sres else "")
        log(f"  {'FAIL' if f['fail'] else 'ok  '} #{f['id']} label {f['label']} at {f['centre']}: centre line "
            f"{f.get('centre_line_mm')} mm, joined {f.get('joined_pct'):.0f} %, free span {f.get('free_span_mm')} mm, "
            f"free section {f.get('free_section_median_mm2', '-')} mm2, lever {f.get('lever_break_N', '-')} N{t}"
            + (("  <- " + "; ".join(f["fail"])) if f["fail"] else ""))
    if sres and not sres.get("error"):
        log(f"  supports: {sres['touch_thin']} interface moves on thin features, {sres['touch_thin_free']} on free "
            f"material, {sres['trapped']} trapped in an opening; longest bridge on a thin feature "
            f"{sres['longest_bridge_on_thin_mm']} mm")
    log(f"FRAGILE GATE {'PASS' if rep['pass'] else 'FAIL'}: {len(feats)} thin features, {len(bad)} failing"
        + ("" if sres else "  (NOT sliced: support touches not checked)") + f"  -> {out / 'fragile.json'}")
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", type=Path, help="painted print 3MF, or a working npz (v, f, l)")
    ap.add_argument("-o", "--out", type=Path, required=True, help="output folder (fragile.json, fragile.png, slice/)")
    ap.add_argument("--slice", action="store_true", help="slice with Orca tree supports and check the real contacts")
    ap.add_argument("--gcode-dir", type=Path, help="use an existing slice folder (plate_1.gcode + sliced.3mf)")
    ap.add_argument("--print-3mf", type=Path, help="the 3MF to slice when the model is an npz (same geometry)")
    ap.add_argument("--tilt-x", type=float, default=0.0, help="print tilt for the slice (deg about X; 0 = upright)")
    ap.add_argument("--frame-labels", type=int, nargs="*", default=[], help="labels/slots that are glasses frames "
                    "(marks them for fragile_fix.py; the gate itself checks every colour)")
    ap.add_argument("--box", type=float, nargs=6, metavar=("X0", "X1", "Y0", "Y1", "Z0", "Z1"),
                    help="check only this region (a big group model: one head at full detail)")
    ap.add_argument("--slice-set", action="append", default=[], metavar="KIND.KEY=VALUE",
                    help="extra slicer setting for --slice, after the gate's own (repeatable). The owner's projects use "
                    "process.support_on_build_plate_only=0 and process.layer_height=0.16 (grandpa, 2026-12-03)")
    ap.add_argument("--vox", type=float, default=0.2, help="voxel size, mm")
    ap.add_argument("--core", type=float, default=1.75, help="body = solid opened with this radius, mm")
    ap.add_argument("--stick", type=float, default=1.0, help="a feature stands at least this far off the body, mm")
    ap.add_argument("--join", type=float, default=6.0, help="path to the body up to this length counts as joined, mm")
    a = ap.parse_args(argv)
    rep = run(a.model, a.out, a.slice, a.tilt_x, a.frame_labels, a.print_3mf, a.vox, a.core, a.stick, a.join,
              gcode_dir=a.gcode_dir, box=a.box, slice_set=a.slice_set)
    return 0 if rep["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
