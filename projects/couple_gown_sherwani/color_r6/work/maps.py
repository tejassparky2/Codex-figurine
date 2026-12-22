"""quick look: height relief + crease map of a part around c from snapview yaw, black contour.  maps.py part.npz X Y Z HALF PPM YAW out.jpg [ELEV]"""
import sys, numpy as np, cv2
from pathlib import Path
from scipy import ndimage as ndi
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import r6, hmap, snapview
a = sys.argv; d = r6.load(Path(a[1])); c = [float(x) for x in a[2:5]]; half = float(a[5]); ppm = int(a[6]); yaw = float(a[7])
elev = float(a[9]) if len(a) > 9 else 0
V, F, L = d["v"], d["f"], d["l"]
sel = r6.ball(V, F, c, 1.6 * half)
pr = hmap.Proj(V, F, c, snapview.view_dir(yaw, elev), [0, 0, 1], half, ppm, sel)
ok = pr.ids >= 0; lab = np.where(ok, L[np.maximum(pr.ids, 0)], -1); prot = ok & d["protect"][np.maximum(pr.ids, 0)]
H = np.where(ok, pr.H, np.nan)
k = int(1.0 * ppm); se = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1))
Hf = np.where(ok, H, np.nanmin(H) - 2).astype(np.float32)
rel = Hf - cv2.morphologyEx(Hf, cv2.MORPH_OPEN, se)
cr = snapview.crease_img(pr)
ims = [hmap.vis(H), hmap.vis(np.clip(rel, 0, 0.8), 0, 0.8), hmap.vis(cr, 0, 4)]
for im in ims:
    hmap.contour(im, lab == r6.BLACK, (0, 0, 255)); hmap.contour(im, prot, (0, 200, 0))
cv2.imwrite(a[8], np.concatenate(ims, 1))
