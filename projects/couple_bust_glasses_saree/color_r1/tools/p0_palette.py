"""Palette by measured CIEDE2000 to the art (owner rule 2026-12-14: spool = measured match, show the table).
Each art region = art pixels inside a box AND inside a Lab hue/chroma window (robust to box placement);
median of the lit half (L between the 40th and 90th percentile).  Writes work/palette_dE.json + a mask sheet."""
import sys, json, numpy as np
from PIL import Image
from skimage.color import rgb2lab, deltaE_ciede2000
J = "projects/couple_bust_glasses_saree"
im = np.asarray(Image.open(f"{J}/input/owner_art.png").convert("RGB").resize((1024, 1024))).astype(float) / 255
LAB = rgb2lab(im); L, A, B = LAB[..., 0], LAB[..., 1], LAB[..., 2]
hue = np.degrees(np.arctan2(B, A)) % 360; C = np.hypot(A, B)
yy, xx = np.mgrid[:1024, :1024]
def box(x0, y0, x1, y1): return (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
REG = {"jacket": box(70, 330, 520, 950) & (hue > 40) & (hue < 75) & (L < 55) & (C > 12),
       "blouse": box(520, 440, 960, 860) & (hue > 45) & (hue < 70) & (C > 45) & (L > 45),
       "saree": box(480, 450, 980, 950) & ((hue > 300) | (hue < 5)) & (C > 10),
       "gold": box(440, 360, 980, 900) & (hue > 70) & (hue < 100) & (C > 25) & (L > 40),
       "skin": box(560, 200, 720, 420) & (hue > 50) & (hue < 75) & (C > 20) & (L > 50),
       "hair": box(280, 40, 560, 200) & (L < 30) & (C < 12)}
CAND = {"jacket": {"Tan": "#976E52", "Dark Brown": "#4C2C21", "Rust Copper": "#8D4931", "Matte Beige": "#B79A77"},
        "blouse": {"Terracotta Orange": "#D67842", "Outrageous Orange": "#E25303", "Orange": "#F9A800"},
        "saree": {"Purple": "#854C83"},
        "gold": {"Bahama Yellow": "#FFCC33", "Silk Gold": "#EFC13A"},
        "skin": {"Apricot": "#E6BAA8", "Matte Beige": "#B79A77"},
        "hair": {"Black": "#0E0E10"}}
def lab(h): return rgb2lab(np.array([[[int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]]]))[0, 0]
out = {}; sheet = im.copy() * 0.25
for k, m in REG.items():
    P = LAB[m]; lo, hi = np.percentile(P[:, 0], [40, 90]); med = np.median(P[(P[:, 0] >= lo) & (P[:, 0] <= hi)], 0)
    rgb = np.median(im[m], 0); sheet[m] = im[m]
    rows = sorted(((float(deltaE_ciede2000(med[None], lab(h)[None])[0]), n, h) for n, h in CAND[k].items()))
    out[k] = {"pixels": int(m.sum()), "art_lab": [round(float(v), 1) for v in med],
              "art_hex": "#%02X%02X%02X" % tuple((rgb * 255).round().astype(int)),
              "dE2000": {f"{n} {h}": round(d, 1) for d, n, h in rows}, "pick": f"{rows[0][1]} {rows[0][2]}"}
    print(f"{k:7s} n={m.sum():6d} art Lab {med.round(1)} {out[k]['art_hex']}  " + "  ".join(f"{n} {h}: {d:.1f}" for d, n, h in rows))
json.dump(out, open(f"{J}/color_r1/work/palette_dE.json", "w"), indent=1)
Image.fromarray((sheet * 255).astype(np.uint8)).save(f"{J}/color_r1/work/palette_masks.png")
