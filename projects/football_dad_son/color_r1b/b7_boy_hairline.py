"""color_r1b b7 (coordinator MID3 item 6): re-trace the boy's curly hairline black edge onto the curls' own crease.
After b5 flattened the skin squiggles, the forehead is the morphological opening of the front height map (same grid as
b5: of (26.4,-31,149), view -y, 40 px/mm, 48 px opening, 0.3 mm blur).  In the hairline band (boy faces, |x - 26.4| < 11,
z from the sunglasses top + 1.5 mm to 158, front-facing, within 1.0 mm of the hair black|skin edge):
  black face lying ON the forehead (height above the base < 0.06 mm)   -> skin  (paint that spilled past the crease)
  skin face standing OFF the forehead (> 0.20 mm) and touching the hair -> black (curl clay that was painted skin)
then pieces < 0.05 mm2 go to their neighbour.  Paint only (no vertex moves).
usage: b7_boy_hairline.py in_turned.npz out.npz"""
import sys, json, time
sys.path.insert(0, "projects/football_dad_son/color_r1"); sys.path.insert(0, "projects/football_dad_son/color_r1/face")
sys.path.insert(2, "scripts")
import numpy as np, job, hmap, meshops
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

t0 = time.time()
z = dict(np.load(sys.argv[1]))
t = np.radians(-15.0); c_, s_ = np.cos(t), np.sin(t); Rz = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); P = z["person"].astype(np.int64); nf = len(F)
X = z["v"].astype(float) @ Rz.T + np.array([0, 0, 1.0])
c = X[F].mean(1); N, A = meshops.face_normals_areas(X, F)
glass = (P == 1) & (L == job.BLACK) & (c[:, 2] < 143.5) & (c[:, 2] > 130) & (np.abs(c[:, 0] - 26.4) < 14) & (c[:, 1] < -25)
gtop = float(np.percentile(X[F[glass]].reshape(-1, 3)[:, 2], 99.5))
of = np.array([26.4, -31.0, 149.0]); fu = np.array([1.0, 0, 0]); fv_ = np.array([0, 0, 1.0]); fe = np.array([0, -1.0, 0])
nearB = (P == 1) & (np.linalg.norm(c - of, axis=1) < 22)
gf = hmap.grid(X, F, nearB, of, fu, fv_, fe, ab=(0.0, 0.0), half=10.0, ppm=40)
Hh = gf["h"]; okh = np.isfinite(Hh)
ii = ndi.distance_transform_edt(~okh, return_distances=False, return_indices=True); Hfill = Hh[tuple(ii)]
base = ndi.gaussian_filter(ndi.grey_opening(Hfill, size=(48, 48)), 0.3 * 40)
dh = (c - of) @ fe - hmap.sample(base, gf, c, np.nan)
zone = (P == 1) & (np.abs(c[:, 0] - 26.4) < 11) & (c[:, 2] > gtop + 1.5) & (c[:, 2] < 158) & (c[:, 1] < -15) & (N @ fe > 0.2) \
       & np.isfinite(dh)
hair = (P == 1) & (L == job.BLACK) & (c[:, 2] > gtop + 1.5)
fa, fb, _ = meshops.face_adjacency(F, len(X))
ed = (hair[fa] & (L[fb] == job.SKIN) & (P[fb] == 1)) | (hair[fb] & (L[fa] == job.SKIN) & (P[fa] == 1))
ef = np.unique(np.r_[fa[ed], fb[ed]])
de, _ = cKDTree(c[ef]).query(c, k=1, distance_upper_bound=1.5)
band = zone & (de < 1.0)
# black faces on the forehead, grown from the skin side (6 rings) so valleys between curls stay black
L1 = L.copy(); to_skin = np.zeros(nf, bool); cs = band & (L == job.BLACK) & (dh < 0.06)
for _ in range(6):
    sk = (L1 == job.SKIN) & (P == 1)
    nb = np.zeros(nf, bool); nb[fa[sk[fb]]] = True; nb[fb[sk[fa]]] = True
    new = cs & nb & ~to_skin
    if not new.any():
        break
    to_skin |= new; L1[new] = job.SKIN
# skin faces off the forehead that touch the hair (grow 6 rings through raised skin)
to_black = np.zeros(nf, bool)
cand = band & (L1 == job.SKIN) & (dh > 0.20)
for _ in range(6):
    blk = (L1 == job.BLACK) | to_black
    nb = np.zeros(nf, bool); nb[fa[blk[fb]]] = True; nb[fb[blk[fa]]] = True
    new = cand & nb & ~to_black
    if not new.any():
        break
    to_black |= new
L1[to_black] = job.BLACK
# despeckle in the band
for lab in (job.BLACK, job.SKIN):
    same = (L1[fa] == L1[fb])
    n, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(nf, nf)), directed=False)
    ar = np.bincount(comp, A, n)
    sp = band & (L1 == lab) & (ar[comp] < 0.05)
    L1[sp] = job.SKIN if lab == job.BLACK else job.BLACK
info = {"sunglasses_top_z": round(gtop, 2), "band_mm2": round(float(A[band].sum()), 2),
        "black_to_skin_mm2": round(float(A[(L == job.BLACK) & (L1 == job.SKIN)].sum()), 3),
        "skin_to_black_mm2": round(float(A[(L == job.SKIN) & (L1 == job.BLACK)].sum()), 3)}
z["l"] = L1.astype(np.uint8)
np.savez(sys.argv[2], **z)
info["seconds"] = round(time.time() - t0, 1)
print(json.dumps(info)); json.dump(info, open(sys.argv[2].replace(".npz", ".json"), "w"), indent=1)
