#!/usr/bin/env python3
"""text_to_3mf: a name or a few words -> multi-colour keychain / name tag / desk sign, as a painted 3MF (+ GLB, + one
STL per colour). Pure Python: no OpenSCAD, no Blender, no AI. Any font on your computer.

    python text_to_3mf.py "ALEX" -o alex.3mf
    python text_to_3mf.py "Maya" -o maya.3mf --colors "navy,white,pink" --font "Comic Sans MS" --width 60
    python text_to_3mf.py "Dr. Rao\\nRoom 12" -o door.3mf --shape rounded --hole none --width 120 --glb door.glb

How it looks: the letters (colour 2) stand on a plate (colour 1) that follows their outline like a die-cut sticker,
with a keyring tab on the left. A third colour, if given, is an outline round the letters (sticker style).
  --shape outline   plate hugs the letters (default)        --hole left   keyring tab on the left (default)
  --shape rounded   rounded rectangle                       --hole top    tab on top (pendants, ornaments)
                                                            --hole none   no hole (magnets, desk signs)
Colours: names ("black, white, red, royal blue, golden yellow, ...") or hexes ("#1A1A1A"); the first is the plate.
Everything after building is image_to_3mf.py: pass --glb, --stl-dir, --swap-step, --plate etc. straight through.
The design image it built is saved next to the 3MF (<name>_design.png): open it to see what you will get, or edit it
and run image_to_3mf.py on it yourself."""
import argparse
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
from design_prompt import HEX  # noqa: E402
import image_to_3mf  # noqa: E402

FALLBACK_FONTS = [  # bold, chunky, readable: thin fonts print badly
    "C:/Windows/Fonts/ariblk.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/seguibl.ttf",
    "/System/Library/Fonts/Supplemental/Arial Black.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Black.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
]


_FONT_CACHE = {}


def _font_dirs():
    return [d for d in ["C:/Windows/Fonts", os.path.expanduser("~/AppData/Local/Microsoft/Windows/Fonts"),
                        "/System/Library/Fonts", "/System/Library/Fonts/Supplemental", "/Library/Fonts",
                        os.path.expanduser("~/Library/Fonts"), "/usr/share/fonts", "/usr/local/share/fonts",
                        os.path.expanduser("~/.fonts"), os.path.expanduser("~/.local/share/fonts")] if os.path.isdir(d)]


def find_font(name, size):
    """a .ttf/.otf path, a file name, or a family name ("Comic Sans MS"; the Bold style is preferred);
    else the first chunky system font; else Pillow's built-in font. Returns (font, path)."""
    if name not in _FONT_CACHE:
        path = None
        if name and os.path.isfile(name):
            path = name
        elif name:
            want = name.lower().replace(" ", "")
            best = None
            for d in _font_dirs():
                for root, _, files in os.walk(d):
                    for f in files:
                        if not f.lower().endswith((".ttf", ".otf", ".ttc")):
                            continue
                        full = os.path.join(root, f)
                        if f.lower() == name.lower():
                            best = (0, full); break
                        try:
                            fam, style = ImageFont.truetype(full, 10).getname()
                        except OSError:
                            continue
                        if (fam or "").lower().replace(" ", "") == want:
                            rank = 1 if (style or "").lower() == "bold" else 2 if "bold" in (style or "").lower() else 3
                            if best is None or rank < best[0]:
                                best = (rank, full)
            path = best[1] if best else None
            if not path:
                print(f"font '{name}' not found; using a default bold font (pass a .ttf path to be sure)")
        if not path:
            path = next((c for c in FALLBACK_FONTS if os.path.exists(c)), None)
        _FONT_CACHE[name] = path
    path = _FONT_CACHE[name]
    if path:
        return ImageFont.truetype(path, size), path
    try:
        return ImageFont.load_default(size), "Pillow built-in"
    except TypeError:
        sys.exit("no TrueType font found: pass --font path/to/font.ttf")


def to_hex(c):
    c = c.strip()
    if c.startswith("#"):
        return "#" + c.lstrip("#").upper()
    if c.lower() in HEX:
        return HEX[c.lower()].upper()
    sys.exit(f"unknown colour '{c}': use a hex like #1A1A1A or one of: {', '.join(sorted(HEX))}")


def disk_grow(m, r):
    """grow a mask by r pixels with round corners (distance transform: fast at any radius)"""
    return ndi.distance_transform_edt(~m) <= r if r > 0 else m.copy()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("text", help='the words; "\\n" starts a new line')
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--colors", default="black,white", help="plate, letters[, outline] (names or hexes)")
    ap.add_argument("--font", default=None, help="font file or family name (default: a bold system font)")
    ap.add_argument("--width", type=float, default=60, help="finished width, mm")
    ap.add_argument("--shape", choices=["outline", "rounded"], default="outline")
    ap.add_argument("--hole", choices=["left", "top", "none"], default="left")
    ap.add_argument("--hole-d", type=float, default=4.5, help="keyring hole diameter, mm")
    ap.add_argument("--border", type=float, default=None,
                    help="plate showing round the letters, mm (default 2.5; rounded signs 6%% of the width)")
    ap.add_argument("--outline", type=float, default=0.9, help="outline width when a 3rd colour is given, mm")
    ap.add_argument("--letter-raise", type=float, default=1.2, help="how far the letters stand up, mm")
    ap.add_argument("--line-gap", type=float, default=0.25, help="space between lines, as a fraction of the font size")
    g, rest = ap.parse_known_args(argv)

    if g.border is None:
        g.border = 2.5 if g.shape == "outline" else max(2.5, 0.06 * g.width)
    cols = [to_hex(c) for c in g.colors.split(",") if c.strip()]
    if not 2 <= len(cols) <= 3:
        ap.error("--colors takes 2 (plate, letters) or 3 (plate, letters, outline)")
    lines = g.text.replace("\\n", "\n").split("\n")
    ring = 2.0                                   # solid wall round the hole, mm
    tab = (g.hole_d + 2 * ring) if g.hole != "none" else 0

    def render(size):
        font, path = find_font(g.font, size)
        boxes = [font.getbbox(ln or " ") for ln in lines]
        lh = max(b[3] - b[1] for b in boxes)
        w = max(b[2] - b[0] for b in boxes)
        h = int(lh * len(lines) + g.line_gap * size * (len(lines) - 1))
        im = Image.new("L", (w + 4, h + 4), 0); d = ImageDraw.Draw(im)
        y = 2
        for ln, b in zip(lines, boxes):
            d.text((2 + (w - (b[2] - b[0])) / 2 - b[0], y - b[1]), ln, fill=255, font=font)
            y += lh + g.line_gap * size
        return np.asarray(im) > 127, path

    # pick the font size so the finished piece has ~20 px per mm (fine enough for a 0.4 mm nozzle)
    T, fpath = render(200)
    margin = 2 * (g.border + (g.outline if len(cols) == 3 else 0))
    text_w = g.width - margin - (tab if g.hole == "left" else 0)
    if text_w <= 5:
        ap.error("--width too small for the border and the keyring tab")
    T, fpath = render(max(20, int(200 * 20 / (T.shape[1] / text_w))))
    ys, xs = np.nonzero(T); T = T[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    ppm = T.shape[1] / text_w                    # pixels per mm
    print(f"font: {fpath}; letters {text_w:.1f} x {T.shape[0] / ppm:.1f} mm")
    if T.shape[0] / ppm / max(1, len(lines)) < 5:
        print("warning: letters under 5 mm tall are hard to read in print; make it wider or use fewer words")

    o_px = g.outline * ppm if len(cols) == 3 else 0
    b_px = g.border * ppm
    pad = int(b_px + o_px + tab * ppm + 10)
    T = np.pad(T, pad)
    O = disk_grow(T, o_px) if o_px else T        # letters + outline
    if g.shape == "outline":
        P = ndi.binary_fill_holes(disk_grow(O, b_px))
        cl = 2.5 * b_px                         # close small notches between letters: smoother outline
        P = ndi.binary_fill_holes(ndi.distance_transform_edt(disk_grow(P, cl)) > cl)
    else:
        ys, xs = np.nonzero(O)                  # rounded rectangle: the letters' box grown by the border
        box = np.zeros_like(T); box[ys.min():ys.max() + 1, xs.min():xs.max() + 1] = True
        P = disk_grow(box, b_px)
    H, W = T.shape
    hole = np.zeros_like(T)
    if g.hole != "none":
        yy, xx = np.mgrid[0:H, 0:W]
        ys, xs = np.nonzero(P)
        R = tab / 2 * ppm
        hr = g.hole_d / 2 * ppm
        if g.hole == "left":                    # the hole sits just OUTSIDE the plate; its ring overlaps the plate
            cy = (ys.min() + ys.max()) / 2
            rows = P[int(cy - hr):int(cy + hr) + 1]
            cx = np.nonzero(rows.any(0))[0].min() - hr - 0.3 * ppm
        else:
            cx = (xs.min() + xs.max()) / 2
            band = P[:, int(cx - hr):int(cx + hr) + 1]
            cy = np.nonzero(band.any(1))[0].min() - hr - 0.3 * ppm
        P |= (xx - cx) ** 2 + (yy - cy) ** 2 <= R * R
        # smooth the joint between tab and plate
        P = ndi.distance_transform_edt(disk_grow(P, 1.5 * ppm)) > 1.5 * ppm
        hole = (xx - cx) ** 2 + (yy - cy) ** 2 <= (g.hole_d / 2 * ppm) ** 2
    ys, xs = np.nonzero(P); P = P[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    crop = lambda m: m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    T, O, hole = crop(T), crop(O), crop(hole)
    P &= ~hole

    rgb = lambda h: [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    img = np.zeros(P.shape + (4,), np.uint8)
    img[..., :3] = (255, 0, 255)                 # transparent background (alpha 0) and hole
    img[P, :3] = rgb(cols[0]); img[P, 3] = 255
    if len(cols) == 3:
        img[O & P, :3] = rgb(cols[2])
    img[T & P, :3] = rgb(cols[1])
    img = np.pad(img, ((8, 8), (8, 8), (0, 0)))
    img[:8, :, :3] = img[-8:, :, :3] = img[:, :8, :3] = img[:, -8:, :3] = (255, 0, 255)
    design = Path(g.out).with_name(Path(g.out).stem + "_design.png")
    Image.fromarray(img, "RGBA").save(design)
    print(f"design -> {design} ({P.shape[1] / ppm:.1f} x {P.shape[0] / ppm:.1f} mm)")

    width = g.width * img.shape[1] / P.shape[1]      # the PLATE comes out exactly --width wide
    heights = f"{cols[1]}:{g.letter_raise}:0.5"
    if len(cols) == 3:
        heights += f",{cols[2]}:{g.letter_raise * 0.5:g}:0.4"
    args = [str(design), "-o", g.out, "--width", f"{width:.3f}", "--palette", ",".join(cols), "--heights", heights,
            "--cell", f"{min(0.2, max(0.1, width / 600)):.3f}", "--min-hole", "2"] + rest
    return image_to_3mf.main(args)


if __name__ == "__main__":
    sys.exit(main())
