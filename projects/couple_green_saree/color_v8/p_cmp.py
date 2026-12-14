"""PORT comparison sheets (coordinator 2026-12-14): per view one row  art | v8 clay grey | r1j ACCEPTED (lit, own frame,
work/port/r1j_<who>_<tag>_y*.png from p_r1j_tiles.py) | v8 new (lit).  Art = the approved render cropped to the face box
(front only, repeated).  usage: p_cmp.py OUT.jpg who u v half yaw,... new.npz [tag] [artbox x0,y0,x1,y1]"""
import sys, os
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import numpy as np, v8, rv
from PIL import Image
out, who, u, v, half = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
yaws = [float(y) for y in sys.argv[6].split(",")]; path = sys.argv[7]; tag = sys.argv[8] if len(sys.argv) > 8 else "face"
ARTBOX = {"groom": (228, 55, 335, 105), "bride": (355, 85, 440, 135)}
box = tuple(int(x) for x in sys.argv[9].split(",")) if len(sys.argv) > 9 else ARTBOX[who]
hd = v8.heads()[who]; o = np.asarray(hd["origin"]); R = np.asarray(hd["right"]); U = np.asarray(hd["up"])
p = o + u * R + v * U + float(os.environ.get("BA_N", "0")) * np.asarray(hd["normal"])
W = 585
z = np.load(path); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
c = V[F].mean(1); m = (np.linalg.norm(c - p, axis=1) < max(14.0, 3 * half)) & (z["person"] == (0 if who == "groom" else 1))
rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
lk = rv.Look(V[vs], rm[F[m]], L[m])
art = Image.open(H.parent / "approved" / "couple_green_saree_v2.png").convert("RGB").crop(box)
art = art.resize((W, int(art.height * W / art.width)), Image.LANCZOS)
tiles = []
for y in yaws:
    g, _ = lk.shot(p, half, y + hd["yaw_deg"], 0, W, mode="grey")
    n, _ = lk.shot(p, half, y + hd["yaw_deg"], 0, W, mode="lit")
    f = H / "work" / "port" / f"r1j_{who}_{tag}_y{y:+.0f}.png"
    r = Image.open(f).convert("RGB").resize((W, W)) if f.exists() else Image.new("RGB", (W, W), (255, 255, 255))
    tiles += [rv.label(art, "art (front)"), rv.label(g, f"v8 clay y{y:+.0f}"), r, rv.label(n, f"v8 NEW lit y{y:+.0f}")]
rv.grid(tiles, 4).convert("RGB").save(out, quality=88); print("ok", out)
