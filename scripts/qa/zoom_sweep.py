"""zoom_sweep.py MESH.npz OUTDIR --pal ... [--tile 22] [--views "0,0;45,0;..."] : the WHOLE figure zoomed in, from every side (owner 2026-12-22: "one last check on all angles and all parts zoomed everywhere").
Every view is cut into tiles of --tile mm; tiles that show only one colour hold no colour edge and are left out.  Sheets of 5 x 4 tiles, each tile named view/column-row with its centre in mm, so a fault found
on a sheet can go straight into spot_fix.py --at.  LOOK at every sheet: this tool draws, it does not judge."""
import argparse, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "qa")]
import npz_store, quick_render as Q, review_crops as RC  # noqa: F401,E402
from PIL import Image, ImageDraw  # noqa: E402
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("mesh"); ap.add_argument("out"); ap.add_argument("--pal", required=True); ap.add_argument("--tile", type=float, default=22); ap.add_argument("--px", type=int, default=440)
ap.add_argument("--views", default="0,0;45,0;90,0;135,0;180,0;-135,0;-90,0;-45,0;0,50;90,50;180,50;-90,50;0,-40;90,-40;180,-40;-90,-40"); a = ap.parse_args()
z = np.load(a.mesh); n, h = RC.hexes(a.pal); V, F, L = z["v"].astype("f4"), z["f"].astype("i8"), z["l"].astype(int); S = Q.Studio(V, F, L, h, n.index("gold") if "gold" in n else -1); C = V[F].mean(1); N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
rgb = np.array([[int(x[i:i + 2], 16) for i in (1, 3, 5)] for x in h], float); out = Path(a.out); out.mkdir(parents=True, exist_ok=True); T = []; skipped = 0; mid = (V.min(0) + V.max(0)) / 2
for q in a.views.split(";"):
    y, e = map(float, q.split(",")); ry, re_ = np.radians(y), np.radians(e); d = np.array([-np.sin(ry) * np.cos(re_), -np.cos(ry) * np.cos(re_), np.sin(re_)]); r = np.cross([0, 0, 1], d); r /= np.linalg.norm(r); u = np.cross(d, r)
    f = np.flatnonzero(N @ d > .15); x, w, dep = (C[f] - mid) @ r, (C[f] - mid) @ u, (C[f] - mid) @ d; t = a.tile; nx, ny = int(np.ceil(np.ptp(x) / t)), int(np.ceil(np.ptp(w) / t)); x0, w0 = (x.min() + x.max()) / 2 - nx * t / 2, (w.min() + w.max()) / 2 - ny * t / 2
    i, j = ((x - x0) / t).astype(int).clip(0, nx - 1), ((w - w0) / t).astype(int).clip(0, ny - 1)
    for b in range(ny)[::-1]:
        for c in range(nx):
            m = (i == c) & (j == b)
            if m.sum() < 30: continue
            if len(np.unique(L[f[m]])) < 2: skipped += 1; continue
            front = np.percentile(dep[m], 92); p = mid + r * (x0 + (c + .5) * t) + u * (w0 + (b + .5) * t) + d * front; k = t / 2 * 1.06; T.append((f"{y:.0f},{e:.0f} {c}-{b}  {p[0]:.0f},{p[1]:.0f},{p[2]:.0f}", y, e, p, k))
def view(y, e, p, k):                                       # exactly 2k mm wide, whatever lies in it (shot() alone frames the vertices of a box, about half as much)
    b = np.radians(y); R = np.array([[np.cos(b), -np.sin(b), 0], [np.sin(b), np.cos(b), 0], [0, 0, 1]]); return S.shot(y, None, a.px, a.px, elev=e, fast=True, lock=(k / 1400., R @ (p - S.c)))


im = [(nm, view(y, e, p, k)) for nm, y, e, p, k in T]
for s in range(0, len(im), 20):
    g = im[s:s + 20]; o = Image.new("RGB", (5 * a.px, -(-len(g) // 5) * a.px), "white"); dr = ImageDraw.Draw(o)
    for k, (nm, i_) in enumerate(g): X, Y = k % 5 * a.px, k // 5 * a.px; o.paste(i_, (X, Y)); dr.rectangle([X, Y, X + 6 * len(nm) + 6, Y + 13], fill="white"); dr.text((X + 3, Y + 1), nm, fill="red"); dr.rectangle([X, Y, X + a.px - 1, Y + a.px - 1], outline="white")
    o.save(out / f"z{s // 20 + 1:02d}.jpg", quality=90)
print(len(im), "tiles on", -(-len(im) // 20), "sheets,", skipped, "one-colour tiles left out")
