import sys; sys.path.insert(0, '.')
import numpy as np, cv2
from scipy import ndimage as ndi
import r6, hmap
d = r6.load('work/st_g7/bride.npz'); V, F, L = d['v'], d['f'], d['l']; cen = V[F].mean(1)
c = np.array([-9.0, -4.0, 76.0]); out = []
for yaw in [0, -45, 45]:
    t = np.radians(yaw); n = np.array([np.sin(t), -np.cos(t), 0.0])
    sel = r6.ball(V, F, c, 9, cen)
    pr = hmap.Proj(V, F, c, n, [0, 0, 1], 6.0, 50, sel)
    ok = pr.ids >= 0; lab = np.where(ok, L[np.maximum(pr.ids, 0)], -1)
    H = np.where(ok, pr.H, np.nanmin(pr.H[ok]) - 1)
    k = int(1.0 * 50)
    se = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1))
    op = cv2.morphologyEx(H.astype(np.float32), cv2.MORPH_OPEN, se)
    rel = np.where(ok, H - op, 0)
    a = hmap.vis(np.clip(rel, 0, 0.6), 0, 0.6)
    col = np.array([[168,186,230],[16,14,14],[255,255,255],[51,204,255],[131,76,133]], np.uint8)
    lb = np.where(ok[..., None], col[np.clip(lab, 0, 4)], 255)
    cr = hmap.crease(pr.H, 50, 0.04); e = hmap.vis(np.clip(np.nan_to_num(cr), 0, 20), 0, 8)
    hmap.contour(a, lab == r6.GOLD, (0, 200, 255)); hmap.contour(e, lab == r6.GOLD, (0, 200, 255))
    out.append(np.concatenate([lb, a, e], 1))
cv2.imwrite('work/b56_maps.jpg', np.concatenate(out, 0))
