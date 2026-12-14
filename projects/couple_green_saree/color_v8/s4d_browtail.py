"""color_v8 s4d: bride L brow TAIL -> extend the black along the clay crest to the clay ridge end (rule C: a thin clay brow
tail is thickened, not dropped; min 0.42 mm wide).  Local height map along the tail's normal (PPM px/mm), crest =
convex ridge (negative Laplacian of the smoothed height); extension = the crest pixels within REACH mm of the painted tail
end that connect to it, skeletonised and dilated to >= 0.42 mm; skin -> black only (black never removed), conforming cut.
usage: s4d_browtail.py in.npz out.npz [--probe]   -> work/s4d_browtail.json, renders/s4probe/bt_*.png"""
import sys, os, json
from pathlib import Path
H0 = Path(__file__).resolve().parent; sys.path.insert(0, str(H0))
import numpy as np, v8, cv2, trimesh
from scipy import ndimage as ndi
from scipy.ndimage import map_coordinates
from skimage.morphology import skeletonize
from face_trace import cut_split
PPM, HALF = 200, 1.2
REACH = float(os.environ.get("BT_REACH", "0.6")); RQ = float(os.environ.get("BT_RQ", "70")); WMIN = 0.42
PROBE = "--probe" in sys.argv
z = dict(np.load(sys.argv[1])); OUT = sys.argv[2]
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
per = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
akeys = [k for k in ("parent", "s4frame") if k in z]
o, R, U, N, _ = v8.frame("bride")
c = V[F].mean(1); q = c - o; u, v, n = q @ R, q @ U, q @ N
br = (per == 1) & (L == v8.BLACK) & prot & (u < -5.5) & (u > -7.9) & (v > 0.6) & (v < 2.3) & (n > -3)
tail = c[br][np.argmin(u[br])]                  # the most lateral painted brow point = tail end
p = tail.copy()
loc0 = (np.linalg.norm(c - p, axis=1) < 0.6) & (per == 1)
nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); nn = nrm[loc0].sum(0); nn /= np.linalg.norm(nn)
ea = np.cross(nn, U); ea /= np.linalg.norm(ea); eb = np.cross(nn, ea)
near = (np.linalg.norm(c - p, axis=1) < HALF * 2) & (per == 1)
sub = np.flatnonzero(near); tm = trimesh.Trimesh(V, F[sub], process=False)
Wn = int(2 * HALF * PPM); aa = (np.arange(Wn) + 0.5) / PPM - HALF; A, B = np.meshgrid(aa, -aa)
org = p + A.ravel()[:, None] * ea + B.ravel()[:, None] * eb + nn * 3
loc, ri, ti = tm.ray.intersects_location(org, np.tile(-nn, (len(org), 1)), multiple_hits=False)
Hm = np.full(len(org), np.nan); Hm[ri] = (loc - p) @ nn; Fid = np.full(len(org), -1); Fid[ri] = sub[ti]
Hm = Hm.reshape(Wn, Wn); Fid = Fid.reshape(Wn, Wn); ok = Fid >= 0; fc = np.maximum(Fid, 0); Lim = np.where(ok, L[fc], -1)
Hf = np.where(ok, Hm, np.nanmin(Hm)); lap = ndi.laplace(ndi.gaussian_filter(Hf, 0.04 * PPM))
Bk = ok & (Lim == v8.BLACK); Sk = ok & (Lim == v8.SKIN)
ci = Wn // 2; dT = np.hypot(*(np.indices(Hm.shape) - ci)) / PPM          # distance to the tail end (image centre)
thr = np.percentile(lap[ok & (dT < 1.0)], 100 - RQ)                      # convex = lap below this
# only BEYOND the painted end, along the brow axis (brow centroid in the window -> tail end): no thickening of the brow body
II, JJ = np.indices(Hm.shape); bi, bj = np.nonzero(Bk & (dT < 1.0)); ax = np.array([ci - bi.mean(), ci - bj.mean()]); ax /= np.linalg.norm(ax)
along = ((II - ci) * ax[0] + (JJ - ci) * ax[1]) / PPM
crest = ok & (lap < min(thr, 0)) & Sk & (dT < REACH) & (along > -0.05)
# the clay ridge END: the RAISED clay (height within HDROP of the painted tail's own height) beyond the painted end that
# connects to it, i.e. the ridge bulb the paint stops short of
HDROP = float(os.environ.get("BT_HDROP", "0.04"))
Hs = ndi.gaussian_filter(Hf, 0.03 * PPM)
htip = np.percentile(Hs[Bk & (dT < 0.15)], 50)
raised = ok & Sk & (Hs > htip - HDROP) & (dT < REACH) & (along > 0)
lbr, _ = ndi.label(raised | Bk); kk = np.unique(lbr[Bk & (dT < 0.2)]); kk = kk[kk > 0]
E = np.isin(lbr, kk) & raised
pk = np.unravel_index(np.argmax(np.where(E, dT, -1)), dT.shape) if E.any() else (ci, ci)
ext_len = float(dT[pk]) if E.any() else 0.0
sk = E
M = Bk | E
Ms = ((ndi.gaussian_filter(M.astype(np.float32), 0.05 * PPM) > 0.5) & (ndi.binary_dilation(E, iterations=int(0.03 * PPM)) | Bk)) | Bk
add = Ms & ~Bk & Sk
rep = dict(tail=[round(x, 3) for x in tail.tolist()], tail_uv=[round(float((tail - o) @ R), 3), round(float((tail - o) @ U), 3)],
           crest_px=int(crest.sum()), ext_len_mm=round(float(ext_len), 3), peak_from_tail_mm=round(float(dT[pk]), 3), add_img_mm2=round(add.sum() / PPM ** 2, 4))
im = cv2.cvtColor((np.clip((Hf - np.nanpercentile(Hf, 1)) / max(np.nanpercentile(Hf, 99) - np.nanpercentile(Hf, 1), 1e-9), 0, 1) * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
im2 = cv2.cvtColor((np.clip(-lap / max(-lap.min(), 1e-9), 0, 1) * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
for img in (im, im2):
    for mk_, col in ((Bk, (0, 0, 255)), (crest, (0, 200, 0)), (Ms, (255, 255, 0))):
        cn2, _ = cv2.findContours(mk_.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); cv2.drawContours(img, cn2, -1, col, 1)
cv2.imwrite(str(H0 / "renders/s4probe/bt_tail.png"), np.hstack([im, im2]))
print(rep, flush=True)
if not PROBE and add.any():
    sd = (ndi.distance_transform_edt(~Ms) - ndi.distance_transform_edt(Ms)) / PPM
    vs = np.unique(F[near]); qq = V[vs] - p
    pi_, pj_ = (-(qq @ eb) + HALF) * PPM - 0.5, (qq @ ea + HALF) * PPM - 0.5
    hv = map_coordinates(np.nan_to_num(Hm, nan=-99), [pi_, pj_], order=1, mode="nearest")
    ins = (pi_ > 2) & (pi_ < Wn - 3) & (pj_ > 2) & (pj_ < Wn - 3) & (np.abs(qq @ nn - hv) < 0.06)
    zonev = map_coordinates((ndi.binary_dilation(add, iterations=int(0.06 * PPM))).astype(np.float32), [pi_, pj_], order=0) > 0.5
    s = np.full(len(V), np.nan); sel = ins & zonev
    s[vs[sel]] = map_coordinates(sd, [pi_[sel], pj_[sel]], order=1, mode="nearest")
    s[np.unique(F[~np.isin(L, [v8.SKIN, v8.BLACK]) | (per != 1)])] = np.nan
    extra = [L, per, prot] + [z[kk].astype(np.int64) for kk in akeys]
    V, F, outa, ncut = cut_split(V, F, s, extra)
    L, per, prot = outa[0], outa[1].astype(np.int64), outa[2].astype(bool)
    for kk, arr in zip(akeys, outa[3:]):
        z[kk] = arr
    s = np.concatenate([s, np.zeros(len(V) - len(s))]); sf = np.where(np.isfinite(s[F]).all(1), s[F].mean(1), 1.0)
    m = (per == 1) & (L == v8.SKIN) & (sf < 0)
    ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    L[m] = v8.BLACK; prot[m] = True
    rep.update(cut=int(ncut), to_black_mm2=round(float(ar[m].sum()), 4)); print(rep)
    z.update(v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), person=per.astype(np.int8), protect=prot)
    np.savez(OUT, **z)
json.dump(rep, open(H0 / "work/s4d_browtail.json", "w"), indent=1)
