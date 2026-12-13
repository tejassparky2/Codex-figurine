"""m4: dense face correspondence = MediaPipe 478 landmarks on the art and on the mesh (3D, ray-cast by color_v8) ->
thin-plate warp of the art onto the front render (the same registration the scores use) -> per-vertex signed distance
to the art's dark mask (brows + hairline ROIs) -> one conforming cut at 0.
  CAP (coordinator 2026-12-14): a face may change only within 0.40 mm (surface, edge-graph) of the current black|skin
  edge; art-vs-paint disagreements further away are NOT applied but measured and reported per feature
  (mm2 the art wants black / skin beyond the cap) = the follow-clay-or-art question for the owner.
  Only vertices seen well (visible, n.v > 0.25, registration confidence > 0) get a field value.
  FLAME/DECA: skipped (DECA licence non-commercial; chibi/semi-real lids miss by 1-3 mm per Gemini).  SAM2: not
  installed on this PC; the warp is landmark-only.
usage: m4_facefit.py WHO [--inp npz] [--cap 0.40] [--out npz]"""
import sys, json, time, argparse
from pathlib import Path
import numpy as np
from scipy.ndimage import distance_transform_edt, map_coordinates
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

ap = argparse.ArgumentParser()
ap.add_argument("who"); ap.add_argument("--inp"); ap.add_argument("--out"); ap.add_argument("--cap", type=float, default=0.40)
ap.add_argument("--brow-open", type=float, default=0.0, help="mm: open the art brow mask (removes thin ragged tips)")
ap.add_argument("--brow-smooth", type=float, default=0.0, help="mm: Gaussian sigma on the art SDF inside the brow ROI")
ap.add_argument("--wmin", type=float, default=0.0, help="minimum view weight (visibility x ramp(n.v)^2 x registration) for a vertex to follow the art")
a = ap.parse_args()
who = a.who
t0 = time.time()
d = C.load(a.inp or C.X / f"base/{who}.npz")
V, F, L = d["v"], d["f"], d["l"].astype(np.int64)
nv = len(V)
fx = C.fixed_mask(d, who)
ez = C.eye_zone(d, who, 2.4)
lk = C.look(d)
lab, ids, cam = C.label_image(lk, d, who)
ppm = C.PPM_FRONT
z = np.load(C.X / f"base/artcls_{who}.npz"); acls = z["cls"]; R = z["R"]
rois = C.feature_rois(R, ids.shape, ppm)
roi = rois["brow"] | rois["hair"]
dark = (acls == C.BLACK)
if a.brow_open > 0:
    from scipy.ndimage import binary_opening
    rr = max(int(round(a.brow_open * ppm)), 1)
    yy, xx = np.mgrid[-rr:rr + 1, -rr:rr + 1]
    dsk = (xx * xx + yy * yy) <= rr * rr
    bro = rois["brow"]
    dark = (dark & ~bro) | (binary_opening(dark & bro, structure=dsk) & bro)
sdf = (distance_transform_edt(dark) - distance_transform_edt(~dark)) / ppm       # + inside dark (mm)
if a.brow_smooth > 0:
    from scipy.ndimage import gaussian_filter
    sm = gaussian_filter(sdf, a.brow_smooth * ppm)
    sdf = np.where(rois["brow"], sm, sdf)
wimg, cosv = C.view_weights(d, who, cam, ids, ppm)
pr = cam.project(V)
px, py = pr[:, 0], pr[:, 1]
H_, W_ = ids.shape
inimg = (px >= 0) & (px < W_ - 1) & (py >= 0) & (py < H_ - 1)
qx = np.clip(np.round(px).astype(int), 0, W_ - 1); qy = np.clip(np.round(py).astype(int), 0, H_ - 1)
fid = ids[qy, qx]
cen = V[F].mean(1)
vd = np.asarray(cam.f, float); eye = np.asarray(cam.eye, float)
dep_f = np.where(fid >= 0, (cen[np.maximum(fid, 0)] - eye) @ vd, np.inf)
vis = inimg & (fid >= 0) & (np.abs(dep_f - (V - eye) @ vd) < 0.15)
good = vis & (wimg[qy, qx] > a.wmin) & roi[qy, qx]
field = map_coordinates(sdf, [py, px], order=1, mode="nearest")
may = ~fx & ~ez & np.isin(L, [C.BLACK, C.SKIN])
# cap: surface distance to the current black|skin edge of may faces
fa, fb, e = C.face_adj(F, nv)
bd = may[fa] & may[fb] & (L[fa] != L[fb])
ev = np.zeros(nv, bool); ev[e[bd].ravel()] = True
Dcap = C.gdist(V, F, ev, limit=3.0)
capv = Dcap <= a.cap
s = np.where(good & capv & C.region_vertices(F, nv, may), field, np.nan)
corr = may & np.isfinite(s[F]).all(1)
# report art wishes beyond the cap (faces fully seen, outside the cap)
ff = np.nanmean(np.where(good, field, np.nan)[F], 1)
ar = C.face_areas(V, F)
Df = Dcap[F].mean(1)
beyond = may & np.isfinite(ff) & (Df > a.cap)
want_black = beyond & (ff > 0.05) & (L == C.SKIN)
want_skin = beyond & (ff < -0.05) & (L == C.BLACK)
fbrow = np.zeros(len(F), bool)
qf = cam.project(cen); fx_ = np.clip(np.round(qf[:, 0]).astype(int), 0, W_ - 1); fy_ = np.clip(np.round(qf[:, 1]).astype(int), 0, H_ - 1)
inbrow = rois["brow"][fy_, fx_]; inhair = rois["hair"][fy_, fx_]
rep = {}
for nm, m in (("brows", inbrow), ("hair", inhair)):
    rep[nm] = dict(art_wants_black_beyond_cap_mm2=round(float(ar[want_black & m].sum()), 3),
                   art_wants_skin_beyond_cap_mm2=round(float(ar[want_skin & m].sum()), 3))
# mismatch map for the owner (follow the clay or the art?): magenta = art wants black, cyan = art wants skin, beyond cap
try:
    from PIL import Image
    lk0 = C.look(d)
    labm = d["l"].astype(np.int64).copy()
    labm[want_black & (inbrow | inhair)] = 8; labm[want_skin & (inbrow | inhair)] = 9
    dm = dict(d); dm["l"] = labm
    img, ids_, cam_ = C.label_image(lk0, dm, who, yaw=C.head_yaw(who), ppm=40, half=15)
    Image.fromarray(C.cls_to_rgb(img)).save(C.X / f"m4_facefit/{who}_beyond_cap.png")
except Exception as ex:
    print("mismatch map failed:", ex)
d2, ncut = C.split_by_field(d, s, C.BLACK, C.SKIN, corr)
d2, npr = C.prune_islands(d2, labels=(C.SKIN, C.BLACK), max_mm2=0.5, keep=C.fixed_mask(d2, who))
info = dict(cap=a.cap, seen_vertices=int(good.sum()), corridor_faces=int(corr.sum()), cut_faces=ncut, pruned=npr,
            beyond_cap=rep, faces=len(d2["f"]), runtime_s=round(time.time() - t0, 1))
out = Path(a.out) if a.out else C.X / f"m4_facefit/{who}.npz"
C.save(out, d2)
json.dump(info, open(out.with_suffix(".json"), "w"), indent=1)
print(who, info)
