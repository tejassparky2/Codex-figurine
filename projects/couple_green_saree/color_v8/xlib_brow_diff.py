"""color_v8: brow masks of two head crops in the color_v8x scorer frame (front, 44 px/mm), the art brows, IoU each vs
art and vs each other, and a diff image (art outline green; A only red; B only blue; both black).
usage: xlib_brow_diff.py a_crop.npz b_crop.npz OUT.png"""
import sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H / "xlib/lib"))
import numpy as np, common as C, cv2
from scipy import ndimage as ndi
who = "bride"
z = np.load(C.X / f"base/artcls_{who}.npz"); acls = z["cls"]; R = z["R"]
M = []
for p in sys.argv[1:3]:
    d = C.load(p); C.fixed_mask(d, who); lk = C.look(d)
    lab, ids, cam = C.label_image(lk, d, who)
    rois = C.feature_rois(R, lab.shape, C.PPM_FRONT)
    M.append(C.feature_sets(np.where(lab >= 0, lab, -1), rois)["brows"])
art = C.feature_sets(np.where(lab >= 0, acls, -1), rois)["brows"]
iou = lambda a, b: (a & b).sum() / max((a | b).sum(), 1)
print("IoU A-art", round(iou(M[0], art), 3), "B-art", round(iou(M[1], art), 3), "A-B", round(iou(M[0], M[1]), 3))
print("area mm2 A", round(M[0].sum() / C.PPM_FRONT ** 2, 3), "B", round(M[1].sum() / C.PPM_FRONT ** 2, 3), "art", round(art.sum() / C.PPM_FRONT ** 2, 3))
im = np.full(art.shape + (3,), 255, np.uint8)
im[M[0] & ~M[1]] = (0, 0, 255); im[M[1] & ~M[0]] = (255, 0, 0); im[M[0] & M[1]] = (40, 40, 40)
cn, _ = cv2.findContours(art.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
cv2.drawContours(im, cn, -1, (0, 170, 0), 1)
ys, xs = np.nonzero(art | M[0] | M[1]); y0, y1, x0, x1 = ys.min() - 15, ys.max() + 15, xs.min() - 15, xs.max() + 15
im = im[max(y0, 0):y1, max(x0, 0):x1]
im = cv2.resize(im, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
cv2.imwrite(sys.argv[3], im); print("ok")
