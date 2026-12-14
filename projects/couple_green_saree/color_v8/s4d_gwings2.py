"""color_v8 s4d: groom eye WINGS -> skin, by the CLAY LID OPENING (coordinator 4d item 2; the s4b sphere-only cut was
rejected: skin holes at the front corners, lash|white gap at y45).
Per eye, in the head frame seen from the front THROUGH the frame (frame faces not in the ray mesh), PPM px/mm:
  sphere  = trimmed fit on the white beside the iris (+-2 u, +-0.5 v), refit on the on-sphere white (as s4b);
  opening = O_ws as in s4_eyes: watershed on the crease map between the ball core (|d| < TCORE) and the lids (d > TOUT),
            opened + hole-filled, largest part, contour smoothed (SIG_W) = where the lid meets the ball;
  field   = signed distance to the opening (mm, + outside) at each vertex's front projection;
  change  = WHITE faces only, and only where the face is (a) outside the opening by > MARG, (b) on the skin side of the
            crease (off the ball outward, d > DOFF), (c) not within LASHD of a black face (no lash|white gap);
            a conforming cut along field = MARG on all-white faces, then those faces -> skin.  Black never changes.
usage: s4d_gwings2.py in.npz out.npz [--probe]   -> work/s4d_gwings2.json, renders/s4probe/gw2_<eye>.png"""
import sys, os, json
from pathlib import Path
H0 = Path(__file__).resolve().parent; sys.path.insert(0, str(H0))
import numpy as np, v8, cv2, trimesh
from scipy import ndimage as ndi
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from skimage.segmentation import watershed
from face_trace import cut_split

PPM, HA, HB = 80, 2.9, 2.3
TCORE, TOUT, SIG_W = 0.05, 0.20, 0.10
MARG = float(os.environ.get("GW2_MARG", "0.03")); DOFF = float(os.environ.get("GW2_DOFF", "0.03"))
LASHD = float(os.environ.get("GW2_LASHD", "0.10"))
PROBE = "--probe" in sys.argv
z = dict(np.load(sys.argv[1])); OUT = sys.argv[2]
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
per = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
akeys = [k for k in ("parent", "s4frame") if k in z]
FRJ = json.load(open(H0 / "work/frames.json")); h = v8.heads()["groom"]
R = np.asarray(h["right"]); U = np.asarray(h["up"]); N = np.asarray(h["normal"])
rep = {}


def fit_sphere(P):
    A = np.c_[2 * P, np.ones(len(P))]; b = (P * P).sum(1)
    x, *_ = np.linalg.lstsq(A, b, rcond=None); c = x[:3]; return c, float(np.sqrt(max(x[3] + c @ c, 1e-9)))


def smooth_mask(M, sig_mm):
    cn, _ = cv2.findContours(M.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    out = np.zeros(M.shape, np.uint8)
    for c in cn:
        if len(c) < 8:
            continue
        c = c[:, 0, :].astype(float)
        cs = np.stack([ndi.gaussian_filter1d(c[:, i], sig_mm * PPM, mode="wrap") for i in range(2)], 1)
        cv2.fillPoly(out, [np.round(cs * 8).astype(np.int32)], 1, shift=3)
    return out.astype(bool)


for side in ("eye_l_3d", "eye_r_3d"):
    e = np.asarray(FRJ["groom"][side], float)
    c = V[F].mean(1); ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    GL = z["s4frame"].astype(bool) if "s4frame" in z else np.zeros(len(F), bool)
    zone = (per == 0) & (np.linalg.norm(c - e, axis=1) < 2.9) & ~GL
    W = zone & (L == v8.WHITE)
    # 1. sphere (as s4b)
    q = c - e; a_, b_ = q @ R, q @ U
    P = c[W & (np.abs(a_) < 2.0) & (np.abs(b_) < 0.5)]
    for it in range(4):
        ctr, rad = fit_sphere(P); d = np.abs(np.linalg.norm(P - ctr, axis=1) - rad)
        P = P[d < max(np.percentile(d, 80), 0.02)]
    for it in range(2):
        dd = np.linalg.norm(c - ctr, axis=1) - rad
        on = W & (np.abs(dd) < 0.06) & (np.linalg.norm(c - e, axis=1) < 2.0)
        ctr, rad = fit_sphere(c[on])
    # 2. front image through the frame
    near = (np.linalg.norm(c - e, axis=1) < 6.5) & (per == 0) & ~GL
    sub = np.flatnonzero(near); tm = trimesh.Trimesh(V, F[sub], process=False)
    W_, H_ = int(2 * HA * PPM), int(2 * HB * PPM)
    aa = (np.arange(W_) + 0.5) / PPM - HA; bb = HB - (np.arange(H_) + 0.5) / PPM; A, B = np.meshgrid(aa, bb)
    org = e + A.ravel()[:, None] * R + B.ravel()[:, None] * U + N * 6
    loc, ri, ti = tm.ray.intersects_location(org, np.tile(-N, (len(org), 1)), multiple_hits=False)
    Hm = np.full(len(org), np.nan); Hm[ri] = (loc - e) @ N
    P3 = np.full((len(org), 3), np.nan); P3[ri] = loc
    Fid = np.full(len(org), -1); Fid[ri] = sub[ti]
    Hm = Hm.reshape(H_, W_); Fid = Fid.reshape(H_, W_); P3 = P3.reshape(H_, W_, 3)
    ok = Fid >= 0; fidc = np.maximum(Fid, 0); Lim = np.where(ok, L[fidc], -1)
    dist = np.where(ok, np.linalg.norm(np.nan_to_num(P3) - ctr, axis=2) - rad, np.nan)
    ci, cj = int(HB * PPM), int(HA * PPM)
    # 3. opening = crease watershed between the ball core and the lids (s4_eyes O_ws)
    Hf0 = np.where(ok, Hm, np.nanmin(Hm)); cr0 = ndi.laplace(ndi.gaussian_filter(Hf0, 0.04 * PPM))
    core = ok & (np.abs(np.nan_to_num(dist, nan=9)) < TCORE)
    lb, _ = ndi.label(core); core = (lb == lb[ci, cj]) if lb[ci, cj] else core
    core = ndi.binary_erosion(core, iterations=int(0.05 * PPM))
    outm = ~ok | (np.nan_to_num(dist, nan=9) > TOUT) | (np.nan_to_num(dist, nan=-9) < -TOUT)
    mk0 = np.zeros(Hm.shape, np.int32); mk0[outm] = 1; mk0[core & ~outm] = 2
    O = watershed(cr0, mk0) == 2
    O = ndi.binary_fill_holes(ndi.binary_opening(O, iterations=2))
    lb, k = ndi.label(O); O = lb == 1 + int(np.argmax(ndi.sum(O, lb, range(1, k + 1)))) if k else O
    O = smooth_mask(O, SIG_W) & ok
    sdO = (ndi.distance_transform_edt(~O) - ndi.distance_transform_edt(O)) / PPM     # + outside
    white_img = ok & (Lim == v8.WHITE)
    r_ = dict(r=round(rad, 3), opening_mm2=round(O.sum() / PPM ** 2, 3), white_front_mm2=round(white_img.sum() / PPM ** 2, 3),
              white_front_outside_mm2=round((white_img & ~O).sum() / PPM ** 2, 3))
    # probe image
    im = cv2.cvtColor(np.clip((np.nan_to_num(Hm, nan=np.nanmin(Hm)) - np.nanmin(Hm)) / max(np.nanmax(Hm) - np.nanmin(Hm), 1e-9) * 255, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
    for mk_, col in ((white_img, (0, 0, 255)), (O, (255, 255, 0)), (ok & (Lim == v8.BLACK), (255, 0, 255))):
        cn2, _ = cv2.findContours(mk_.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); cv2.drawContours(im, cn2, -1, col, 1)
    cv2.imwrite(str(H0 / f"renders/s4probe/gw2_{side}.png"), im)
    # 4. vertex field: signed distance to the opening at the front projection
    vs = np.unique(F[W]); qv = V[vs] - e
    pi_, pj_ = (HB - qv @ U) * PPM - 0.5, (qv @ R + HA) * PPM - 0.5
    fv = map_coordinates(sdO, [pi_, pj_], order=1, mode="nearest") - MARG
    blk = (per == 0) & (L == v8.BLACK) & ~GL & (np.linalg.norm(c - e, axis=1) < 3.5)
    dl, _ = cKDTree(c[blk]).query(V[vs], distance_upper_bound=LASHD + 0.01, workers=-1)
    dv = np.linalg.norm(V[vs] - ctr, axis=1) - rad
    keep = (dl < LASHD) | (dv < DOFF)            # near the lash, or still on the ball: never skin
    fv = np.where(keep, np.minimum(fv, -0.01), fv)
    s = np.full(len(V), np.nan); s[vs] = -fv      # cut_split: s < 0 side = new skin
    s[np.unique(F[~W])] = np.nan
    if PROBE:
        sfc = np.where(np.isfinite(s[F]).all(1), s[F].mean(1), 1.0)
        r_["would_skin_mm2"] = round(float(ar[W & (sfc < 0)].sum()), 4); rep[side] = r_; print(side, r_, flush=True); continue
    extra = [L, per, prot] + [z[kk].astype(np.int64) for kk in akeys]
    V, F, outa, ncut = cut_split(V, F, s, extra)
    L, per, prot = outa[0], outa[1].astype(np.int64), outa[2].astype(bool)
    for kk, arr in zip(akeys, outa[3:]):
        z[kk] = arr
    s = np.concatenate([s, np.zeros(len(V) - len(s))])
    sfc = np.where(np.isfinite(s[F]).all(1), s[F].mean(1), 1.0)
    c = V[F].mean(1); ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    GL = z["s4frame"].astype(bool) if "s4frame" in z else np.zeros(len(F), bool)
    m = (per == 0) & (L == v8.WHITE) & (np.linalg.norm(c - e, axis=1) < 2.9) & ~GL & (sfc < 0)
    L[m] = v8.SKIN
    r_.update(cut=int(ncut), to_skin_mm2=round(float(ar[m].sum()), 4)); rep[side] = r_; print(side, r_, flush=True)
if not PROBE:
    z.update(v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), person=per.astype(np.int8), protect=prot)
    np.savez(OUT, **z)
json.dump(rep, open(H0 / "work/s4d_gwings2.json", "w"), indent=1)
