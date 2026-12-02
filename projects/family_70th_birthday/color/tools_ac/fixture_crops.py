"""Close-up crops of fixtures (front view, flat lit) from one or more models, side by side, for review.
usage: python fixture_crops.py out.jpg --round 13 model1.npz [model2.npz ...]"""
import json, math, sys
from pathlib import Path
import cv2, numpy as np
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from pipeline import model as M
from pipeline.camera import Camera
from pipeline.render import Renderer
H = Path(__file__).resolve().parents[1]
out = sys.argv[1]; rnd = int(sys.argv[3]); models = sys.argv[4:]
ids_only = None
if "--ids" in models:
    k = models.index("--ids"); ids_only = models[k + 1].split(","); models = models[:k] + models[k + 2:]
fx = [f for f in json.loads((H / "circles.json").read_text())["fixtures"] if f.get("round") == rnd]
if ids_only: fx = [f for f in fx if f["id"] in ids_only]
hexes = M.read_palette(str(H / "palette.json"))
def cam_at(p, half, ang=0.0, W=420):
    a = math.radians(ang); d = np.array([math.sin(a), math.cos(a), 0.0])
    fov = math.radians(8); dist = half / math.tan(fov / 2)
    tgt = np.array(p, float); eye = tgt - d * (dist + 60)
    s = np.cross(d, [0, 0, 1.0]); s /= np.linalg.norm(s); u = np.cross(s, d)
    return Camera(eye.tolist(), d.tolist(), s.tolist(), u.tolist(), fov, W, W, near=dist * 0.3, far=dist * 3 + 400)
cols = []
for mp in models:
    m = M.load(mp, str(H / "palette.json")); R = Renderer(m, hexes)
    tiles = []
    for f in fx:
        half = max(3.0, f["radius"] * 2.2)
        cam = cam_at(f["at"], half)
        img = cv2.cvtColor(R.colour(cam, lit=True), cv2.COLOR_RGB2BGR)
        c = cam.project([f["at"]])[0]
        rpx = int(f["radius"] / cam.mm_per_px(c[2]))
        cv2.circle(img, (int(c[0]), int(c[1])), rpx, (0, 0, 255), 1)
        cv2.putText(img, f["id"], (5, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 200), 2)
        tiles.append(img)
    cols.append(tiles)
rows = []
for i in range(len(fx)):
    rows.append(np.concatenate([c[i] for c in cols] + [], 1))
n = 3 if len(models) == 1 else 2
grid = []
for i in range(0, len(rows), n):
    r = rows[i:i + n]
    while len(r) < n: r.append(np.full_like(rows[0], 255))
    grid.append(np.concatenate(r, 1))
cv2.imwrite(out, np.concatenate(grid, 0), [cv2.IMWRITE_JPEG_QUALITY, 88])
for f in fx: print(f["id"], f["at"], f["radius"])
