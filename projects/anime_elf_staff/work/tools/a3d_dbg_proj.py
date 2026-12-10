import sys, json, numpy as np
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools")); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT))
import hmap
from PIL import Image
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); lb = z["l"]
J = json.load(open("a3_color.json")); fr = J["face_frame"]; o, eu, ev, en = (np.array(fr[k], float) for k in ("o", "right", "up", "normal"))
c = V[F].mean(1); rel = c - o; keep = (np.abs(rel @ eu) < 18) & (np.abs(rel @ ev) < 18) & (rel @ en > -10)
G = hmap.grid(V, F, keep, o, eu, ev, en, ab=(0.0, 0.0), half=17.0, ppm=50)
FID = G["fid"]; L = np.where(FID >= 0, lb[np.clip(FID, 0, len(F) - 1)], -1)
pal = np.array([[210, 180, 140], [20, 20, 22], [244, 244, 244], [255, 204, 51], [0, 180, 30], [187, 29, 17], [255, 0, 255]], np.uint8)
img = pal[np.where(L < 0, 6, L)]
Image.fromarray(img).save(sys.argv[2]); print("saved", img.shape)
