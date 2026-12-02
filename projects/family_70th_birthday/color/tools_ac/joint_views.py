"""Close-ups of every hand / arm joint, assembled as in the model, in filament colours.
Row 1: as it will look.  Row 2: the same view with the seam line drawn red (skin faces touching the cut outline).
Also prints the exact seam step (outer skin of A vs outer skin of B at the outline), from dense surface samples.
usage: python joint_views.py out.jpg
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree

H = Path(__file__).resolve().parents[1]
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT / "projects" / "family_portrait_compare" / "new_frames"))
import raycam  # noqa: E402

NAMES = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
HEX = ["#DEA485", "#141414", "#F4F4F2", "#7FB2E5", "#A0A0A0", "#3A2A22", "#C8202C", "#D9A520", "#C49A6C", "#F08CAA"]
out = Path(sys.argv[1])
Vs, Fs, Ls, CAP, OWN, n = [], [], [], [], [], 0
for i, nm in enumerate(NAMES):
    z = np.load(H / "parts" / f"{nm}.npz")
    Vs.append(z["v"].astype(float)); Fs.append(z["f"].astype(np.int64) + n); Ls.append(z["l"].astype(int))
    CAP.append(z["cap"].astype(bool)); OWN.append(np.full(len(z["f"]), i)); n += len(z["v"])
V, F, L, cap, own = np.vstack(Vs), np.vstack(Fs), np.concatenate(Ls), np.concatenate(CAP), np.concatenate(OWN)
# seam faces: skin faces sharing a vertex with a cap face of the same part
capv = np.zeros(len(V), bool); capv[F[cap].ravel()] = True
seam = ~cap & capv[F].any(1)
sc = raycam.scene_of(V, F)


def samples(fi, k=6):
    a = V[F[fi]]
    r = np.random.default_rng(0).random((len(fi), k, 2))
    r = np.where(r.sum(-1, keepdims=True) > 1, 1 - r, r)
    return (a[:, None, 0] + r[..., :1] * (a[:, None, 1] - a[:, None, 0]) + r[..., 1:] * (a[:, None, 2] - a[:, None, 0])).reshape(-1, 3)


JOINTS = [  # name, parts (a, b), centre, view direction (camera looks along), half width
    ("grandma's wrist at the gold cuff", (1, 3), [-24.0, -14.0, 52.5], [0, 1, 0], 9),
    ("grandma's wrist, from her left", (1, 3), [-24.0, -14.0, 52.5], [0.7, 0.7, 0], 9),
    ("mom's wrist on the boy's shoulder", (4, 5), [55.3, -1.5, 78.3], [0, 1, 0], 10),
    ("mom's wrist, from her right", (4, 5), [55.3, -1.5, 78.3], [-0.7, 0.7, 0], 10),
    ("dad's shoulder, behind grandma (from the back)", (1, 2), [-2.5, 15.9, 90.1], [0, -1, 0], 12),
    ("girl / dad / grandma, front", (2, 3), [0.0, -8.0, 52.0], [0, 1, 0], 22),
]
tiles = []
for name, (pa, pb), c, view, hw in JOINTS:
    c = np.array(c, float)
    near = np.linalg.norm(V[F[:, 0]] - c, axis=1) < hw * 1.6
    sa = np.flatnonzero(seam & near & (own == pa)); sb = np.flatnonzero(~cap & near & (own == pb))
    stxt = ""
    if len(sa) and len(sb):
        d, _ = cKDTree(samples(sb)).query(V[F[sa]].mean(1))
        stxt = f"seam step median {np.median(d):.2f} mm, 95% {np.percentile(d, 95):.2f} mm"
    img, _, _ = raycam.render(V, F, L, HEX, view, c, hw, hw * 0.75, px=hw / 300, scene=sc)
    img2, _, _ = raycam.render(V, F, L, HEX, view, c, hw, hw * 0.75, px=hw / 300, scene=sc, highlight=seam)
    print(f"{name}: {stxt}")
    t = Image.fromarray(np.concatenate([img, img2], 0))
    dr = ImageDraw.Draw(t)
    dr.text((6, 4), name, fill=(0, 0, 0)); dr.text((6, img.shape[0] + 4), "seam line in red; " + stxt, fill=(0, 0, 0))
    tiles.append(t)
w, h = tiles[0].size
sheet = Image.new("RGB", (w * 3, h * 2), "white")
for i, t in enumerate(tiles):
    sheet.paste(t.resize((w, h)), ((i % 3) * w, (i // 3) * h))
sheet.save(out, quality=90)
print("wrote", out, sheet.size)
