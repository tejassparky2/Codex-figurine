"""Glasses close-ups (grandpa, grandma, boy) at 0 / +35 / -35 deg, flat filament colours, from a finished npz."""
import sys
import numpy as np
sys.path.insert(0, "../../../scripts")
import glb_check as g
from PIL import Image, ImageDraw
src = sys.argv[1]; out = sys.argv[2]
PAL = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in
                ["DEA485", "141414", "F4F4F2", "7FB2E5", "A0A0A0", "3B2216", "C8202C", "D9A520", "C49A6C", "F08CAA"]], float)
z = np.load(src); V = z["v"]; F = z["f"].astype(np.int64); L = np.asarray(z["l"]).astype(int); c = V[F].mean(1)
BOX = {"grandpa": (-88, -40, 104, 128), "grandma": (-44, -2, 96, 118), "boy": (28, 58, 68, 87)}
rows = []
for nm, (x0, x1, z0, z1) in BOX.items():
    m = (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
    Vf = V[F[m]].reshape(-1, 3); Ff = np.arange(len(Vf)).reshape(-1, 3); Cv = np.repeat(PAL[L[m]], 3, axis=0)
    ims = g.render(Vf, Ff, Cv, [0, 35, -35], size=1800)
    ims = [i.convert("RGB").resize((i.width // 2, i.height // 2), Image.LANCZOS) for i in ims]
    row = Image.new("RGB", (sum(i.width for i in ims), ims[0].height), "white"); x = 0
    for i, t in zip(ims, ["front", "+35", "-35"]):
        row.paste(i, (x, 0)); ImageDraw.Draw(row).text((x + 6, 6), f"{nm} {t}", fill=(0, 0, 0)); x += i.width
    rows.append(row)
W = max(r.width for r in rows)
sheet = Image.new("RGB", (W, sum(r.height for r in rows)), "white"); y = 0
for r in rows:
    sheet.paste(r, (0, y)); y += r.height
sheet.save(out); print(out, sheet.size)
