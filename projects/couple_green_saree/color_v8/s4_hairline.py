"""color_v8 s4 hairline (stage 4, owner "Haier exges"; PROVEN C5: hair edge = min-cut on the crease, then csmooth).
Per window (a 3D point on the hair|skin edge, from the qa_az / clay_check spots of stage 3), a height map along the
local surface normal (embree rays, PPM px/mm):
  band   = pixels within BAND mm of the current hair|skin edge (hair = black, not protected: brows / lashes are protect);
  markers= hair outside the band (2), skin outside the band (1);
  edge   = watershed of the CREASE map (Laplacian of the smoothed height: the concave corner where the clay hair mass
           meets the skin) between the markers = the clay hair boundary;
  line   = that boundary smoothed along its arc length (Gaussian SIG mm, C5 csmooth range 0.35-0.5);
  cut    = conforming cut at the zero level of its signed distance, on vertices visible in the map, inside the band and
           at least EDGE mm from the map border (no change near the window edge).  Only skin <-> black of this person.
usage: s4_hairline.py in.npz out.npz   -> work/s4_hairline.json, renders/s4probe/hl_<name>.png"""
import sys, json, os
from pathlib import Path
H0 = Path(__file__).resolve().parent
sys.path.insert(0, str(H0))
import numpy as np, v8, cv2, trimesh
from scipy import ndimage as ndi
from scipy.ndimage import map_coordinates
from skimage.segmentation import watershed
from face_trace import cut_split

PPM, HALF, BAND, SIG, VIS, EDGE = 50, 2.6, float(os.environ.get("S4H_BAND", "0.30")), float(os.environ.get("S4H_SIG", "0.40")), 0.08, 0.5
# name: (who, point) -- stage-3 qa_az spots on the hair edge (clay / roughness / sawtooth)
WIN = {
    "bride_rtemple": ("bride", (23.5, -1.7, 176.9)), "bride_rtemple2": ("bride", (22.7, -3.2, 179.1)),
    "bride_top": ("bride", (16.1, -4.2, 182.9)),
    "groom_fringe": ("groom", (-8.723, -15.562, 189.533)),   # 4b: the 2 notches at his fused strand tips (hair_edge)
    "groom_lsideburn": ("groom", (-14.5, -12.0, 185.3)), "groom_lside2": ("groom", (-15.6, -10.2, 186.4)),
}
# 4d: extra windows from a JSON file {name: [who, [x, y, z]]} (S4H_WINS) and a frozen band round his frame (S4H_FRAMEBAND
# mm, default 0 = as before): pixels / vertices within that distance of a frame vertex are never changed and carry no marker
# (the 4b temple windows notched at the frame holes because they included them).
if os.environ.get("S4H_WINS"):
    WIN.update({k: (w, tuple(pt)) for k, (w, pt) in json.load(open(os.environ["S4H_WINS"])).items()})
FRB = float(os.environ.get("S4H_FRAMEBAND", "0"))
ONLY = os.environ.get("S4H_ONLY", "").split(",") if os.environ.get("S4H_ONLY") else list(WIN)
z = dict(np.load(sys.argv[1])); OUT = sys.argv[2]
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
per = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
akeys = [k for k in ("parent", "s4frame") if k in z]
rep = {}


def norm8(x):
    x = np.nan_to_num(x, nan=np.nanmin(x)); return ((x - x.min()) / max(x.max() - x.min(), 1e-9) * 255).astype(np.uint8)


for name in ONLY:
    who, p = WIN[name]; p = np.asarray(p, float); pid = 0 if who == "groom" else 1
    GL = z["s4frame"].astype(bool) if "s4frame" in z else np.zeros(len(F), bool)
    c = V[F].mean(1)
    nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    loc0 = (np.linalg.norm(c - p, axis=1) < 1.2) & (per == pid)
    n = nrm[loc0].sum(0); n /= np.linalg.norm(n)
    ea = np.cross(n, [0, 0, 1.0]); ea /= np.linalg.norm(ea); eb = np.cross(n, ea)
    near = (np.linalg.norm(c - p, axis=1) < HALF * 2.2) & (per == pid) & ~GL
    sub = np.flatnonzero(near)
    tm = trimesh.Trimesh(V, F[sub], process=False)
    Wn = int(2 * HALF * PPM)
    aa = (np.arange(Wn) + 0.5) / PPM - HALF; A, B = np.meshgrid(aa, -aa)
    org = p + A.ravel()[:, None] * ea + B.ravel()[:, None] * eb + n * 4
    loc, ri, ti = tm.ray.intersects_location(org, np.tile(-n, (len(org), 1)), multiple_hits=False)
    Hm = np.full(len(org), np.nan); Hm[ri] = (loc - p) @ n
    Fid = np.full(len(org), -1); Fid[ri] = sub[ti]
    Hm = Hm.reshape(Wn, Wn); Fid = Fid.reshape(Wn, Wn)
    # rays through the holes his frame leaves (frame faces are not in the ray mesh) hit far surfaces: drop them
    ok = (Fid >= 0) & (np.nan_to_num(Hm, nan=-99) > -1.2)
    Fid = np.where(ok, Fid, -1); Hm = np.where(ok, Hm, np.nan); fc = np.maximum(Fid, 0)
    Lim = np.where(ok, L[fc], -1)
    hair = ok & (Lim == v8.BLACK) & ~prot[fc]
    skin = ok & (Lim == v8.SKIN)
    other = ok & ~hair & ~skin
    fz = np.zeros(Hm.shape, bool); fzv = None
    if FRB > 0 and (GL & (per == pid)).any():
        from scipy.spatial import cKDTree
        kt = cKDTree(V[np.unique(F[GL & (per == pid)])])
        hp = p + A.ravel()[:, None] * ea + B.ravel()[:, None] * eb + np.nan_to_num(Hm.ravel(), nan=-99)[:, None] * n
        dfr, _ = kt.query(hp, distance_upper_bound=FRB + 0.01, workers=-1)
        fz = ok & (dfr.reshape(Hm.shape) < FRB)
        fzv = kt
        hair &= ~fz; skin &= ~fz
    dH = ndi.distance_transform_edt(~hair) / PPM; dS = ndi.distance_transform_edt(hair) / PPM
    band = ok & (np.where(hair, dS, dH) < BAND) & ~ndi.binary_dilation(other & ~fz, iterations=int(0.2 * PPM)) & ~fz
    Hf = np.where(ok, Hm, np.nanmin(Hm)); cr = ndi.laplace(ndi.gaussian_filter(Hf, 0.06 * PPM))
    mk = np.zeros(Hm.shape, np.int32); mk[skin & ~band] = 1; mk[hair & ~band] = 2; mk[other & ~fz] = 1
    Wh = watershed(cr, mk) == 2
    if os.environ.get("S4H_NOCREASE") == "1":     # 4d: csmooth only (no min-cut): smooth the CURRENT edge
        Wh = hair | (fz & (Lim == v8.BLACK))
    # smoothed line (csmooth in 2D): blur-threshold of the min-cut mask (Gaussian SIG/2 mm), keeps the topology
    Sm = ndi.gaussian_filter(Wh.astype(np.float32), SIG / 2 * PPM) > 0.5
    Sm = np.where(band, Sm, hair | (fz & (Lim == v8.BLACK)))            # change only inside the band
    sd = (ndi.distance_transform_edt(~Sm) - ndi.distance_transform_edt(Sm)) / PPM
    inner = np.zeros(Hm.shape, bool); e_ = int(EDGE * PPM); inner[e_:-e_, e_:-e_] = True
    zone = band & inner
    # per-vertex field
    vs = np.unique(F[near]); q = V[vs] - p
    qa, qb, qh = q @ ea, q @ eb, q @ n
    pi_, pj_ = (-qb + HALF) * PPM - 0.5, (qa + HALF) * PPM - 0.5
    ins = (pi_ > 1) & (pi_ < Wn - 2) & (pj_ > 1) & (pj_ < Wn - 2)
    hv = map_coordinates(np.nan_to_num(Hm, nan=-99), [pi_, pj_], order=1, mode="nearest")
    zv = map_coordinates(zone.astype(np.float32), [pi_, pj_], order=0, mode="nearest") > 0.5
    vis = ins & (np.abs(qh - hv) < VIS) & zv
    s = np.full(len(V), np.nan)
    s[vs[vis]] = map_coordinates(sd, [pi_[vis], pj_[vis]], order=1, mode="nearest")
    # only vertices of skin/black, unprotected faces
    bad = np.unique(F[~np.isin(L, [v8.SKIN, v8.BLACK]) | prot | GL])
    s[bad] = np.nan
    if fzv is not None:
        dv_, _ = fzv.query(V[vs], distance_upper_bound=FRB + 0.01, workers=-1); s[vs[dv_ < FRB]] = np.nan
    extra = [L, per, prot] + [z[k].astype(np.int64) for k in akeys]
    V, F, outa, ncut = cut_split(V, F, s, extra)
    L, per, prot = outa[0], outa[1].astype(np.int64), outa[2].astype(bool)
    for kk, arr in zip(akeys, outa[3:]):
        z[kk] = arr
    s = np.concatenate([s, np.zeros(len(V) - len(s))])
    sf = np.where(np.isfinite(s[F]).all(1), s[F].mean(1), np.nan)
    ch = np.isfinite(sf) & np.isin(L, [v8.SKIN, v8.BLACK]) & ~prot & (per == pid)
    newL = L.copy(); newL[ch & (sf < 0)] = v8.BLACK; newL[ch & (sf >= 0)] = v8.SKIN
    ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    rep[name] = dict(to_black_mm2=round(float(ar[(newL == v8.BLACK) & (L == v8.SKIN)].sum()), 4),
                     to_skin_mm2=round(float(ar[(newL == v8.SKIN) & (L == v8.BLACK)].sum()), 4), cut=int(ncut))
    L = newL
    print(name, rep[name], flush=True)
    tl = []
    for img in (Hm, np.clip(cr, -0.02, 0.05)):
        im = cv2.cvtColor(norm8(img), cv2.COLOR_GRAY2BGR)
        for mk_, col in ((hair, (0, 0, 255)), (Sm, (255, 255, 0)), (band, (0, 160, 0)), (fz, (255, 0, 255))):
            cn2, _ = cv2.findContours(mk_.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
            cv2.drawContours(im, cn2, -1, col, 1)
        tl.append(im)
    cv2.imwrite(str(H0 / f"renders/s4probe/hl_{name}.png"), np.hstack(tl))
z.update(v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), person=per.astype(np.int8), protect=prot)
np.savez(OUT, **z)
json.dump(rep, open(H0 / os.environ.get("S4H_REP", "work/s4_hairline.json"), "w"), indent=1)
