"""r1e E2: groom eyes re-designed on the SCULPTED openings (BRIEF fault 1; RULES 4.10, PROVEN C3).
 Measured on the grey sculpt in his face frame, frame hidden, 120 px/mm (work/p8.png):
   left eye  (a<0): outer corner (-5.78,-0.62), inner (-2.45,-0.45), upper lid margin apex b +0.09, lower lid b -0.95
   right eye (a>0): inner corner (2.32,-0.38), outer (5.82,-0.22), upper apex b +0.33, lower b -0.80
 r1d used face_trace's texture-traced whites: a 3.83 x 1.50 almond that reached ~0.3 mm past the left outer corner and
 ~0.35 mm above the upper lid margin (onto the serrated lid), so the irises sat off the sculpted centres and the lash
 followed the serrated lid.
 Design = ONE almond shape (mean width, upper/lower lid heights of the two eyes), mirrored, each placed on its own
 sculpted corners (the chord follows the measured corners); iris r = 0.58 x opening height (opening < 1.8 mm), centred
 in each almond (same gaze: straight, white on both sides), clipped by the lids; upper lash = band of constant width
 LASH mm outside the upper lid curve, ends cut square (perpendicular to the curve), nothing black on the lower lid;
 lash meets the rim (skin gap < LASH_GAP face-on WITH the frame -> lash, as r1d).
 Reset first: every non-frame, non-brow black/white face in each eye zone -> skin.
usage: e2_eyes.py in.npz frame.npy out.npz   (writes out_prot.npy, out_frame.npy, out.npz.json, out_design.png)"""
import sys, os, json, time
import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1e, hmap  # noqa
sys.path.insert(0, str(r1e.r1d.ROOT / "scripts"))
from face_trace import cut_split  # noqa
SK, BK, WH = 0, 1, 2
PPM, HALF, AB = 80, 7.5, (0.0, -0.3)
LASH = float(os.environ.get("LASH", 0.42)); LASH_T0 = float(os.environ.get("LASH_T0", 0.12))
LASH_GAP = float(os.environ.get("LASH_GAP", 0.28)); DEPTH = float(os.environ.get("DEPTH", 0.35))
IRIS_K = float(os.environ.get("IRIS_K", 0.58)); BLUR = 0.03
EYES = {"l": dict(inner=(-2.45, -0.45), outer=(-5.78, -0.62), up=0.09, lo=-0.95),
        "r": dict(inner=(2.32, -0.38), outer=(5.82, -0.22), up=0.33, lo=-0.80)}


def sdf(m):
    return (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / PPM


def prof(t):
    return np.clip(4 * t * (1 - t), 0, 1) ** 0.85


t0 = time.time(); info = {}
z = r1e.load(sys.argv[1], "groom"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
cap = z["cap"].astype(bool); src = z["src"].astype(np.int64); frame = np.load(sys.argv[2]).astype(bool)
o, eu, ev, en, _ = r1e.frame("groom")


def abh(P):
    q = P - o
    return q @ eu, q @ ev, q @ en


par = {}
for s, e in EYES.items():
    (ai, bi), (ao, bo) = e["inner"], e["outer"]
    chord_mid = 0.5 * (bi + bo)
    par[s] = dict(W=abs(ao - ai), Hu=e["up"] - chord_mid, Hl=chord_mid - e["lo"])
Wm = float(np.mean([p["W"] for p in par.values()])); Hu = float(np.mean([p["Hu"] for p in par.values()]))
Hl = float(np.mean([p["Hl"] for p in par.values()]))
OH = Hu + Hl; R_IRIS = IRIS_K * OH if OH < 1.8 else 0.8 * OH
info["shape"] = {"width_mm": round(Wm, 3), "upper_mm": round(Hu, 3), "lower_mm": round(Hl, 3), "open_h_mm": round(OH, 3),
                 "iris_r_mm": round(R_IRIS, 3), "lash_mm": LASH,
                 "per_eye": {k: {kk: round(v, 3) for kk, v in p.items()} for k, p in par.items()}}

g = hmap.grid(V, F, ~frame & ~cap, o, eu, ev, en, ab=AB, half=HALF, ppm=PPM)
Wp = g["W"]; jj, ii = np.meshgrid(np.arange(Wp), np.arange(Wp)); ok = g["fid"] >= 0
Aa = np.c_[jj[ok], ii[ok], np.ones(ok.sum())]
ca = np.linalg.lstsq(Aa, g["a"][ok], rcond=None)[0]; cb = np.linalg.lstsq(Aa, g["b"][ok], rcond=None)[0]
A2 = ca[0] * jj + ca[1] * ii + ca[2]; B2 = cb[0] * jj + cb[1] * ii + cb[2]
pts = np.c_[A2.ravel(), B2.ravel()]

design = {}
for s, e in EYES.items():
    (ai, bi), (ao, bo) = e["inner"], e["outer"]
    amid = 0.5 * (ai + ao); sg = np.sign(ao - ai)
    a_in, a_out = amid - sg * Wm / 2, amid + sg * Wm / 2
    chordf = lambda a_: bi + (bo - bi) * ((a_ - ai) / (ao - ai))  # noqa
    t = (A2 - a_in) / (a_out - a_in)
    up = chordf(A2) + Hu * prof(t); lo = chordf(A2) - Hl * prof(t)
    alm = (t > 0) & (t < 1) & (B2 < up) & (B2 > lo)
    ic = (float(amid), float(chordf(amid) + 0.5 * (Hu - Hl)))
    iris = (np.hypot(A2 - ic[0], B2 - ic[1]) < R_IRIS) & alm
    white = alm & ~iris
    tt = np.linspace(LASH_T0, 1.0, 600); ac_ = a_in + tt * (a_out - a_in)
    curve = np.c_[ac_, chordf(ac_) + Hu * prof(tt)]
    d, k = cKDTree(curve).query(pts); d = d.reshape(A2.shape); k = k.reshape(A2.shape)
    tan = np.gradient(curve, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True)
    along = (A2 - curve[k, 0]) * tan[k, 0] + (B2 - curve[k, 1]) * tan[k, 1]
    endcut = ((k == 0) & (along < 0)) | ((k == len(tt) - 1) & (along > 0))
    lash = (d <= LASH) & (B2 >= up - 0.01) & ~alm & ~endcut
    zone = (np.abs(A2 - amid) < Wm / 2 + 0.9) & (B2 > ic[1] - Hl - 0.9) & (B2 < ic[1] + Hu + 1.0)
    design[s] = dict(alm=alm, iris=iris, white=white, lash=lash, ic=ic, zone=zone)
    r_ = int(np.argmin(np.abs(B2[:, int(np.argmin(np.abs(A2[0] - ic[0])))] - ic[1])))
    wr = white[r_]; rowA = A2[r_]
    info.setdefault("eyes", {})[s] = {"iris_centre_ab": [round(ic[0], 3), round(ic[1], 3)],
                                      "almond_a": [round(min(a_in, a_out), 3), round(max(a_in, a_out), 3)],
                                      "white_mm2": round(float(white.sum()) / PPM ** 2, 3),
                                      "iris_mm2": round(float(iris.sum()) / PPM ** 2, 3),
                                      "lash_mm2": round(float(lash.sum()) / PPM ** 2, 3),
                                      "white_each_side_mm": [round(float(wr[rowA < ic[0]].sum()) / PPM, 3),
                                                             round(float(wr[rowA > ic[0]].sum()) / PPM, 3)]}
# lash meets the rim (face-on WITH the frame), as r1d g2
gF = hmap.grid(V, F, ~cap, o, eu, ev, en, ab=AB, half=HALF, ppm=PPM)
frmV = (gF["fid"] >= 0) & frame[np.clip(gF["fid"], 0, None)]
yy_, xx_ = np.mgrid[-12:13, -12:13]
for s, d_ in design.items():
    lash = d_["lash"]; both = lash | frmV
    rr = LASH_GAP * PPM / 2
    clo = ndi.binary_closing(both, structure=(xx_ ** 2 + yy_ ** 2) <= rr * rr) & ~both
    la = A2[lash]
    gap = clo & (A2 >= la.min() - 0.05) & (A2 <= la.max() + 0.05) & (B2 > B2[lash].min()) & ~d_["alm"]
    lbg, ng = ndi.label(gap)
    if ng:
        tl = np.unique(lbg[ndi.binary_dilation(lash, iterations=2) & gap]); tl = tl[tl > 0]; gap = np.isin(lbg, tl)
    d_["lash2"] = lash | gap
    info["eyes"][s]["lash_to_rim_mm2"] = round(float(gap.sum()) / PPM ** 2, 3)
im = np.full(A2.shape + (3,), 222, np.uint8)
im[frmV] = [40, 40, 200]
for s, d_ in design.items():
    im[d_["white"]] = 250; im[d_["lash2"]] = 90; im[d_["iris"] | d_["lash"]] = 20
Image.fromarray(im).save(sys.argv[3].replace(".npz", "_design.png"))

# ---- reset: non-frame non-brow black/white faces in the eye zones -> skin ----
c = V[F].mean(1); ac, bc, hc = abh(c); A0 = r1e.areas(V, F)
win = (np.abs(ac) < 8.5) & (bc > -2.5) & (bc < 4.8) & (hc > -6) & ~frame & ~cap
idx = np.flatnonzero(win & np.isin(L, [BK, WH])); sub = F[idx]
M = coo_matrix((np.ones(3 * len(idx)), (np.tile(np.arange(len(idx)), 3), np.r_[sub[:, 0], sub[:, 1], sub[:, 2]])),
               shape=(len(idx), len(V))).tocsr()
nc_, comp = connected_components(M @ M.T, directed=False)
bmax = np.full(nc_, -99.); np.maximum.at(bmax, comp, bc[idx])
bmin = np.full(nc_, 99.); np.minimum.at(bmin, comp, bc[idx])
carea = np.bincount(comp, A0[idx], nc_)
brow_c = bmin > 0.85
zz = np.zeros(len(F), bool)
for s, d_ in design.items():
    zz |= hmap.sample(d_["zone"].astype(float), g, c, 0.0) > 0.5
reset = np.zeros(len(F), bool); reset[idx[~brow_c[comp]]] = True; reset &= zz
info["reset_to_skin_mm2"] = round(float(A0[reset].sum()), 3)
info["components"] = [{"bmin": round(float(bmin[i]), 2), "bmax": round(float(bmax[i]), 2), "mm2": round(float(carea[i]), 2),
                       "brow": bool(brow_c[i])} for i in np.argsort(-carea)[:10]]
L0 = L.copy(); L[reset] = SK

# ---- conforming cuts along the design (vertex SDF, face-on visible within each eye zone) ----
for s, d_ in design.items():
    d_["S_E"] = ndi.gaussian_filter(sdf(d_["alm"] | d_["lash2"]), BLUR * PPM)
    d_["S_W"] = ndi.gaussian_filter(sdf(d_["white"]), BLUR * PPM)
prot = np.zeros(len(F), bool)
arrs = [L, cap, src, frame, prot, L0]
for s, d_ in design.items():
    for nm in ("S_E", "S_W"):
        aV, bV, hV = abh(V)
        L_, cap_, src_, frame_, prot_, _ = arrs
        vz = hmap.sample(d_["zone"].astype(float), g, V, 0.0) > 0.5
        vbad = np.zeros(len(V), bool); vbad[F[frame_ | cap_].ravel()] = True
        hm = hmap.sample(np.where(np.isfinite(g["h"]), g["h"], -99), g, V, -99)
        vm = np.flatnonzero(vz & ~vbad & (hV > hm - DEPTH))
        sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(d_[nm], g, V[vm], 9.0)
        V, F, arrs, ncut = cut_split(V, F, sv, arrs, tmin=0.06)
        info.setdefault("cuts", {})[f"{s}_{nm}"] = int(ncut)
L, cap, src, frame, prot, L0 = arrs
c = V[F].mean(1); ac, bc, hc = abh(c); A1 = r1e.areas(V, F)
hm = hmap.sample(np.where(np.isfinite(g["h"]), g["h"], -99), g, c, -99)
vis = ~frame & ~cap & (hc > hm - DEPTH)
for s, d_ in design.items():
    zf = vis & (hmap.sample(d_["zone"].astype(float), g, c, 0.0) > 0.5) & np.isin(L, [SK, BK, WH])
    sE = hmap.sample(d_["S_E"], g, c, 9.0); sW = hmap.sample(d_["S_W"], g, c, 9.0)
    lab = np.where(sW < 0, WH, BK)
    m = zf & (sE < 0)
    L[m] = lab[m]; prot[m] = True
chg = L != L0
info["changed_mm2"] = {f"{x}->{y}": round(float(A1[chg & (L0 == x) & (L == y)].sum()), 3)
                       for x in range(6) for y in range(6) if x != y and (chg & (L0 == x) & (L == y)).any()}
info["faces"] = len(F); info["seconds"] = round(time.time() - t0, 1)
z.update({"V": V, "f": F.astype(np.int32), "l": L.astype(np.int16), "cap": cap, "src": src})
r1e.save(sys.argv[3], z, "groom")
np.save(sys.argv[3].replace(".npz", "_prot.npy"), prot); np.save(sys.argv[3].replace(".npz", "_frame.npy"), frame)
json.dump(info, open(sys.argv[3] + ".json", "w"), indent=1); print(json.dumps(info, indent=1))
