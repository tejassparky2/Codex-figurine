"""Front-view frame mask per pair: first hit black, frame exit within 3 mm, and a gap behind it (stands off the face)."""
import sys, json
from pathlib import Path
import numpy as np
from scipy import ndimage
from PIL import Image
H = Path(__file__).resolve().parent; ROOT = H.parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(H))
import raycam
z = np.load(H / "src.npz"); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
ax = json.load(open(H / "frames_axes.json"))
sc = raycam.scene_of(V, F)
PX = 0.05; HW, HH = 30.0, 14.0
def cast(org, d):
    res = sc.run(org.astype(np.float32), np.repeat(d[None], len(org), 0).astype(np.float32), output=1)
    return res["geomID"] >= 0, res["tfar"].astype(float), res["primID"].astype(np.int64)
for name in ("dad", "mom"):
    fwd = np.array(ax[name]["fwd"]); cen = np.array(ax[name]["centre"]); d = -fwd
    dd, r, u = raycam.basis(d)
    W = int(2 * HW / PX); Hh = int(2 * HH / PX)
    gx, gy = np.meshgrid((np.arange(W) + 0.5) * PX - HW, HH - (np.arange(Hh) + 0.5) * PX)
    org = cen[None] + gx.reshape(-1, 1) * r + gy.reshape(-1, 1) * u - dd * 60
    h1, t1, p1 = cast(org, dd)
    blk = h1 & (L[np.maximum(p1, 0)] == 1)
    o2 = org + dd * (t1 + 1e-3)[:, None]
    h2, t2, p2 = cast(np.where(h1[:, None], o2, org), dd)
    o3 = org + dd * (t1 + t2 + 2e-3)[:, None]
    h3, t3, p3 = cast(np.where(h1[:, None], o3, org), dd)
    exitd = np.where(h1 & h2, t2, np.inf); gap = np.where(h1 & h2 & h3, t3, np.inf)
    M = (blk & (exitd < 3.0) & (gap > 0.15)).reshape(Hh, W)
    # keep components touching the big ones (rims), drop specks (hair strands)
    lab, nl = ndimage.label(M); sz = ndimage.sum(M, lab, range(1, nl + 1))
    keep = np.isin(lab, 1 + np.flatnonzero(sz * PX * PX > 1.0))
    print(name, "mask comps", nl, "sizes mm2", np.sort(sz * PX * PX)[::-1][:6].round(2))
    M = keep
    # skin depth behind (from the front, ignoring the frame) = t1 + t2 + t3 where frame; elsewhere t1
    front = np.where(M.reshape(-1), t1, np.nan).reshape(Hh, W)
    back = np.where(M.reshape(-1), t1 + t2, np.nan).reshape(Hh, W)
    skin = np.where(M.reshape(-1), t1 + t2 + t3, t1).reshape(Hh, W)
    np.savez(H / f"maps_{name}.npz", M=M, front=front, back=back, skin=skin, blk=blk.reshape(Hh, W),
             t1=t1.reshape(Hh, W), cen=cen, fwd=fwd, r=r, u=u, d=dd, px=PX, hw=HW, hh=HH)
    dt = ndimage.distance_transform_edt(M) * PX
    sk = (dt >= ndimage.maximum_filter(dt, 7) - 1e-9) & M & (dt > 0.15)
    print(f"  mask {M.sum() * PX * PX:.1f} mm2; face-on rim width ~ 2*ridge: median {2 * np.median(dt[sk]):.2f} p10 {2 * np.percentile(dt[sk], 10):.2f} p90 {2 * np.percentile(dt[sk], 90):.2f}")
    dep = (back - front)[M]; gp = (skin - back)[M]
    print(f"  depth median {np.median(dep):.2f} [{np.percentile(dep, 5):.2f},{np.percentile(dep, 95):.2f}]  gap median {np.median(gp):.2f} [{np.percentile(gp, 5):.2f},{np.percentile(gp, 95):.2f}]")
    print(f"  front depth range {np.nanmin(front):.2f}..{np.nanmax(front):.2f} (wrap)")
    # pictures: mask over front image; gap colour map
    img = np.full((Hh, W, 3), 235, np.uint8)
    img[blk.reshape(Hh, W)] = (60, 60, 60)
    g = np.clip(gp / 4.0, 0, 1)
    col = np.stack([255 * g, 255 * (1 - g), 40 + 0 * g], 1).astype(np.uint8)
    img[M] = col
    fr = np.clip((front - np.nanmin(front)) / (np.nanmax(front) - np.nanmin(front) + 1e-9), 0, 1)
    img2 = np.full((Hh, W, 3), 235, np.uint8); img2[M] = (np.stack([fr[M], fr[M], 1 - fr[M]], 1) * 255).astype(np.uint8)
    Image.fromarray(np.concatenate([img, img2], 0)).save(H / f"mask_{name}.png")
