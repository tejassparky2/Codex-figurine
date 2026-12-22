import sys, numpy as np, cv2
from pathlib import Path
from scipy import ndimage as ndi
from skimage.segmentation import watershed
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hmap
PPM = 50
out = []
for nm in ("bride_R", "bride_L", "groom_R", "groom_L"):
    cr = np.load(f"work/ring_{nm}_cr.npy"); seed = np.load(f"work/ring_{nm}_seed.npy")
    row = []
    for thr in (0.7, 1.5):
        R = cr > thr
        holes = ndi.binary_fill_holes(R) & ~R
        lb, k = ndi.label(holes)
        sd = ndi.binary_dilation(seed, iterations=int(0.3 * PPM))
        area = ndi.sum(np.ones_like(holes), lb, range(1, k + 1)); ov = ndi.sum(sd, lb, range(1, k + 1))
        keep = 1 + np.flatnonzero((area < 15 * PPM ** 2) & (ov > 0.3 * area) & (area > 4))
        S = np.isin(lb, keep)
        mk = np.zeros(cr.shape, np.int32)
        mk[~ndi.binary_dilation(S, iterations=int(0.5 * PPM))] = 1
        mk[S] = 2
        B = watershed(cr, mk) == 2
        B = ndi.binary_fill_holes(B)
        B = ndi.gaussian_filter(B.astype(np.float32), 0.06 * PPM) > 0.5
        print(nm, thr, "holes kept", len(keep), "S mm2", round(S.sum() / PPM**2, 2), "B mm2", round(B.sum() / PPM**2, 2))
        im = hmap.vis(cr, 0, 4); hmap.contour(im, seed, (255, 120, 0)); hmap.contour(im, B, (0, 0, 255), 2)
        ys, xs = np.nonzero(B | seed); y0, y1, x0, x1 = max(ys.min() - 40, 0), ys.max() + 40, max(xs.min() - 40, 0), xs.max() + 40
        row.append(cv2.resize(im[y0:y1, x0:x1], (600, int(600 * (y1 - y0) / (x1 - x0)))))
    h = max(r.shape[0] for r in row); row = [np.pad(r, ((0, h - r.shape[0]), (0, 0), (0, 0))) for r in row]
    out.append(np.concatenate(row, 1))
w = max(o.shape[1] for o in out)
cv2.imwrite("work/q_ring2.jpg", np.concatenate([np.pad(o, ((0, 0), (0, w - o.shape[1]), (0, 0))) for o in out], 0))
