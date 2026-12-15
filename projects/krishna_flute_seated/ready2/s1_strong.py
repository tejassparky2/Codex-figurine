"""READY-2 (owner 2026-12-15: "for krishna yes make feather strong everything should be strong in all models and look
same from front"): hidden strengthening of r1h, paint unchanged elsewhere.
 1 PEACOCK FEATHER (#36, joined 31 %, free span 17.5 mm): material added only BEHIND the feather, inside its front
   outline shrunk by 0.7 x (depth of the added material from the feather's front) + M0, so it stays hidden at yaw 0
   and +-35 (tan 35 = 0.70).  Per ray straight back (+y, probe_feather.py, 0.1 mm):
     web    : when hair / crown is behind within D_WEB of the feather front, fill feather back -> that surface + SINK
     deepen : otherwise extend the feather backward to DEEP total (gate body = 3.5 mm thick), keeping 0.3 mm clear of
              anything behind.
 2 HEM FOLD (#4, built but NOT used by default (HEM_FILL=1 to use): the fill shows through the open front slit;
   the pocket gets a support blocker instead.  Original plan: 232 support touches trapped in the pocket under a curl at the plate, front-left): fill the pocket from
   the plate (z 0) up into the fold underside + 0.3 mm, only columns >= HEM_IN mm inside the open footprint edge, so
   the visible slit at the front edge stays as it was.
 Voxels 0.1 mm, marching cubes, manifold3d union keeping face ids (scripts/fragile_fix._union); new faces take the
 label of the nearest original face (green / gold / black where they meet feather, crown, hair; yellow at the hem).
usage: s1_strong.py r1h.npz out.npz"""
import sys, json
sys.path.insert(0, "C:/Users/tejas/Documents/figurines/scripts")
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage import measure
import fragile_fix as FX
src, dst = sys.argv[1:3]
D_WEB, SINK, DEEP, M0, HEM_IN, R = 8.0, 0.4, 3.6, 0.25, 1.0, 0.1
z = np.load(src); V, F, L = z["v"].astype(np.float64), z["f"].astype(np.int64), z["l"]
rep = {}
def mc(occ, origin, axes_order, sig):
    """occ[i, j, k] -> world mesh; axes_order maps array axes to world xyz indices; origin = world xyz of voxel (0,0,0)."""
    fld = ndimage.gaussian_filter(np.pad(occ, 2).astype(np.float32), sig)
    vv, ff, _, _ = measure.marching_cubes(fld, 0.5, spacing=(R, R, R)); vv -= 2 * R
    W = np.zeros_like(vv)
    for a, wi in enumerate(axes_order): W[:, wi] = vv[:, a]
    return W + origin, ff
# ---------------- feather
P = np.load("ready2/probe.npz"); X, Zg, Y, Fh = P["X"], P["Z"], P["Y"], P["F"]
lab0 = np.where(Fh[:, 0] >= 0, L[np.clip(Fh[:, 0], 0, None)], 255).reshape(X.shape)
g = lab0 == 5; cc, n = ndimage.label(g); g = cc == 1 + int(np.argmax(ndimage.sum(g, cc, range(1, n + 1))))
mask = ndimage.binary_fill_holes(g)
dist = ndimage.distance_transform_edt(mask) * R
y0, y1, y2 = (Y[:, k].reshape(X.shape) for k in range(3))
th = y1 - y0
web = mask & np.isfinite(y2) & (y2 - y0 <= D_WEB)
ok_web = web & (dist >= 0.7 * (y2 + SINK - y0) + M0)
ok_deep = mask & ~ok_web & (th < DEEP) & (dist >= 0.7 * DEEP + M0)
clear = np.where(np.isfinite(y2), y2 - 0.3, np.inf)
yend = np.where(ok_web, y2 + SINK, np.where(ok_deep, np.minimum(y0 + DEEP, clear), np.nan))
ys = y1 - 0.2
fp = (ok_web | ok_deep) & (yend > ys + 0.1)
rep["feather"] = {"outline_mm2": round(float(mask.sum() * R * R), 1), "web_mm2": round(float((fp & ok_web).sum() * R * R), 1),
                  "deepen_mm2": round(float((fp & ok_deep).sum() * R * R), 1), "thickness_median_mm": round(float(np.nanmedian(th[mask])), 2)}
ylo = float(np.nanmin(ys[fp])) - 0.3; yhi = float(np.nanmax(yend[fp])) + 0.3; yv = ylo + R * np.arange(int((yhi - ylo) / R) + 1)
occ = fp[..., None] & (yv[None, None] >= ys[..., None]) & (yv[None, None] <= yend[..., None])     # [iz, ix, iy]
W1, f1 = mc(occ, np.array([X[0, 0], ylo, Zg[0, 0]]), (2, 0, 1), 0.8)
rep["feather"]["fill_mm3"] = round(float(occ.sum() * R ** 3), 1)
# ---------------- hem pocket
zf = np.load("ready2/hem_zfirst.npy"); hx = np.arange(-54, -34, R); hy = np.arange(-26, -8, R); HX, HY = np.meshgrid(hx, hy)
raised = (zf > 0.05) & (zf < 3.0) & (HX > -48.5) & (HX < -41.5) & (HY > -21.5) & (HY < -14.5)
inside = ndimage.distance_transform_edt(np.isfinite(zf)) * R
col = raised & (inside >= HEM_IN)
zt = np.where(col, zf + 0.3, np.nan); zv = 0.05 + R * np.arange(int(np.nanmax(zt) / R) + 2)
occ2 = col[..., None] & (zv[None, None] <= zt[..., None])                                            # [iy, ix, iz]
fld = np.pad(occ2, 2).astype(np.float32); fld = ndimage.gaussian_filter(fld, (0.8, 0.8, 0))
vv, f2, _, _ = measure.marching_cubes(fld, 0.5, spacing=(R, R, R)); vv -= 2 * R
W2 = np.stack([hx[0] + vv[:, 1], hy[0] + vv[:, 0], 0.05 + vv[:, 2]], 1)
W2[:, 2] = np.maximum(W2[:, 2], 0.0)
rep["hem"] = {"pocket_mm2": round(float(raised.sum() * R * R), 1), "filled_mm2": round(float(col.sum() * R * R), 1),
              "left_open_edge_mm2": round(float((raised & ~col).sum() * R * R), 1), "fill_mm3": round(float(np.nansum(np.where(col, zf + 0.3, 0)) * R * R), 1)}
f2 = f2[:, ::-1]          # array axes (y, x, z) -> world (x, y, z) is an odd permutation: flip the winding
import os
if os.environ.get("HEM_FILL", "0") == "1":
    Wv = np.concatenate([W1, W2]); ff = np.concatenate([f1, f2 + len(W1)])
else:                    # READY-2 render check: the hem fill shows through the open slit at yaw 0 / +35 (5,019 / 7,124 px):
    Wv, ff = W1, f1      # NOT hidden -> the hem gets a support BLOCKER in the pocket instead (ready2/block_paint.py)
    rep["hem"]["used"] = False
extra = {"parent": z["parent"], "protect": z["protect"]}
V2, F2, L2, ex2 = FX._union(V, F, L, extra, Wv, ff, 255, print)
new = L2 == 255
C0 = V[F].mean(1); reg = np.flatnonzero(((C0[:, 2] > 100) & (C0[:, 0] > -12) & (C0[:, 0] < 24)) | ((C0[:, 2] < 6) & (C0[:, 0] < -36)))
C2 = V2[F2[new]].mean(1); _, nn = cKDTree(C0[reg]).query(C2); L2[new] = L[reg[nn]]
rgb2 = np.zeros((len(F2), 3), np.uint8); old = ~new
# carry rgb / parent for old faces via parent ids already mapped by _union (ex2); rgb by nearest for new
fidmap = ex2["parent"]
rgb2[new] = z["rgb"][reg[nn]]
# old faces: _union keeps their order index in face_id; recover by matching centroids would be slow: use parent->rgb is not 1:1, so map via KD on old faces
_, nn_old = cKDTree(C0).query(V2[F2[old]].mean(1)); rgb2[old] = z["rgb"][nn_old]
ex2["protect"][new] = False; ex2["parent"][new] = z["parent"][reg[nn]]
rep["new_faces"] = int(new.sum()); rep["new_labels"] = {int(k): int(v) for k, v in zip(*np.unique(L2[new], return_counts=True))}
rep["faces"] = [len(F), len(F2)]
np.savez_compressed(dst, v=V2.astype(np.float32), f=F2.astype(np.int32), l=L2.astype(np.uint8), parent=ex2["parent"].astype(np.int32),
                    protect=ex2["protect"].astype(bool), rgb=rgb2, new=new)
json.dump(rep, open(dst + ".json", "w"), indent=1); print(json.dumps(rep))
