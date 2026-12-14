"""art_pixel_test.py: under a mask on the approved art, are the pixels nearer spool A than spool B?  (Fable kill
test #2: before projecting the art onto a model, check that the art really shows the colour we print there.)

usage:
  python scripts/qa/art_pixel_test.py ART.png MASK.png --palette gold=#FFCC33,skin=#E6BAA8,... --a gold --b skin
         [--pass 0.8] [--json REPORT.json]
MASK.png: same size as the art (it is resized when not); pixels > 127 (or alpha > 127) are tested.
Distance: CIE Delta E 2000 in Lab (D65).  Prints the median Lab of the region and of every spool, the share of pixels
nearer A than B, and which spool of the WHOLE palette each pixel is nearest to.  Exit 0 = pass, 1 = fail.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))


def hex_rgb(h):
    h = h.strip().lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.uint8)


def de2000(l1, l2):
    """CIEDE2000 between Lab arrays (..., 3), broadcast."""
    l1 = np.asarray(l1, float); l2 = np.asarray(l2, float)
    L1, a1, b1 = l1[..., 0], l1[..., 1], l1[..., 2]
    L2, a2, b2 = l2[..., 0], l2[..., 1], l2[..., 2]
    C1 = np.hypot(a1, b1); C2 = np.hypot(a2, b2)
    Cm = (C1 + C2) / 2
    G = 0.5 * (1 - np.sqrt(Cm ** 7 / (Cm ** 7 + 25.0 ** 7)))
    a1p = (1 + G) * a1; a2p = (1 + G) * a2
    C1p = np.hypot(a1p, b1); C2p = np.hypot(a2p, b2)
    h1 = np.degrees(np.arctan2(b1, a1p)) % 360; h2 = np.degrees(np.arctan2(b2, a2p)) % 360
    dL = L2 - L1; dC = C2p - C1p
    dh = h2 - h1
    dh = np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh))
    dh = np.where(C1p * C2p == 0, 0, dh)
    dH = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dh) / 2)
    Lm = (L1 + L2) / 2; Cpm = (C1p + C2p) / 2
    hs = h1 + h2
    hm = np.where(np.abs(h1 - h2) > 180, np.where(hs < 360, (hs + 360) / 2, (hs - 360) / 2), hs / 2)
    hm = np.where(C1p * C2p == 0, hs, hm)
    T = (1 - 0.17 * np.cos(np.radians(hm - 30)) + 0.24 * np.cos(np.radians(2 * hm))
         + 0.32 * np.cos(np.radians(3 * hm + 6)) - 0.20 * np.cos(np.radians(4 * hm - 63)))
    dth = 30 * np.exp(-(((hm - 275) / 25) ** 2))
    Rc = 2 * np.sqrt(Cpm ** 7 / (Cpm ** 7 + 25.0 ** 7))
    Sl = 1 + 0.015 * (Lm - 50) ** 2 / np.sqrt(20 + (Lm - 50) ** 2)
    Sc = 1 + 0.045 * Cpm; Sh = 1 + 0.015 * Cpm * T
    Rt = -np.sin(np.radians(2 * dth)) * Rc
    return np.sqrt((dL / Sl) ** 2 + (dC / Sc) ** 2 + (dH / Sh) ** 2 + Rt * (dC / Sc) * (dH / Sh))


def parse_palette(spec):
    if Path(spec).exists():
        d = json.loads(Path(spec).read_text())
        return dict(zip(d["names"], d["hexes"]))
    return dict(kv.split("=") for kv in spec.split(","))


def test(art_rgb, mask, palette, a, b):
    import colorspace
    px = art_rgb[mask]
    lab = colorspace.srgb_to_lab(px.reshape(-1, 3).astype(np.uint8)).astype(float)
    names = list(palette)
    plab = colorspace.srgb_to_lab(np.stack([hex_rgb(palette[n]) for n in names])).astype(float)
    D = np.stack([de2000(lab, plab[i]) for i in range(len(names))], 1)
    ia, ib = names.index(a), names.index(b)
    near = D.argmin(1)
    return dict(pixels=int(len(px)), share_a_nearer=float((D[:, ia] < D[:, ib]).mean()) if len(px) else None,
                region_lab_median=[float(x) for x in np.median(lab, 0)] if len(px) else None,
                median_de_to={n: float(np.median(D[:, i])) for i, n in enumerate(names)} if len(px) else None,
                spool_lab={n: [float(x) for x in plab[i]] for i, n in enumerate(names)},
                nearest_share={n: float((near == i).mean()) for i, n in enumerate(names)} if len(px) else None)


def main(argv=None):
    from PIL import Image
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("art"); ap.add_argument("mask")
    ap.add_argument("--palette", required=True, help="name=#hex,... or a JSON {names, hexes}")
    ap.add_argument("--a", required=True); ap.add_argument("--b", required=True)
    ap.add_argument("--pass", dest="pass_", type=float, default=0.8); ap.add_argument("--json")
    a = ap.parse_args(argv)
    art = Image.open(a.art).convert("RGB")
    m = Image.open(a.mask)
    m = m.getchannel("A") if m.mode in ("RGBA", "LA") and np.asarray(m.getchannel("A")).min() < 255 else m.convert("L")
    if m.size != art.size:
        m = m.resize(art.size, Image.NEAREST)
    r = test(np.asarray(art), np.asarray(m) > 127, parse_palette(a.palette), a.a, a.b)
    if not r["pixels"]:
        print("  the mask is empty"); return 2
    r["pass"] = bool(r["share_a_nearer"] >= a.pass_)
    print(f"  region: {r['pixels']} px, median Lab {np.round(r['region_lab_median'], 1).tolist()}")
    for n, l in r["spool_lab"].items():
        print(f"    spool {n:8s} Lab {np.round(l, 1).tolist()}  median dE2000 {r['median_de_to'][n]:5.1f}  "
              f"nearest for {r['nearest_share'][n]:.3f} of the pixels")
    print(f"  nearer {a.a} than {a.b}: {r['share_a_nearer']:.3f}  ->  {'PASS' if r['pass'] else 'FAIL'} (need >= {a.pass_})")
    if a.json:
        Path(a.json).write_text(json.dumps(r, indent=1))
    return 0 if r["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
