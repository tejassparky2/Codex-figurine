"""Flat filament-colour close-ups of all six faces (front), anti-aliased (3x then LANCZOS), from a finished npz."""
import sys
import numpy as np
sys.path.insert(0, "../../../scripts")
import glb_check as g
from PIL import Image, ImageDraw
src = sys.argv[1] if len(sys.argv) > 1 else "whole/cs_e.npz"
out = sys.argv[2] if len(sys.argv) > 2 else "../renders/faces_check.png"
PAL = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in
                ["DEA485", "141414", "F4F4F2", "7FB2E5", "A0A0A0", "3B2216", "C8202C", "D9A520", "C49A6C", "F08CAA"]], float)
z = np.load(src); V = z["v"]; F = z["f"].astype(np.int64); L = np.asarray(z["l"]).astype(int)
c = V[F].mean(1)
HEADS = [("grandpa", (-85, -45, 100, 135)), ("grandma", (-42, -5, 92, 125)), ("dad", (-5, 30, 108, 145)),
         ("mom", (42, 80, 95, 130)), ("girl", (-5, 22, 52, 80)), ("boy", (30, 60, 66, 98))]
tiles = []
for name, (x0, x1, z0, z1) in HEADS:
    m = (c[:, 0] > x0 - 2) & (c[:, 0] < x1 + 2) & (c[:, 2] > z0 - 2) & (c[:, 2] < z1 + 2)
    Vf = V[F[m]].reshape(-1, 3); Ff = np.arange(len(Vf)).reshape(-1, 3); Cv = np.repeat(PAL[L[m]], 3, axis=0)
    lo = np.array([x0, -40.0, z0]); hi = np.array([x1, 40.0, z1])
    im = g.render(Vf, Ff, Cv, [0], size=2400, box=(lo, hi))[0].convert("RGB")
    W, H = im.size; ext = hi - lo; cc = (lo + hi) / 2
    r = np.linalg.norm(ext[:2]) / 2 * 1.04; hz = ext[2] / 2 * 1.04
    px = lambda x: W / 2 + (x - cc[0]) * W / (2 * r); pz = lambda q: H / 2 - (q - cc[2]) * H / (2 * hz)
    im = im.crop((int(px(x0)), int(pz(z1)), int(px(x1)), int(pz(z0))))
    im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
    ImageDraw.Draw(im).text((8, 8), name, fill=(0, 0, 0))
    tiles.append(im)
h = max(t.height for t in tiles)
tiles = [t.resize((int(t.width * h / t.height), h), Image.LANCZOS) for t in tiles]
row1 = tiles[:3]; row2 = tiles[3:]
w = max(sum(t.width for t in row1), sum(t.width for t in row2))
sheet = Image.new("RGB", (w, 2 * h), "white")
x = 0
for t in row1: sheet.paste(t, (x, 0)); x += t.width
x = 0
for t in row2: sheet.paste(t, (x, h)); x += t.width
sheet.save(out); print(out, sheet.size)
