"""Mapping Tripo segmentation output back onto the source mesh.

Tripo returns parts renormalised into a unit box while the source mesh is in
millimetres, and usually in a different up-axis convention.  Two bugs live here
and both produce output that looks superficially fine:

  * per-part centring.  Computing a transform per part re-scales each part to
    the full model; the tell is every part reporting the whole z-range and a
    match error of roughly the model's own size.  The transform must be ONE
    global affine.

  * skipping the mapping entirely.  Then the label map degenerates, and the
    caller silently emits exactly the per-vertex result it was supposed to
    improve on.  Tell-tale: "100.00% unclaimed -> nearest neighbour" and
    "0.0% of faces differ".

So the health check is the match error, and it must read 0.000 mm mean and max.
Anything else means the alignment is wrong: stop and fix it rather than
accepting a fuzzy transfer.  This module searches the 24 axis-aligned
orientations and picks the one that actually minimises that error, then reports
it, so a wrong guess cannot pass silently.
"""

from __future__ import annotations

import itertools

import numpy as np
from scipy.spatial import cKDTree


def _orientations():
    """The 24 rotations that map axes onto axes (proper rotations only)."""
    out = []
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((1, -1), repeat=3):
            M = np.zeros((3, 3))
            for i, p in enumerate(perm):
                M[i, p] = signs[i]
            if abs(np.linalg.det(M) - 1.0) < 1e-9:
                out.append((perm, signs, M))
    return out


_ORIENTATIONS = _orientations()


def _fit_scale_offset(src: np.ndarray, part: np.ndarray):
    s_min, s_max = src.min(axis=0), src.max(axis=0)
    p_min, p_max = part.min(axis=0), part.max(axis=0)
    s_ext = s_max - s_min
    p_ext = np.maximum(p_max - p_min, 1e-12)
    scale = float(np.median(s_ext / p_ext))
    offset = (s_min + s_max) / 2.0 - scale * (p_min + p_max) / 2.0
    return scale, offset


def make_transform(src_vertices: np.ndarray, part_vertices: np.ndarray,
                   sample: int = 4000, seed: int = 0, verbose: bool = True):
    """Return (fn, stats) where fn maps part space -> source space.

    ONE transform for all parts. Never call this per part.
    """
    rng = np.random.default_rng(seed)
    src = np.asarray(src_vertices, dtype=np.float64)
    part = np.asarray(part_vertices, dtype=np.float64)

    tree_src = cKDTree(src if len(src) <= 400_000 else
                       src[rng.choice(len(src), 400_000, replace=False)])
    probe = (part if len(part) <= sample
             else part[rng.choice(len(part), sample, replace=False)])

    best = None
    for perm, signs, M in _ORIENTATIONS:
        rp = part @ M.T
        scale, offset = _fit_scale_offset(src, rp)
        cand = (probe @ M.T) * scale + offset
        d, _ = tree_src.query(cand, k=1, workers=-1)
        score = float(d.mean())
        if best is None or score < best[0]:
            best = (score, float(d.max()), M, scale, offset, perm, signs)

    score, dmax, M, scale, offset, perm, signs = best

    def fn(v: np.ndarray) -> np.ndarray:
        return (np.asarray(v, dtype=np.float64) @ M.T) * scale + offset

    stats = {
        "mean_mm": score,
        "max_mm": dmax,
        "scale": scale,
        "orientation": "".join("xyz"[p] if s > 0 else "xyz"[p].upper()
                               for p, s in zip(perm, signs)),
    }
    if verbose:
        print(f"  part-space -> mm: one global affine, scale={scale:.4f}, "
              f"orientation={stats['orientation']}")
        print(f"  match error: mean {score:.3f} mm, max {dmax:.3f} mm")
        if score > 0.5:
            print("  !! match error should read ~0.000 mm. The alignment is "
                  "wrong -- stop and fix it rather than accepting a fuzzy "
                  "transfer.")
    return fn, stats


def label_faces_from_parts(src_centroids: np.ndarray,
                           part_centroids: list[np.ndarray],
                           tol: float, verbose: bool = True):
    """Assign each source face the index of the nearest part.

    Returns (labels, frac_unclaimed).  A healthy run reports well under 0.1%
    unclaimed; 100% means the transform above is broken and the caller is about
    to emit the per-vertex result while claiming it segmented.
    """
    all_c = np.vstack(part_centroids)
    owner = np.concatenate([np.full(len(c), i, dtype=np.int64)
                            for i, c in enumerate(part_centroids)])
    tree = cKDTree(all_c)
    d, idx = tree.query(src_centroids, k=1, workers=-1)
    labels = owner[idx]
    unclaimed = float((d > tol).mean())
    if verbose:
        print(f"  face labels: {100.0*unclaimed:.2f}% unclaimed -> "
              f"nearest neighbour (tolerance {tol:.3f} mm)")
        if unclaimed > 0.5:
            print("  !! over half the faces unclaimed: the segmentation is "
                  "not aligned with the mesh. The result would silently "
                  "degrade to the per-vertex output.")
    return labels, unclaimed
