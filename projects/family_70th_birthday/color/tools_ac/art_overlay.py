"""The six parts put together (as glued) vs the APPROVED ART, from the front.
Renders the assembled parts orthographically from the front (person ids), fits scale + shift of the whole group's
silhouette to the art's silhouette, then reports per person: centre shift and head-top height difference in mm, and
the silhouette agreement (IoU) inside the person's own column.  Writes an overlay picture.
usage: python art_overlay.py out.jpg
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage, optimize

H = Path(__file__).resolve().parents[1]
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT / "projects" / "family_portrait_compare" / "new_frames"))
import raycam  # noqa: E402

NAMES = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
out = Path(sys.argv[1])
Vs, Fs, Ls, off = [], [], [], 0
for i, n in enumerate(NAMES):
    z = np.load(H / "parts" / f"{n}.npz")
    Vs.append(z["v"].astype(float)); Fs.append(z["f"].astype(np.int64) + off); Ls.append(np.full(len(z["f"]), i))
    off += len(z["v"])
V, F, L = np.vstack(Vs), np.vstack(Fs), np.concatenate(Ls)
PX = 0.2
lo, hi = V.min(0), V.max(0)
c = (lo + hi) / 2
hw, hh = (hi[0] - lo[0]) / 2 + 3, (hi[2] - lo[2]) / 2 + 3
sc = raycam.scene_of(V, F)
_, prim, _ = raycam.render(V, F, np.zeros(len(F), int), ["#808080"], [0, 1, 0], c, hw, hh, px=PX, scene=sc)
pid = np.where(prim >= 0, L[np.maximum(prim, 0)], -1)                 # model front view, person ids
mh, mw = pid.shape

art = np.asarray(Image.open(ROOT / "projects/family_70th_birthday/approved/family70_nobase_v1.png").convert("RGB")).astype(float)
bg = np.median(np.r_[art[:8].reshape(-1, 3), art[:, :8].reshape(-1, 3), art[:, -8:].reshape(-1, 3)], 0)
fg = np.linalg.norm(art - bg, axis=2) > 28
fg = ndimage.binary_opening(ndimage.binary_fill_holes(ndimage.binary_closing(fg, iterations=3)), iterations=2)
lab, n = ndimage.label(fg)
if n > 1:
    sizes = ndimage.sum(fg, lab, range(1, n + 1))
    fg = np.isin(lab, 1 + np.flatnonzero(sizes > 0.02 * sizes.max()))
ah, aw = fg.shape
msk = pid >= 0
# initial similarity from bounding boxes, then refine by maximising IoU
ay, ax_ = np.nonzero(fg); my, mx = np.nonzero(msk)
s0 = (ax_.max() - ax_.min()) / (mx.max() - mx.min())
t0 = np.array([ax_.min() - s0 * mx.min(), ay.max() - s0 * my.max()])


def warp(params, img):
    s, tx, ty = params
    yy, xx = np.mgrid[0:ah, 0:aw]
    u = (xx - tx) / s
    v = (yy - ty) / s
    return ndimage.map_coordinates(img.astype(np.float32), [v, u], order=0, cval=-1 if img.dtype != bool else 0)


def cost(params):
    m = warp(params, msk) > 0.5
    return -(m & fg).sum() / (m | fg).sum()


best = optimize.minimize(cost, [s0, *t0], method="Nelder-Mead", options=dict(xatol=0.05, fatol=1e-5, maxiter=400))
s, tx, ty = best.x
mm_per_artpx = PX / s
P = warp(best.x, pid).astype(int)
print(f"group silhouette IoU vs art: {-best.fun:.3f}  (1 art px = {mm_per_artpx:.3f} mm)")
rows = []
for i, n in enumerate(NAMES):
    m = P == i
    cols = np.flatnonzero(m.any(0))
    c0, c1 = cols.min(), cols.max()
    core = slice(c0 + (c1 - c0) // 4, c1 - (c1 - c0) // 4 + 1)        # middle half of the person's columns
    top_m = np.flatnonzero(m[:, core].any(1)).min()
    colmask = np.zeros_like(fg); colmask[:, core] = True
    art_col = fg & colmask & (P < 0) | fg & colmask & (P == i)            # art fg not claimed by another person
    top_a = np.flatnonzero(art_col[:, core].any(1)).min() if art_col[:, core].any() else top_m
    iou = (m[:, core] & fg[:, core]).sum() / max((m[:, core] | (fg[:, core] & ((P[:, core] == i) | (P[:, core] < 0)))).sum(), 1)
    cx_m = np.nonzero(m)[1].mean()
    rows.append((n, (top_a - top_m) * mm_per_artpx, iou))
    print(f"{n:8s} head top: art vs model {(top_m - top_a) * mm_per_artpx:+.1f} mm (model lower if +); column IoU {iou:.3f}")
# overlay: art, model outline per person in colour
img = art.copy() * 0.75 + 255 * 0.25
cols = np.array([[230, 60, 40], [40, 160, 60], [40, 90, 230], [220, 150, 20], [170, 40, 200], [20, 180, 200]], float)
for i in range(6):
    m = P == i
    edge = m & ~ndimage.binary_erosion(m, iterations=2)
    img[edge] = cols[i]
fe = fg & ~ndimage.binary_erosion(fg, iterations=2)
img[fe] = [0, 0, 0]
Image.fromarray(img.clip(0, 255).astype(np.uint8)).save(out, quality=90)
print("wrote", out)
