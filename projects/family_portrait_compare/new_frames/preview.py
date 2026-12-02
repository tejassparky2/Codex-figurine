"""Owner preview: the new black frames on the printed model (slicer colours), and both frames on the print plate.
usage: python preview.py <out.png> <both.3mf>
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

H = Path(__file__).resolve().parent
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(H))
import mesh3mf  # noqa: E402
import raycam  # noqa: E402

out = Path(sys.argv[1])
both = Path(sys.argv[2])
z = np.load(H / "src.npz")
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
Vs, Fs, Ls = [V], [F], [L]
off = len(V)
for name in ("dad", "mom"):
    n = np.load(H / f"new_{name}.npz")
    Vs.append(n["v"].astype(float))
    Fs.append(n["f"].astype(np.int64) + off)
    Ls.append(np.full(len(n["f"]), 1))
    off += len(n["v"])
VA, FA, LA = np.vstack(Vs), np.vstack(Fs), np.concatenate(Ls)
hexes = ["#E6BAA8", "#0E0E10", "#F1ECE1", "#17254F"]
sc = raycam.scene_of(VA, FA)
tiles = []


def tile(img, text):
    im = Image.fromarray(img)
    ImageDraw.Draw(im).text((10, 8), text, fill=(0, 0, 0))
    return np.asarray(im)


for name in ("dad", "mom"):
    m = np.load(H / f"masks2_{name}.npz")
    r, u, d, p0 = m["r"], m["u"], m["d"], m["p0"]
    cen = p0 + d * 8.0 - u * 2.0
    row = []
    for lab, v in (("front", d), ("3/4 left", d + 0.8 * r), ("3/4 right", d - 0.8 * r), ("from below", d + 0.5 * u)):
        v = v / np.linalg.norm(v)
        img, _, _ = raycam.render(VA, FA, LA, hexes, v, cen, 24, 20, 0.05, sc)
        row.append(tile(img, f"{name}: new glasses, {lab}"))
    tiles.append(np.concatenate(row, 1))
# the print plate
tm = mesh3mf.read_3mf(both)
PV, PF = [], []
o = 0
for mm in tm.meshes:
    PV.append(np.asarray(mm.vertices, float))
    PF.append(np.asarray(mm.triangles, np.int64) + o)
    o += len(mm.vertices)
PV, PF = np.vstack(PV), np.vstack(PF)
pc = (PV.min(0) + PV.max(0)) / 2
row = []
for lab, v in (("print plate: each pair STANDS UP in one piece (glossy front, no sheet pattern); tree supports under the arms", (0.0, 0.8, -0.6)),
               ("plate seen from the front (supports off)", (0.0, 1.0, -0.08))):
    img, _, _ = raycam.render(PV, PF, np.zeros(len(PF), int), ["#2B2B2E"], v, pc, 52, 20.8, 0.05)
    img = np.asarray(Image.fromarray(img).resize((tiles[0].shape[1] // 2, int(tiles[0].shape[1] // 2 * 32 / 80))))
    row.append(tile(img, lab))
tiles.append(np.concatenate(row, 1))
W = min(t.shape[1] for t in tiles)
Image.fromarray(np.concatenate([t[:, :W] for t in tiles], 0)).save(out)
print("wrote", out)
