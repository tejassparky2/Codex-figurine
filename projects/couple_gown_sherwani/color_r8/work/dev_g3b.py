"""dev: G3 eyeball-sphere distance map at yaw 20 / 0 round the inner corner."""
import sys
sys.path.insert(0, '.'); sys.path.insert(0, 'work')
import numpy as np, cv2
import r6, hmap
import g8_spots as S
from wb import crop_of
sub = crop_of('groom', (28.4, -15.4, 103.2), 8.0)
V, F, L = sub['v'], sub['f'], sub['l']; cen = V[F].mean(1)
cc, rr, res = S.eyeball(V, F, L, (30.5, -16.0, 103.5))
print('sphere', np.round(cc, 3), round(rr, 3), round(res, 4))
fn, _ = r6.normals(V, F)
d = cen - cc; dist = np.linalg.norm(d, axis=1); rad = (fn * d).sum(1) / dist
dev = dist - rr
for yaw in (20, 0, -35):
    n = S.yaw_n(yaw)
    pr = hmap.Proj(V, F, S.G3_C, n, [0, 0, 1], 2.3, 120, None)
    ok = pr.ids >= 0; ids = np.maximum(pr.ids, 0)
    lab = np.where(ok, L[ids], -1)
    dv = np.where(ok, dev[ids], np.nan); rv = np.where(ok, rad[ids], np.nan)
    a = hmap.vis(np.clip(np.nan_to_num(dv, nan=0.5), -0.3, 0.5), -0.3, 0.5)
    b = hmap.vis(np.nan_to_num(rv, nan=0), 0.5, 1.0)
    for im in (a, b):
        hmap.contour(im, lab == 2, (0, 0, 255)); hmap.contour(im, lab == 1, (255, 0, 0))
    cv2.imwrite(f'work/g3b_y{yaw}.jpg', np.concatenate([a, b], 1))
    # skin faces in the disk near white: deviation stats
    W = pr.W
    yy, xx = np.mgrid[:W, :W]
    disk = np.hypot(xx - W / 2, yy - W / 2) < 1.9 * 120
    import scipy.ndimage as ndi
    nearw = ndi.distance_transform_edt(lab != 2) / 120 < 0.25
    m = ok & disk & nearw & (lab == 0)
    print(yaw, 'skin px near white: dev pct', np.round(np.nanpercentile(dv[m], [10, 50, 90]), 3), 'rad pct', np.round(np.nanpercentile(rv[m], [10, 50, 90]), 3))
