"""sRGB <-> CIE Lab, vectorised over numpy arrays.

Lab is what the colour-quantisation knobs reason in: `--color-space lab`
makes distances perceptual, `--luma-weight` scales the L axis, `--black-chroma`
gates on chroma = hypot(a, b), and `--dark-below` thresholds on L.
"""

from __future__ import annotations

import numpy as np

# D65 white point
_WHITE = np.array([0.95047, 1.00000, 1.08883])

_M_RGB2XYZ = np.array([
    [0.4124564, 0.3575761, 0.1804375],
    [0.2126729, 0.7151522, 0.0721750],
    [0.0193339, 0.1191920, 0.9503041],
])


def srgb_to_linear(rgb: np.ndarray) -> np.ndarray:
    """rgb in 0..1 float."""
    rgb = np.asarray(rgb, dtype=np.float64)
    return np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)


def srgb_to_lab(rgb_u8: np.ndarray) -> np.ndarray:
    """(N,3) uint8 or float 0..255 -> (N,3) float Lab.

    L in 0..100, a/b roughly -128..127.
    """
    rgb = np.asarray(rgb_u8, dtype=np.float64)
    if rgb.max(initial=0.0) > 1.0001:
        rgb = rgb / 255.0
    rgb = np.clip(rgb, 0.0, 1.0)
    lin = srgb_to_linear(rgb)
    xyz = lin @ _M_RGB2XYZ.T
    xyz = xyz / _WHITE

    eps = 216.0 / 24389.0
    kappa = 24389.0 / 27.0
    f = np.where(xyz > eps, np.cbrt(xyz), (kappa * xyz + 16.0) / 116.0)

    L = 116.0 * f[:, 1] - 16.0
    a = 500.0 * (f[:, 0] - f[:, 1])
    b = 200.0 * (f[:, 1] - f[:, 2])
    return np.stack([L, a, b], axis=1)


def chroma(lab: np.ndarray) -> np.ndarray:
    """C* = hypot(a, b). Neutral greys/blacks sit near 0; saturated colour is high."""
    return np.hypot(lab[:, 1], lab[:, 2])


def to_space(rgb_u8: np.ndarray, space: str, luma_weight: float = 1.0) -> np.ndarray:
    """Project colours into the space distances are measured in.

    rgb  -> raw 0..255 channels, unweighted (luma_weight ignored).
    lab  -> Lab with the L axis scaled by luma_weight.  luma_weight < 1 makes
            hue and chroma dominate, which is what stops a shaded light region
            from snapping to a warm palette slot.
    """
    if space == "rgb":
        out = np.asarray(rgb_u8, dtype=np.float64)
        if out.max(initial=0.0) <= 1.0001:
            out = out * 255.0
        return out
    if space == "lab":
        lab = srgb_to_lab(rgb_u8).copy()
        lab[:, 0] *= float(luma_weight)
        return lab
    raise ValueError(f"unknown colour space: {space!r}")


def luma_sort_order(palette_rgb: np.ndarray) -> np.ndarray:
    """Indices of the palette sorted dark -> light by Lab L."""
    return np.argsort(srgb_to_lab(palette_rgb)[:, 0])


def describe_palette(palette_rgb: np.ndarray) -> str:
    """Preflight report: palette sorted by L, with the gaps between neighbours.

    A gap greater than ~30 L above the darkest slot predicts shadow bleed into
    black (see docs/auto_coloring.md, EXP-022).
    """
    lab = srgb_to_lab(palette_rgb)
    order = np.argsort(lab[:, 0])
    lines = ["  palette sorted by Lab L (dark -> light):"]
    prev = None
    worst = 0.0
    for i in order:
        L = lab[i, 0]
        C = float(np.hypot(lab[i, 1], lab[i, 2]))
        gap = "" if prev is None else f"   gap {L - prev:5.1f}"
        if prev is not None:
            worst = max(worst, L - prev)
        lines.append(
            "    #%02X%02X%02X   L=%5.1f  C=%5.1f%s"
            % (palette_rgb[i][0], palette_rgb[i][1], palette_rgb[i][2], L, C, gap)
        )
        prev = L
    lines.append(f"  largest L gap: {worst:.1f}")
    if worst > 30:
        lines.append(
            "  !! gap > 30 predicts shadow bleed into the darkest slot."
            "  Use --black-chroma 8."
        )
    return "\n".join(lines)
