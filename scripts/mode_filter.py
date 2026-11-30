#!/usr/bin/env python3
"""Majority (mode) filter on per-face colour labels: removes triangle sawtooth and specks.

    python scripts/mode_filter.py mesh.npz out.npz [--labels labels.npy] [--r 0.5]
        [--share 0.6] [--iter 3] [--protect-labels 5,6] [--protect mask.npy]

Generalised from Codex-figurine `claude works/family-00025-r5/tools/modefilter.py`
(owner 2026-11-30, family v10: "fix colour leaks, smooth edges").  Each face
near a colour boundary takes the label holding more than --share of the
surface area within --r mm (face centroids, same side only: normals within
~70 deg, so the far side of a thin part never votes), for --iter passes.  It
removes the triangle sawtooth along boundaries and the thin slivers left in
grooves without moving a boundary that is already straight.

Protect what is drawn later or must not move: designed eyes, dots and brows
(`--protect mask.npy`, a bool per face) and whole labels (`--protect-labels`).
A protected label is never voted INTO either.  Run it BEFORE contour_split.

mesh.npz: v (mm), f, and l (labels) unless --labels is given.  out.npz: v, f, l.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import meshops  # noqa: E402


def mode_filter(V, F, lab, r=0.5, share=0.6, iters=3, protect=None,
                protect_labels=(), normal_dot=0.34, log=print):
    lab = lab.astype(np.int64).copy()
    nrm, area = meshops.face_normals_areas(V, F)
    c = V[F].mean(1)
    K = int(lab.max()) + 1
    prot = np.zeros(len(F), bool) if protect is None else protect.astype(bool).copy()
    for k in protect_labels:
        prot |= lab == k
    fa, fb, _ = meshops.face_adjacency(F, len(V))
    tree = cKDTree(c)
    for it in range(iters):
        d = lab[fa] != lab[fb]
        bd = np.zeros(len(F), bool)
        bd[fa[d]] = True
        bd[fb[d]] = True
        near = np.flatnonzero(bd)
        if not len(near):
            break
        dd, _ = cKDTree(c[near]).query(c, distance_upper_bound=r + 0.05)
        cand = np.flatnonzero(np.isfinite(dd) & ~prot)
        balls = tree.query_ball_point(c[cand], r, workers=-1)
        new = lab.copy()
        changed = 0
        for f, js in zip(cand, balls):
            js = np.asarray(js)
            js = js[nrm[js] @ nrm[f] > normal_dot]
            w = np.bincount(lab[js], weights=area[js], minlength=K)
            k = int(w.argmax())
            # a protected label never wins a vote (and the runner-up is not
            # promoted instead: the face simply keeps its label)
            if k != lab[f] and w[k] > share * w.sum() and k not in protect_labels:
                new[f] = k
                changed += 1
        lab = new
        log(f"  mode filter pass {it + 1}: {len(cand)} candidate faces, {changed} changed")
        if not changed:
            break
    return lab


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mesh", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--labels", type=Path)
    ap.add_argument("--r", type=float, default=0.5)
    ap.add_argument("--share", type=float, default=0.6)
    ap.add_argument("--iter", type=int, default=3)
    ap.add_argument("--protect", type=Path, help="bool .npy per face")
    ap.add_argument("--protect-labels", default="")
    a = ap.parse_args(argv)
    z = np.load(a.mesh)
    V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
    lab = np.load(a.labels) if a.labels else np.asarray(z["l"])
    prot = np.load(a.protect) if a.protect else None
    pl = tuple(int(x) for x in a.protect_labels.split(",") if x.strip())
    out = mode_filter(V, F, lab, a.r, a.share, a.iter, prot, pl)
    np.savez(a.out, v=V, f=F, l=out.astype(np.uint8))
    print(f"mode filter: {(out != lab).sum()} of {len(F)} faces changed -> {a.out}")


if __name__ == "__main__":
    main()
