"""Picture: a part's head from the side and from below, with the slicer's support contacts (support_contacts.py)
drawn in red.  usage: python support_view.py <name> <slice_dir> out.jpg"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree

H = Path(__file__).resolve().parents[1]
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT / "projects" / "family_portrait_compare" / "new_frames"))
import raycam  # noqa: E402

name, sd, out = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
HEX = ["#DEA485", "#141414", "#F4F4F2", "#7FB2E5", "#A0A0A0", "#3A2A22", "#C8202C", "#D9A520", "#C49A6C", "#F08CAA"]
P = np.load(H / "parts" / f"{name}.npz")
V, F, L = P["v"].astype(float), P["f"].astype(np.int64), P["l"].astype(int)
C = np.load(sd / "contacts_model.npy")
cen = V[F].mean(1)
near = np.zeros(len(F), bool)
d, idx = cKDTree(cen).query(C[:, :3], k=6)
near[idx[d < 0.8]] = True
hi = C[:, 2].max()
head = C[C[:, 2] > 100, :3].mean(0) if (C[:, 2] > 100).any() else cen.mean(0)
sc = raycam.scene_of(V, F)
tiles = []
for cap, view in (("front", [0, 1, 0]), ("left side", [1, 0, 0]), ("right side", [-1, 0, 0]), ("from below, front", [0, 0.6, 1.0])):
    img, _, _ = raycam.render(V, F, L, HEX, view, head, 26, 20, px=26 / 300, scene=sc, highlight=near)
    im = Image.fromarray(img)
    ImageDraw.Draw(im).text((8, 6), f"{name}: support contacts in red ({cap})", fill=(0, 0, 0))
    tiles.append(im)
w, h = tiles[0].size
sh = Image.new("RGB", (w * 2, h * 2), "white")
for i, t in enumerate(tiles):
    sh.paste(t, ((i % 2) * w, (i // 2) * h))
sh.save(out, quality=90)
print("wrote", out)
