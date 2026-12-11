"""Fit the art camera: silhouettes of the model (rv viewer, one GL context) over yaw x elev, scaled to the art dog's
bbox, best IoU with the art mask.  -> work/artcam.json, work/overlay_sil.png"""
import sys, json, numpy as np
sys.path.insert(0, r"C:/Users/tejas/Documents/figurines/projects/anime_elf_staff/work/tools"); import rv
from PIL import Image
from scipy import ndimage
art = np.asarray(Image.open("approved/kylo_order_art.png").convert("RGB")).astype(float)
bg = np.median(np.concatenate([art[0], art[-1], art[:, 0], art[:, -1]]), 0)
am = np.linalg.norm(art - bg, axis=-1) > 22; am = ndimage.binary_opening(am, iterations=2); am = ndimage.binary_fill_holes(am)
lab, n = ndimage.label(am); am = lab == np.bincount(lab.ravel())[1:].argmax() + 1
ys, xs = np.nonzero(am); A0 = (ys.min(), ys.max(), xs.min(), xs.max())
z = np.load("intake/mesh.npz"); V = z["v"]; F = z["f"]
lk = rv.Look(V, F, np.zeros(len(F), np.int16), ["#202020"])
c = (V.min(0) + V.max(0)) / 2; half = 80.0
def sil(yaw, elev, W=420):
    im = np.asarray(lk.shot(c, half, yaw=yaw, elev=elev, W=W, mode="lit")[0].convert("RGB")).astype(float)
    b = im[0, 0]; m = np.linalg.norm(im - b, axis=-1) > 30
    return ndimage.binary_fill_holes(m)
def fitmask(m):
    ys, xs = np.nonzero(m); crop = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    H = A0[1] - A0[0] + 1; W = A0[3] - A0[2] + 1
    im = Image.fromarray((crop * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    out = np.zeros_like(am); out[A0[0]:A0[1] + 1, A0[2]:A0[3] + 1] = np.asarray(im) > 127; return out
def iou(m): f = fitmask(m); return (f & am).sum() / (f | am).sum()
best = (0, None)
for yaw in range(-45, 46, 5):
    for elev in range(-15, 41, 5):
        s = iou(sil(yaw, elev))
        if s > best[0]: best = (s, (yaw, elev))
print("coarse", round(best[0], 3), best[1])
y0, e0 = best[1]
for yaw in np.arange(y0 - 4, y0 + 4.1, 1):
    for elev in np.arange(e0 - 4, e0 + 4.1, 1):
        s = iou(sil(yaw, elev))
        if s > best[0]: best = (s, (float(yaw), float(elev)))
print("fine", round(best[0], 3), best[1])
json.dump(dict(iou=float(best[0]), yaw=best[1][0], elev=best[1][1], art_bbox=[int(x) for x in A0], c=c.tolist(), half=half), open("work/artcam.json", "w"))
m = fitmask(sil(*best[1], W=900))
ov = art.copy(); ov[m & ~am] = [0, 120, 255]; ov[am & ~m] = [255, 0, 0]
Image.fromarray(ov.astype(np.uint8)).save("work/overlay_sil.png")
