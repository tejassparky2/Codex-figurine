"""before_after.py A.npz B.npz OUT.jpg --pal ... --shot yaw,elev:x,y,z:half ... : the same close-ups of two meshes, A left, B right, two pairs a row"""
import argparse, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "qa")]
import npz_store, quick_render as Q, review_crops as RC  # noqa: F401,E402
from PIL import Image, ImageDraw  # noqa: E402
ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("a"); ap.add_argument("b"); ap.add_argument("out"); ap.add_argument("--pal", required=True); ap.add_argument("--shot", action="append", default=[]); ap.add_argument("--px", type=int, default=520); g = ap.parse_args()
n, h = RC.hexes(g.pal); S = []
for f in (g.a, g.b): z = np.load(f); S.append(Q.Studio(z["v"].astype("f4"), z["f"].astype("i8"), z["l"].astype(int), h, n.index("gold") if "gold" in n else -1))
o = Image.new("RGB", (4 * g.px, -(-len(g.shot) // 2) * g.px), "white")
for k, s in enumerate(g.shot):
    ye, p, q = s.split(":"); y, e = map(float, ye.split(",")); p = [float(v) for v in p.split(",")]; q = float(q)
    for j in (0, 1):
        i = S[j].shot(y, [p[0] - q, p[0] + q, p[1] - q, p[1] + q, p[2] - q, p[2] + q], g.px, g.px, margin=-.25, elev=e, fast=True); x0, y0 = (k % 2 * 2 + j) * g.px, k // 2 * g.px; o.paste(i, (x0, y0)); ImageDraw.Draw(o).text((x0 + 6, y0 + 4), f"{'before' if j == 0 else 'after'} {s}", fill="red")
o.save(g.out, quality=92); print(g.out, o.size)
