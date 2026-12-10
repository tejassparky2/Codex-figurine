"""Recolour the order art to shelf filaments (colour check for the owner, not for the customer).

coat (saturated orange)  -> Numakers Rust Copper #8D4931
cream (muzzle, chest)    -> Pure White
irises                   -> black (Pixar print rule: black iris + white dot)
Shading is kept: each pixel keeps its L offset from its class median; a/b offsets are damped.

usage: recolor_art.py IN.png OUT.png [--coat HEX] [--cream HEX]
"""
import argparse
import numpy as np
from PIL import Image


def srgb_to_lab(rgb):
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def lab_to_srgb(lab):
    fy = (lab[..., 0] + 16) / 116
    fx = fy + lab[..., 1] / 500
    fz = fy - lab[..., 2] / 200
    f = np.stack([fx, fy, fz], -1)
    xyz = np.where(f > 0.2069, f ** 3, (f - 16 / 116) / 7.787) * np.array([0.95047, 1.0, 1.08883])
    Mi = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])
    c = np.clip(xyz @ Mi.T, 0, 1)
    c = np.where(c > 0.0031308, 1.055 * c ** (1 / 2.4) - 0.055, 12.92 * c)
    return np.clip(c * 255 + 0.5, 0, 255).astype(np.uint8)


def hex_lab(h):
    h = h.lstrip("#")
    return srgb_to_lab(np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)]], float))[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp")
    ap.add_argument("out")
    ap.add_argument("--coat", default="#8D4931")
    ap.add_argument("--cream", default="#F1ECE1")
    ap.add_argument("--eyes", default="203,235,22;330,268,24", help="x,y,r;... iris circles in px")
    a = ap.parse_args()

    rgb = np.asarray(Image.open(a.inp).convert("RGB"), float)
    lab = srgb_to_lab(rgb)
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    C = np.hypot(A, B)
    bg = (L > 93) & (C < 6)
    dark = L < 30                                   # nose, mouth, pupils: keep
    w = np.clip((C - 32) / 14, 0, 1)                # 1 = coat, 0 = cream
    fg = ~bg & ~dark

    meds = []
    for tgt, wt in ((hex_lab(a.coat), w), (hex_lab(a.cream), 1 - w)):
        m = fg & (wt > 0.5)
        med = np.median(lab[m], 0)
        meds.append((tgt, med))
        print("class median Lab", np.round(med, 1), "->", np.round(tgt, 1), "px", int(m.sum()))
    def remap(tgt, med):
        n = np.empty_like(lab)
        n[..., 0] = tgt[0] + (L - med[0])
        n[..., 1] = tgt[1] + (A - med[1]) * 0.4
        n[..., 2] = tgt[2] + (B - med[2]) * 0.4
        return n
    mix = remap(*meds[0]) * w[..., None] + remap(*meds[1]) * (1 - w)[..., None]
    out = np.where(fg[..., None], mix, lab)

    yy, xx = np.mgrid[:L.shape[0], :L.shape[1]]
    for e in a.eyes.split(";"):
        x, y, r = map(float, e.split(","))
        m = ((xx - x) ** 2 + (yy - y) ** 2 < r * r) & (L < 70)
        out[m, 1:] = 0
        out[m, 0] = np.minimum(L[m], 18)
    Image.fromarray(lab_to_srgb(out)).save(a.out)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
