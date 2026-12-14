"""Snap a painted boundary onto the clay fold next to it (image space, one view).  In view (centre, half, yaw, el) at
W px: STEP = depth step > 0.3 mm or soft crease (5x5-mean normals differ > ANG deg across OFF mm).  For every image row
whose pixel at a FROM|TO boundary (TO on the left, FROM on the right) lies in BOX and is > 0.15 mm from a step: walk right
through FROM pixels until a step pixel, at most MAXW mm; the faces seen there become TO.  usage:
snap_fold.py in.npz out.npz FROM TO "cx,cy,cz" half yaw el W box MAXW"""
import sys, os
import numpy as np
from scipy import ndimage
sys.path.insert(0, '../../..')
import rv
src, dst, FR, TO = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
c = [float(t) for t in sys.argv[5].split(",")]; half = float(sys.argv[6]); yw, el = float(sys.argv[7]), float(sys.argv[8])
W = int(sys.argv[9]); box = [float(t) for t in sys.argv[10].split(",")]; MAXW = float(sys.argv[11])
OFF = float(os.environ.get('OFF', '0.6')); ANG = float(os.environ.get('ANG', '10'))
z = dict(np.load(src)); V = z["v"].astype(float); F = z["f"]; L = z["l"].astype(np.int64).copy(); C = V[F].mean(1)
lk = rv.Look(V, F, L, list(rv.HEXPV))
ids, cam = lk.ids(c, half, yw, el, W); ids = np.asarray(ids).astype(np.int64)
fg = (ids >= 0) & (ids < len(F)); idc = np.where(fg, ids, 0)
d = np.asarray(cam.f, float); eye = np.asarray(cam.eye, float)
dep = np.where(fg, (C[idc] - eye) @ d, np.inf); lab = np.where(fg, L[idc], -1)
step = np.zeros_like(fg)
for ax, sh in ((0, 1), (0, -1), (1, 1), (1, -1)):
    step |= fg & ((np.abs(np.roll(dep, sh, ax) - dep) > 0.3) | ~np.roll(fg, sh, ax))
FN = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); FN /= np.maximum(np.linalg.norm(FN, axis=1), 1e-15)[:, None]
nimg = np.where(fg[..., None], FN[idc], 0.0)
nimg = np.stack([ndimage.uniform_filter(nimg[..., k], 5) for k in range(3)], -1); nimg /= np.maximum(np.linalg.norm(nimg, axis=-1), 1e-9)[..., None]
mmpx = 2 * half / W; off = max(1, int(round(OFF / mmpx)))
for ax in (0, 1):
    ok_ = np.roll(fg, off, ax) & np.roll(fg, -off, ax) & fg
    step |= ok_ & ((np.roll(nimg, off, ax) * np.roll(nimg, -off, ax)).sum(-1) < np.cos(np.radians(ANG)))
dist = ndimage.distance_transform_edt(~step) * mmpx
P = C[idc]
inb = fg & (P[..., 0] > box[0]) & (P[..., 0] < box[1]) & (P[..., 1] > box[2]) & (P[..., 1] < box[3]) & (P[..., 2] > box[4]) & (P[..., 2] < box[5])
mw = int(MAXW / mmpx); sel = set(); rows = 0
for r in range(lab.shape[0]):
    xs = np.flatnonzero((lab[r, :-1] == TO) & (lab[r, 1:] == FR) & inb[r, 1:])
    for x in xs:
        if dist[r, x + 1] <= 0.15: continue
        k = x + 1; got = []
        while k < lab.shape[1] and k - x <= mw and lab[r, k] == FR and not step[r, k]:
            got.append(idc[r, k]); k += 1
        if k - x <= mw and k < lab.shape[1] and step[r, k]:
            sel.update(got); rows += 1
sel = np.array(sorted(sel), np.int64)
ar = 0.5 * np.linalg.norm(np.cross(V[F[sel, 1]] - V[F[sel, 0]], V[F[sel, 2]] - V[F[sel, 0]]), axis=1) if len(sel) else np.zeros(0)
print("rows snapped %d, faces %d -> label %d, %.3f mm2" % (rows, len(sel), TO, ar.sum()))
L[sel] = TO; z["l"] = L; np.savez(dst, **z)
