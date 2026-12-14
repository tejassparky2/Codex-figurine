"""Is a colour boundary on a clay step?  In each view: face-id image -> label image + depth (face centroid along the view
ray).  A STEP pixel has a 4-neighbour whose depth differs by > DSTEP mm (cloth layer edge, fold edge or silhouette).
For every A|B boundary pixel: distance (mm) to the nearest step pixel.  Prints per view the share of boundary length
within 0.15 / 0.30 mm of a step and writes an overlay (black = step, cyan = boundary on a step <= 0.3 mm, magenta =
boundary off the steps).  usage: step_test.py model.npz A B "cx,cy,cz" half "yaw:el,.." W DSTEP out.jpg [box]"""
import sys
import numpy as np
from scipy import ndimage
sys.path.insert(0, '../../..')
import rv
src, A, B = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
c = [float(t) for t in sys.argv[4].split(",")]; half = float(sys.argv[5])
views = [tuple(float(u) for u in t.split(":")) for t in sys.argv[6].split(",")]
W = int(sys.argv[7]); DST = float(sys.argv[8]); out = sys.argv[9]
import os; OFF = float(os.environ.get('OFF', '0.4')); ANG = float(os.environ.get('ANG', '20'))
box = [float(t) for t in sys.argv[10].split(",")] if len(sys.argv) > 10 else None
z = np.load(src); V = z["v"].astype(float); F = z["f"]; L = z["l"].astype(np.int64); C = V[F].mean(1)
H8 = list(rv.HEXPV); H8[3] = "#EFC13A"; H8[0] = "#E6BAA8"
lk = rv.Look(V, F, L, H8)
tiles = []
for yw, el in views:
    ids, cam = lk.ids(c, half, yw, el, W)
    ids = np.asarray(ids).astype(np.int64)
    fg = (ids >= 0) & (ids < len(F))
    idc = np.where(fg, ids, 0)
    d = np.asarray(cam.f, float); eye = np.asarray(cam.eye, float)
    dep = np.where(fg, (C[idc] - eye) @ d, np.inf)
    lab = np.where(fg, L[idc], -1)
    step = np.zeros_like(fg)
    for ax, sh in ((0, 1), (0, -1), (1, 1), (1, -1)):
        dn = np.roll(dep, sh, ax); bg = ~np.roll(fg, sh, ax)
        step |= fg & ((np.abs(dn - dep) > DST) | bg)
    # soft crease: surface normals (face normals, 5x5 mean) differ by > ANG deg between pixels OFF mm apart
    FN = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); FN /= np.maximum(np.linalg.norm(FN, axis=1), 1e-15)[:, None]
    nimg = np.where(fg[..., None], FN[idc], 0.0)
    nimg = np.stack([ndimage.uniform_filter(nimg[..., k], 5) for k in range(3)], -1)
    nimg /= np.maximum(np.linalg.norm(nimg, axis=-1), 1e-9)[..., None]
    off = max(1, int(round(OFF / (2 * half / W))))
    soft = np.zeros_like(fg)
    for ax in (0, 1):
        a_ = np.roll(nimg, off, ax); b_ = np.roll(nimg, -off, ax)
        cosang = (a_ * b_).sum(-1)
        ok_ = np.roll(fg, off, ax) & np.roll(fg, -off, ax) & fg
        soft |= ok_ & (cosang < np.cos(np.radians(ANG)))
    step |= soft
    bnd = np.zeros_like(fg)
    for ax, sh in ((0, 1), (0, -1), (1, 1), (1, -1)):
        ln = np.roll(lab, sh, ax)
        bnd |= ((lab == A) & (ln == B)) | ((lab == B) & (ln == A))
    if box is not None:
        P = C[idc]; inb = (P[..., 0] > box[0]) & (P[..., 0] < box[1]) & (P[..., 1] > box[2]) & (P[..., 1] < box[3]) & (P[..., 2] > box[4]) & (P[..., 2] < box[5])
        bnd &= inb
    mmpx = 2 * half / W
    dist = ndimage.distance_transform_edt(~step) * mmpx
    db = dist[bnd]
    if len(db):
        print("view y%g e%g: boundary %d px (%.1f mm), on a step <=0.15 mm %.0f %%, <=0.30 mm %.0f %%, median %.2f mm" % (
            yw, el, bnd.sum(), bnd.sum() * mmpx, 100 * (db <= 0.15).mean(), 100 * (db <= 0.30).mean(), np.median(db)))
    else:
        print("view y%g e%g: no %d|%d boundary" % (yw, el, A, B))
    img, _ = lk.shot(c, half, yw, el, W, mode="flat", ss=1)
    im = np.asarray(img.convert("RGB")).copy()
    if im.shape[:2] != step.shape:
        from PIL import Image
        im = np.asarray(Image.fromarray(im).resize(step.shape[::-1])).copy()
    im[step] = (0, 0, 0)
    on = bnd & (dist <= 0.30); off = bnd & (dist > 0.30)
    k = ndimage.binary_dilation(on, iterations=1); im[k] = (0, 230, 255)
    k = ndimage.binary_dilation(off, iterations=1); im[k] = (255, 0, 255)
    from PIL import Image
    tiles.append(rv.label(Image.fromarray(im), "y%g e%g black=step cyan=on magenta=off" % (yw, el)))
rv.grid(tiles, len(tiles)).save(out, quality=88); print("wrote", out)
