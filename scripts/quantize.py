"""Palette fitting and per-vertex colour quantisation.

Shared by colorize_3mf.py and segment_paint_3mf.py so the two tools make
identical colour decisions from identical flags.
"""

from __future__ import annotations

import numpy as np

from colorspace import chroma, srgb_to_lab, to_space


# --------------------------------------------------------------------------
# palette fitting
# --------------------------------------------------------------------------
def kmeans_palette(colors: np.ndarray, k: int, sample: int = 40000,
                   iters: int = 40, seed: int = 0) -> np.ndarray:
    """k-means over vertex colours, in Lab, dropping near-white background.

    Only a SEED for a palette.  Raw cluster means come back shading-averaged
    and muddy and make poor filament choices -- always clean them up by eye
    into saturated, filament-like colours before shipping.
    """
    rng = np.random.default_rng(seed)
    c = np.asarray(colors, dtype=np.float64)
    lab_all = srgb_to_lab(c)
    keep = ~((lab_all[:, 0] > 95) & (chroma(lab_all) < 5))   # drop paper white
    c = c[keep] if keep.sum() > k * 10 else c
    if len(c) > sample:
        c = c[rng.choice(len(c), sample, replace=False)]

    X = srgb_to_lab(c)
    # k-means++ seeding
    cent = [X[rng.integers(len(X))]]
    for _ in range(1, k):
        d = np.min(np.linalg.norm(X[:, None, :] - np.array(cent)[None], axis=2),
                   axis=1) ** 2
        tot = d.sum()
        cent.append(X[rng.choice(len(X), p=d / tot) if tot > 0
                      else rng.integers(len(X))])
    cent = np.array(cent)

    for _ in range(iters):
        d = np.linalg.norm(X[:, None, :] - cent[None], axis=2)
        lab_idx = np.argmin(d, axis=1)
        new = np.array([X[lab_idx == i].mean(axis=0) if (lab_idx == i).any()
                        else cent[i] for i in range(k)])
        if np.allclose(new, cent, atol=1e-3):
            cent = new
            break
        cent = new

    # map centroids back to RGB by nearest actual sample
    out = []
    for i in range(k):
        m = lab_idx == i
        out.append(c[m].mean(axis=0) if m.any() else np.array([128.0, 128, 128]))
    return np.clip(np.array(out), 0, 255).astype(np.uint8)


# --------------------------------------------------------------------------
# quantisation
# --------------------------------------------------------------------------
def quantize(vcol: np.ndarray, palette: np.ndarray, *,
             space: str = "rgb", luma_weight: float = 1.0,
             black_chroma: float = 0.0, dark_below: float | None = None,
             report: bool = True) -> np.ndarray:
    """Snap each colour to a palette slot. Returns (N,) int indices.

    black_chroma
        Gates the DARKEST palette slot on chroma.  Tripo bakes ambient
        occlusion into the texture, and shading is multiplicative: it drives
        lightness AND chroma toward zero, aiming every shaded pixel straight at
        the black centroid.  Real black sits at chroma ~0-1 while a shaded
        garment retains chroma 8-30, so a threshold of 8 separates them.
        This is the single most common defect on human models.

        --luma-weight cannot fix this and makes it marginally worse: black sits
        at chroma 0, so down-weighting lightness HELPS it capture desaturated
        shadow.  Use luma_weight for the other bug -- grey hair snapping to a
        mid-tone garment colour.

    dark_below
        Hard Lab-L floor: below it, the darkest slot; above it, snap among the
        others only.  ALWAYS pair this with space="lab".  In RGB a mid-grey is
        genuinely nearer #C4201E than white, and a white animal's dark mane
        comes out red.
    """
    vcol = np.asarray(vcol, dtype=np.float64)
    palette = np.asarray(palette, dtype=np.float64)
    n_slots = len(palette)
    if n_slots == 1:
        return np.zeros(len(vcol), dtype=np.int64)

    lab_v = srgb_to_lab(vcol)
    lab_p = srgb_to_lab(palette)
    dark_idx = int(np.argmin(lab_p[:, 0]))

    X = to_space(vcol, space, luma_weight)
    P = to_space(palette, space, luma_weight)

    # (N, K) distances -- K is the filament count, so this stays small
    d = np.linalg.norm(X[:, None, :] - P[None, :, :], axis=2)

    if black_chroma and black_chroma > 0:
        C = chroma(lab_v)
        gated = C >= black_chroma
        d[gated, dark_idx] = np.inf
        if report:
            print(f"  --black-chroma {black_chroma:g}: "
                  f"{100.0*gated.mean():.1f}% of vertices barred from the "
                  f"darkest slot (chroma >= {black_chroma:g})")

    if dark_below is not None:
        if space != "lab":
            print("  !! --dark-below without --color-space lab: in RGB a "
                  "mid-grey snaps to red, not to white. This is almost "
                  "certainly wrong.")
        below = lab_v[:, 0] < dark_below
        d[~below, dark_idx] = np.inf
        idx = np.argmin(d, axis=1)
        idx[below] = dark_idx
        if report:
            print(f"  --dark-below {dark_below:g}: {100.0*below.mean():.1f}% "
                  f"of vertices forced to the darkest slot")
        return idx.astype(np.int64)

    bad = ~np.isfinite(d).any(axis=1)
    if bad.any():
        d[bad] = np.linalg.norm(X[bad][:, None, :] - P[None, :, :], axis=2)
    return np.argmin(d, axis=1).astype(np.int64)


def histogram_L(vcol: np.ndarray, chroma_max: float = 12.0, bins: int = 20):
    """Lab-L histogram of low-chroma vertices -- how you pick --dark-below.

    Put the threshold in the valley between the two modes.  A cleanly bimodal
    model shows black at 10-20 and white at 75-90 with only a few percent
    between.
    """
    lab = srgb_to_lab(vcol)
    L = lab[:, 0]
    C = chroma(lab)
    hist, edges = np.histogram(L[C < chroma_max], bins=bins, range=(0, 100))
    total = max(hist.sum(), 1)
    lines = [f"  Lab L histogram of vertices with chroma < {chroma_max:g} "
             f"({total:,} of {len(L):,}):"]
    for h, lo, hi in zip(hist, edges[:-1], edges[1:]):
        pct = 100.0 * h / total
        lines.append(f"    L {lo:5.1f}-{hi:5.1f}  {pct:5.1f}%  "
                     + "#" * int(pct / 2))
    return "\n".join(lines)
