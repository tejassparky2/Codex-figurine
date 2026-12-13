"""m11: log-map decal projection of the art brows (instead of a camera projection).
Per brow: sub-mesh within 4 mm of the brow centre (MediaPipe brow points, 3D), potpourri3d vector-heat LOG MAP from
the centre vertex -> intrinsic 2D coords; an affine map log-map -> art pixels fitted on the 10 brow + 3 nearby
landmarks; every sub-mesh vertex samples the art brow mask (dark; Otsu for brown brows) as a signed distance in mm;
one conforming cut at 0, inside the same 0.40 mm cap as m4 (beyond-cap wishes are reported, not applied).
Validity check logged: log-map radius vs Euclidean distance near the centre.
usage: m11_logmap.py WHO [--inp npz] [--cap 0.4] [--out npz]"""
import sys, json, time, argparse, math
from pathlib import Path
import numpy as np
import cv2
from scipy.ndimage import distance_transform_edt, map_coordinates
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
import potpourri3d as pp

ap = argparse.ArgumentParser()
ap.add_argument("who"); ap.add_argument("--inp"); ap.add_argument("--out"); ap.add_argument("--cap", type=float, default=0.40)
a = ap.parse_args()
who = a.who
t0 = time.time()
d = C.load(a.inp or C.X / f"base/{who}.npz")
V, F, L = d["v"], d["f"], d["l"].astype(np.int64)
nv = len(V)
fx = C.fixed_mask(d, who); ez = C.eye_zone(d, who, 2.4)
A = C.art_landmarks()[who]; art = C._ART["img"]
L3 = C.landmarks3d(who)
# art brow mask in ART pixels
Lc = cv2.cvtColor(art, cv2.COLOR_RGB2LAB)[..., 0].astype(np.float32) * 100 / 255
s_all = np.full(nv, np.nan)
may = ~fx & ~ez & np.isin(L, [C.BLACK, C.SKIN])
fa, fb, e = C.face_adj(F, nv)
bd = may[fa] & may[fb] & (L[fa] != L[fb])
ev = np.zeros(nv, bool); ev[e[bd].ravel()] = True
Dcap = C.gdist(V, F, ev, limit=2.0)
info = {"brows": {}}
for nm, ids_b in (("L", C.BROW_L), ("R", C.BROW_R)):
    P3 = L3[ids_b]; ok = np.isfinite(P3).all(1)
    if ok.sum() < 5:
        continue
    cen3 = P3[ok].mean(0)
    sub_f = np.linalg.norm(V[F].mean(1) - cen3, axis=1) < 4.0
    uv_, inv = np.unique(F[sub_f], return_inverse=True)
    Fs = inv.reshape(-1, 3); Vs = V[uv_]
    tv = cKDTree(Vs)
    c0 = int(tv.query(cen3)[1])
    solver = pp.MeshVectorHeatSolver(Vs, Fs)
    LM = solver.compute_log_map(c0)
    # validity: |log| vs euclid within 1.5 mm
    eu = np.linalg.norm(Vs - Vs[c0], axis=1); m = (eu > 0.2) & (eu < 1.5)
    ratio = np.linalg.norm(LM[m], axis=1) / eu[m]
    # affine fit log-map -> art px on the brow landmarks
    j = tv.query(P3[ok])[1]
    X = np.c_[LM[j], np.ones(ok.sum())]
    M, res, *_ = np.linalg.lstsq(X, A[ids_b][ok], rcond=None)
    pred = X @ M
    fit_px = float(np.sqrt(((pred - A[ids_b][ok]) ** 2).sum(1)).mean())
    pxmm = math.sqrt(abs(np.linalg.det(M[:2])))                 # art px per mm
    # art brow mask round these landmarks
    hull = cv2.convexHull(np.round(A[ids_b]).astype(np.int32))
    roi = np.zeros(Lc.shape, np.uint8); cv2.fillPoly(roi, [hull[:, 0]], 1)
    roi = cv2.dilate(roi, np.ones((int(1.1 * pxmm) * 2 + 1,) * 2, np.uint8)).astype(bool)
    v = Lc[roi]
    if np.percentile(v, 10) > 20:
        t, _ = cv2.threshold(np.clip(v * 2.55, 0, 255).astype(np.uint8).reshape(-1, 1), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        t = float(np.clip(t / 2.55, 36, 60))
    else:
        t = 36.0
    dark = roi & (Lc < t)
    sdf = (distance_transform_edt(dark) - distance_transform_edt(~dark)) / pxmm
    q = np.c_[LM, np.ones(len(LM))] @ M
    val = map_coordinates(sdf, [q[:, 1], q[:, 0]], order=1, mode="nearest")
    inroi = roi[np.clip(np.round(q[:, 1]).astype(int), 0, roi.shape[0] - 1), np.clip(np.round(q[:, 0]).astype(int), 0, roi.shape[1] - 1)]
    gv = uv_[inroi & (Dcap[uv_] <= a.cap)]
    s_all[gv] = val[inroi & (Dcap[uv_] <= a.cap)]
    info["brows"][nm] = dict(sub_faces=int(sub_f.sum()), logmap_over_euclid_p5_50_95=np.round(np.percentile(ratio, [5, 50, 95]), 3).tolist(),
                             affine_fit_px=round(fit_px, 2), art_px_per_mm=round(pxmm, 1), thr=round(t, 1), field_vertices=int(len(gv)))
cf = may & np.isfinite(s_all[F]).all(1)
d2, ncut = C.split_by_field(d, s_all, C.BLACK, C.SKIN, cf)
d2, npr = C.prune_islands(d2, labels=(C.SKIN, C.BLACK), max_mm2=0.5, keep=C.fixed_mask(d2, who))
info.update(cut_faces=ncut, pruned=npr, faces=len(d2["f"]), runtime_s=round(time.time() - t0, 1))
out = Path(a.out) if a.out else C.X / f"m11_logmap/{who}.npz"
out.parent.mkdir(parents=True, exist_ok=True)
C.save(out, d2)
json.dump(info, open(out.with_suffix(".json"), "w"), indent=1)
print(who, info)
