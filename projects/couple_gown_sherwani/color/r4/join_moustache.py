"""Couple round 4: join the groom's moustache to the beard at both mouth corners (art couple_v2.png: the moustache
runs down at the corners into the beard; the r4h render showed a skin gap at his left corner).
In r4/groom/cls.npy (backup cls_prejoin.npy): the moustache = the black component holding SEED (just above the upper
lip); at each tip, a round-capped black stroke of width W mm to the nearest beard pixel (black, other component).
usage: join_moustache.py [W=0.9] [SEED_X=0] [SEED_Z=91.4]"""
import json, shutil, sys, numpy as np
from pathlib import Path
from scipy.ndimage import label, distance_transform_edt as edt
W = float(sys.argv[1]) if len(sys.argv) > 1 else 0.9
SX = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0; SZ = float(sys.argv[3]) if len(sys.argv) > 3 else 91.4
p = Path('r4/groom/cls.npy'); bak = p.with_name('cls_prejoin.npy')
if not bak.exists():
    shutil.copy(p, bak)
c = np.load(bak); fr = json.load(open('r4/groom/frame.json')); X0, X1, Z0, Z1 = fr['win']; PPM = fr['ppm']
px = lambda x, z: (int((Z1 - z) * PPM), int((x - X0) * PPM))
BLACK = 1
# work in the mouth band only (fast); the beard and moustache meet there
r0, c0 = px(-14, 95); r1, c1 = px(14, 84)
sub = c[r0:r1, c0:c1]; blk = sub == BLACK
lab, n = label(blk)
sr, sc = px(SX, SZ); sr -= r0; sc -= c0
win = blk[max(sr - 40, 0):sr + 40, max(sc - 40, 0):sc + 40]
ids = lab[max(sr - 40, 0):sr + 40, max(sc - 40, 0):sc + 40][win]
mid = np.bincount(ids[ids > 0]).argmax()
mo = lab == mid
rr, cc = np.nonzero(mo)
other = blk & ~mo
print('moustache %.1f mm2; beard pieces in band %d' % (mo.sum() / PPM ** 2, n - 1))
if not other.any():
    raise SystemExit('moustache already joined to the beard in this band: nothing to do')
_, (ir, ic) = edt(~other, return_indices=True)
yy, xx = np.mgrid[0:sub.shape[0], 0:sub.shape[1]]
for side, k in (('left (image)', cc.argmin()), ('right (image)', cc.argmax())):
    a = np.array([rr[k], cc[k]], float); b = np.array([ir[rr[k], cc[k]], ic[rr[k], cc[k]]], float)
    d = b - a; L2 = max(d @ d, 1e-9)
    t = np.clip(((yy - a[0]) * d[0] + (xx - a[1]) * d[1]) / L2, 0, 1)
    dist = np.hypot(yy - (a[0] + t * d[0]), xx - (a[1] + t * d[1]))
    stroke = dist <= W * PPM / 2
    sub[stroke] = BLACK
    print('%s tip (x %.2f, z %.2f) -> beard (x %.2f, z %.2f): gap %.2f mm, stroke %.2f mm2' % (
        side, (a[1] + c0) / PPM + X0, Z1 - (a[0] + r0) / PPM, (b[1] + c0) / PPM + X0, Z1 - (b[0] + r0) / PPM,
        np.sqrt(L2) / PPM, stroke.sum() / PPM ** 2))
c[r0:r1, c0:c1] = sub
np.save(p, c)
# round the joins (first try had square-ish caps and notches): closing 0.4 mm then Gaussian 0.25 mm, black vs skin only,
# inside the corner patches (lips and the rest of the beard untouched)
from scipy.ndimage import gaussian_filter
c = np.load(p); sub = c[r0:r1, c0:c1]
blk = sub == BLACK
cl = edt(edt(~blk) > 0.4 * PPM) > 0.4 * PPM        # closing: dilate 0.4 then erode 0.4
sm = gaussian_filter((cl | blk).astype(float), 0.25 * PPM) > 0.5
patch = np.zeros_like(blk)
for x, z in ((-7.6, 90.2), (7.6, 90.3)):
    pr, pc = px(x, z); pr -= r0; pc -= c0
    patch |= np.hypot(yy - pr, xx - pc) <= 1.6 * PPM
ch = patch & np.isin(sub, (0, BLACK)) & (sm != blk)
sub[ch & sm] = BLACK; sub[ch & ~sm] = 0
c[r0:r1, c0:c1] = sub; np.save(p, c)
print('rounded joins: %.2f mm2 changed' % (ch.sum() / PPM ** 2))
