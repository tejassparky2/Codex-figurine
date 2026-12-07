import sys, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "projects" / "family_portrait_compare" / "new_frames")); import raycam
P = ROOT / "projects/family_70th_birthday/color/parts"
HEX = ["#DEA485", "#141414", "#F4F4F2", "#7FB2E5", "#A0A0A0", "#3A2A22", "#C8202C", "#D9A520", "#C49A6C", "#F08CAA", "#00C000"]
import os
if os.environ.get("WHEX"): HEX = HEX + os.environ["WHEX"].split(",")   # labels 11, 12 for the watch
c = np.load("wrist.npz")["c"]; R = float(sys.argv[2]) if len(sys.argv) > 2 else 14; HW = float(sys.argv[4]) if len(sys.argv) > 4 else 9
Vs, Fs, Ls, Cs, n = [], [], [], [], 0
for nm in ["mom", "boy"]:
    z = np.load(P / f"{nm}.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); cap = z["cap"].astype(bool)
    keep = np.linalg.norm(V[F].mean(1) - c, axis=1) < R
    capv = np.zeros(len(V), bool); capv[F[cap].ravel()] = True; seam = ~cap & capv[F].any(1)
    Vs.append(V); Fs.append(F[keep] + n); Ls.append(z["l"][keep].astype(int)); Cs.append(seam[keep]); n += len(V)
V, F, L, S = np.vstack(Vs), np.vstack(Fs), np.concatenate(Ls), np.concatenate(Cs)
extra = sys.argv[3] if len(sys.argv) > 3 else None
if extra:  # add a watch mesh (npz v,f,l) with label colours
    z = np.load(extra); F = np.vstack([F, z["f"] + len(V)]); V = np.vstack([V, z["v"]]); L = np.concatenate([L, z["l"]]); S = np.concatenate([S, np.zeros(len(z["f"]), bool)])
sc = raycam.scene_of(V, F)
views = [("front", [0, 1, 0]), ("from her right", [-0.7, 0.7, 0]), ("from her left", [0.7, 0.7, 0]), ("above", [0, 0.5, -0.87]), ("below", [0, 0.6, 0.8]), ("back", [0, -1, 0])]
tiles = []
for name, v in views:
    img, _, _ = raycam.render(V, F, L, HEX, v, c, HW, HW, px=HW/300, scene=sc, highlight=S)
    t = Image.fromarray(img); ImageDraw.Draw(t).text((5, 5), name, fill=(0, 0, 0)); tiles.append(t)
w, h = tiles[0].size; sheet = Image.new("RGB", (w * 3, h * 2), "white")
for i, t in enumerate(tiles): sheet.paste(t, ((i % 3) * w, (i // 3) * h))
sheet.save(sys.argv[1], quality=90); print(sheet.size)
