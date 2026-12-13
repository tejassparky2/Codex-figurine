"""krishna color_r1 s4 (copy of seated_sweatshirt_mala/color_r1/s4_face.py; BINDI -> TILAK, 6 labels): the designed face (PROVEN C1/C3/C4/C5/C8), all in the head frame of intake/measure.json, every
feature cut into the mesh along its designed outline (face_trace.cut_split: conforming, watertight).
EYES (semi-real, RULES 4.10, C3; e2_eyes.py method): openings traced on the SCULPT (tools/eyefit.py: eyeball sphere,
  surface within 0.1 mm of it); ONE almond = mean of both traced openings, mirrored (inner -> outer), lid curves fitted
  t(1-t)(c0 + c1 t + c2 t^2); each eye placed on its own traced corners; iris r = 0.58 x opening (opening < 1.8 mm),
  centred along the chord (same gaze both eyes = the head's direction), resting on the lower lid, top clipped by the
  upper lid; upper lash = constant-width band LASH mm on the upper lid margin, t 0.12..1 (square ends); no catchlight,
  nothing on the lower lid.
BROWS (C5, natural): texture brow (brown) OR sculpted strand relief, closed into one solid pad per side, outline
  smoothed (signed distance blur), thin tails >= 0.42 mm kept (opening r 0.21 mm), walls included (DEPTH).
MOUSTACHE: texture moustache OR sculpted strand relief above the upper lip (lips excluded by colour), closed across the
  philtrum as in the art (continuous), outline smoothed.
BINDI (C8): flat red disc, centre and radius from the art (tools/bindi_pos.py), round on the forehead's tangent plane.
in : work/cs.npz (+ base rgb via parent)      out: work/face.npz (v, f, l, parent), work/face_protect.npy, work/s4.json,
     renders/internal_design_*.png
usage: s4_face.py [--design-only]"""
import sys, os, json, time
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, job
sys.path.insert(0, str(job.H / "tools"))
import hmap, eyefit, relief as RL
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage.color import rgb2lab
from PIL import Image
from face_trace import cut_split

SK, BK, WH, RD = job.SKIN, job.BLACK, job.WHITE, job.GOLD
LASH = float(os.environ.get("LASH", 0.42)); LASH_T0 = float(os.environ.get("LASH_T0", 0.12))
IRIS_K = float(os.environ.get("IRIS_K", 0.58)); EYE_DEPTH = 0.35
BROW_PPM = 40; MOU_PPM = 50; PAD_DEPTH = 0.9
t0 = time.time(); info = {}
z = job.load("cs.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
parent = z["parent"].astype(np.int64)
base = job.load("base.npz"); rgb0 = base["rgb"]; rgb = rgb0[parent]
h = job.head(); o, eu, ev, en = h["origin"], h["right"], h["up"], h["normal"]


def abh(P):
    q = P - o
    return q @ eu, q @ ev, q @ en


def sdf(m, ppm):
    return (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / ppm


def disk(r_px):
    r = int(np.ceil(r_px)); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    return xx ** 2 + yy ** 2 <= r_px ** 2


designs = []          # (name, g, S_outer image, S_inner image or None, zone image, depth, labels (outside-inner, inner))

# ------------------------------------------------------------------ EYES ------------------------------------------
ef = eyefit.fit(V, F, rgb)
prof = {}
for e in ("eye_l", "eye_r"):
    r = ef[e]; m = r["mask"]; g = r["g"]; A2, B2 = g["a"], g["b"]
    cols = np.flatnonzero(m.any(0))
    acol = np.array([A2[np.flatnonzero(m[:, j])[0], j] for j in cols])
    top = np.array([B2[np.flatnonzero(m[:, j]), j].max() for j in cols])
    bot = np.array([B2[np.flatnonzero(m[:, j]), j].min() for j in cols])
    k3 = 3
    pL = np.array([acol[:k3].mean(), 0.5 * (top[:k3] + bot[:k3]).mean()])
    pR = np.array([acol[-k3:].mean(), 0.5 * (top[-k3:] + bot[-k3:]).mean()])
    inner, outer = (pR, pL) if r["iris_ab"][0] < 0 else (pL, pR)       # inner corner = the side towards the nose
    tt = np.linspace(0, 1, 201)
    ta = (acol - inner[0]) / (outer[0] - inner[0])
    chord = inner[1] + (outer[1] - inner[1]) * ta
    o_ = np.argsort(ta)
    up = np.interp(tt, ta[o_], (top - chord)[o_]); lo = np.interp(tt, ta[o_], (chord - bot)[o_])
    prof[e] = {"inner": inner, "outer": outer, "up": up, "lo": lo, "W": float(abs(outer[0] - inner[0]))}
tt = np.linspace(0, 1, 201)
Wm = float(np.mean([p["W"] for p in prof.values()]))
UPm = np.mean([p["up"] for p in prof.values()], 0); LOm = np.mean([p["lo"] for p in prof.values()], 0)


def fit_lid(y):
    B = np.c_[tt * (1 - tt), tt ** 2 * (1 - tt), tt ** 3 * (1 - tt)]
    cc = np.linalg.lstsq(B, y, rcond=None)[0]
    return lambda t: np.c_[t * (1 - t), t ** 2 * (1 - t), t ** 3 * (1 - t)] @ cc


fu, fl = fit_lid(np.maximum(UPm, 0)), fit_lid(np.maximum(LOm, 0))
OH = float(fu(np.array([0.5]))[0] + fl(np.array([0.5]))[0])
R_IRIS = IRIS_K * OH if OH < 1.8 else 0.8 * OH
info["eyes"] = {"traced": {e: {"width": round(p["W"], 3), "open_max": round(float((p["up"] + p["lo"]).max()), 3),
                               "inner": np.round(p["inner"], 3).tolist(), "outer": np.round(p["outer"], 3).tolist()}
                           for e, p in prof.items()},
                "almond_width": round(Wm, 3), "opening_at_iris": round(OH, 3), "iris_r": round(R_IRIS, 3), "lash": LASH,
                "sphere": {e: {"r": round(ef[e]["radius"], 3), "rms": round(ef[e]["rms"], 4)} for e in ef}}
eye_imgs = {}
for e, p in prof.items():
    g = ef[e]["g"]; A2, B2 = g["a"], g["b"]; PPM = g["ppm"]
    inner, outer = p["inner"], p["outer"]
    amid = 0.5 * (inner[0] + outer[0]); sg = np.sign(outer[0] - inner[0])
    a_in, a_out = amid - sg * Wm / 2, amid + sg * Wm / 2
    chordf = lambda a_: inner[1] + (outer[1] - inner[1]) * ((a_ - inner[0]) / (outer[0] - inner[0]))  # noqa
    t = (A2 - a_in) / (a_out - a_in)
    tc = np.clip(t, 0, 1).ravel()
    upc = (chordf(A2).ravel() + fu(tc)).reshape(A2.shape); loc = (chordf(A2).ravel() - fl(tc)).reshape(A2.shape)
    alm = (t > 0) & (t < 1) & (B2 < upc) & (B2 > loc)
    ic = (float(amid), float(chordf(amid) - fl(np.array([0.5]))[0] + R_IRIS))
    iris = (np.hypot(A2 - ic[0], B2 - ic[1]) < R_IRIS) & alm
    white = alm & ~iris
    tl = np.linspace(LASH_T0, 1.0, 600); al = a_in + tl * (a_out - a_in)
    curve = np.c_[al, chordf(al) + fu(tl)]
    d, k = cKDTree(curve).query(np.c_[A2.ravel(), B2.ravel()]); d = d.reshape(A2.shape); k = k.reshape(A2.shape)
    tan = np.gradient(curve, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True)
    along = (A2 - curve[k, 0]) * tan[k, 0] + (B2 - curve[k, 1]) * tan[k, 1]
    endcut = ((k == 0) & (along < 0)) | ((k == len(tl) - 1) & (along > 0))
    lash = (d <= LASH) & (B2 >= upc - 0.01) & ~alm & ~endcut
    zone = ndi.binary_dilation(alm | lash, iterations=int(0.9 * PPM))
    eye_imgs[e] = (alm, iris, white, lash)
    row = white[int(np.argmin(np.abs(B2[:, 0] - ic[1])))] if False else None
    info["eyes"][e] = {"iris_centre_ab": [round(ic[0], 3), round(ic[1], 3)], "almond_a": [round(min(a_in, a_out), 3), round(max(a_in, a_out), 3)],
                       "white_mm2": round(float(white.sum()) / PPM ** 2, 3), "iris_mm2": round(float(iris.sum()) / PPM ** 2, 3),
                       "lash_mm2": round(float(lash.sum()) / PPM ** 2, 3),
                       "white_left_right_mm": [round(float(ic[0] - R_IRIS - min(a_in, a_out)), 3), round(float(max(a_in, a_out) - ic[0] - R_IRIS), 3)]}
    S_E = ndi.gaussian_filter(sdf(alm | lash, PPM), 0.03 * PPM); S_W = ndi.gaussian_filter(sdf(white, PPM), 0.03 * PPM)
    designs.append((e, g, S_E, S_W, zone, EYE_DEPTH, (BK, WH)))

# ------------------------------------------------------------------ BROWS + MOUSTACHE -----------------------------
def tex_lab(g):
    fid = g["fid"]; ok = fid >= 0
    lab = np.full(fid.shape + (3,), np.nan); lab[ok] = rgb2lab(rgb[fid[ok]][None].astype(float) / 255)[0]
    return lab


def solid(mask, ppm, close_mm, open_mm, sigma_mm, keep_sides=None):
    m = ndi.binary_closing(mask, structure=disk(close_mm * ppm), iterations=1)
    m = ndi.binary_fill_holes(m)
    m = ndi.binary_opening(m, structure=disk(open_mm * ppm))
    lb, nl = ndi.label(m)
    out = np.zeros_like(m)
    if nl:
        sizes = ndi.sum(np.ones_like(lb), lb, np.arange(1, nl + 1))
        for side in (keep_sides or [np.ones_like(m)]):
            s_ = ndi.sum(side.astype(float), lb, np.arange(1, nl + 1))
            if s_.max() > 0:
                j = int(np.argmax(np.where(s_ > 0.5 * sizes, sizes, 0))) + 1
                out |= lb == j
    S = ndi.gaussian_filter(sdf(out, ppm), sigma_mm * ppm)
    return out, S


# brows: window round both brow bands of the intake
mi = json.load(open(job.JOBD / "intake/measure.json"))["heads"]["person1"]
sc = job.s0()["scale"]
rb = RL.relief(V, F, (1.2, 4.8), 16.5, BROW_PPM, rad=1.5, ball=8.0)
g = rb["g"]; A2, B2 = g["a"], g["b"]; lab = tex_lab(g); rel = np.nan_to_num(rb["rel"], nan=0)
eye_top = max(info["eyes"]["traced"][e]["outer"][1] for e in prof) + 0.0
bz = np.zeros(A2.shape, bool)
for b in ("brow_l", "brow_r"):
    bd = mi[b]["band"]; ax = np.array(bd["axis"]); cen = np.array(bd["centre"]) * sc
    q0 = A2 - cen[0]; q1 = B2 - cen[1]; s_ = q0 * ax[0] + q1 * ax[1]; t_ = -q0 * ax[1] + q1 * ax[0]
    bz |= (s_ > bd["u0"] * sc - 0.8) & (s_ < bd["u1"] * sc + 0.8) & (np.abs(t_) < 2.6)
bz &= B2 > 1.4
dark = (lab[..., 0] < float(os.environ.get("BROW_L", 47))) & (np.nan_to_num(lab[..., 1]) < 26)
# relief strands count only next to the texture brow (r1 try 1: relief-only strands made a downward hook at the
# right brow's inner end)
near_dark = ndi.binary_dilation(dark & bz, structure=disk(0.6 * BROW_PPM))
browm = bz & (dark | ((rel > float(os.environ.get("BROW_REL", 0.18))) & near_dark))
hair_px = np.isin(L[np.clip(g["fid"], 0, None)], [BK]) & (g["fid"] >= 0)
browm &= ~ndi.binary_dilation(hair_px, iterations=int(0.3 * BROW_PPM))
sides = [A2 < 1.6, A2 >= 1.6]
brow, S_B = solid(browm, BROW_PPM, 0.45, 0.25, 0.25, sides)
brow = S_B < 0
info["brows"] = {"mm2": round(float(brow.sum()) / BROW_PPM ** 2, 2),
                 "per_side_mm2": [round(float((brow & s).sum()) / BROW_PPM ** 2, 2) for s in sides]}
designs.append(("brows", g, S_B, None, ndi.binary_dilation(brow, iterations=int(0.8 * BROW_PPM)) & bz | ndi.binary_dilation(brow, iterations=int(0.5 * BROW_PPM)), PAD_DEPTH, (BK, None)))
brow_dbg = (g, browm, brow, lab, rel)

# moustache: between the nose base and the upper lip
mo = mi["mouth"]; mL = np.array(mo["left_uv"]) * sc; mR = np.array(mo["right_uv"]) * sc
mc = 0.5 * (mL + mR)
rm = RL.relief(V, F, (mc[0], mc[1] + 1.5), 12.5, MOU_PPM, rad=1.2, ball=8.0)
g2 = rm["g"]; A3, B3 = g2["a"], g2["b"]; lab2 = tex_lab(g2); rel2 = np.nan_to_num(rm["rel"], nan=0)
# chord of the mouth corners, moustache band above it
ch = mL[1] + (mR[1] - mL[1]) * (A3 - mL[0]) / (mR[0] - mL[0])
mz = (A3 > min(mL[0], mR[0]) - 4.5) & (A3 < max(mL[0], mR[0]) + 4.5) & (B3 > ch - 4.0) & (B3 < ch + 6.5)
# lips vs skin (probe through the mouth, work/probe_lip.py): lips a* 31-38 b* 36-38, skin a* 24-27 b* 45-49,
# moustache a* 17-24 b* 33-42
lipc = (np.nan_to_num(lab2[..., 1]) > float(os.environ.get("LIP_A", 29))) & (np.nan_to_num(lab2[..., 2], nan=99) < 41.5) & (np.nan_to_num(lab2[..., 0]) > 36)
darkm = (lab2[..., 0] < float(os.environ.get("MOU_L", 48))) & (np.nan_to_num(lab2[..., 1]) < 23)
near_dm = ndi.binary_dilation(darkm & mz, structure=disk(0.8 * MOU_PPM))
moum = mz & ~lipc & (darkm | ((rel2 > float(os.environ.get("MOU_REL", 0.18))) & (np.nan_to_num(lab2[..., 0]) < 56) & near_dm))
moust, S_M = solid(moum, MOU_PPM, float(os.environ.get("MOU_CLOSE", 0.9)), 0.25, 0.2)
# lips: the largest lip-coloured part, outline smoothed; the moustache meets the upper lip's border (art: no skin
# strip between them in the middle), so gaps under 0.6 mm between moustache and lip are closed, then the lip removed
lb_, nl_ = ndi.label(ndi.binary_opening(mz & lipc, iterations=3))
lips = lb_ == (1 + int(np.argmax(ndi.sum(np.ones_like(lb_), lb_, np.arange(1, nl_ + 1))))) if nl_ else np.zeros_like(mz)
lips = ndi.binary_fill_holes(lips); S_lip = ndi.gaussian_filter(sdf(lips, MOU_PPM), 0.25 * MOU_PPM); lips = S_lip < 0
both = ndi.binary_closing((S_M < 0) | lips, structure=disk(0.6 * MOU_PPM))
moust = both & ~lips
lb_, nl_ = ndi.label(moust)
if nl_:
    moust = lb_ == (1 + int(np.argmax(ndi.sum(np.ones_like(lb_), lb_, np.arange(1, nl_ + 1)))))
S_M = np.maximum(ndi.gaussian_filter(sdf(moust, MOU_PPM), 0.3 * MOU_PPM), -S_lip)
moust = S_M < 0
info["moustache"] = {"mm2": round(float(moust.sum()) / MOU_PPM ** 2, 2)}
designs.append(("moustache", g2, S_M, None, ndi.binary_dilation(moust, iterations=int(0.8 * MOU_PPM)), PAD_DEPTH, (BK, None)))
mou_dbg = (g2, moum, moust, lab2, rel2, lips)

# ------------------------------------------------------------------ TILAK (C8, RULES 3.6) -----------------------
# U shape measured on input/krishna_art.jpg (forehead crop x3, check/art_tilak_crop.png), in units of the art's
# interocular D (339 px in the crop): bottom of the U 0.26 D above the eye midpoint, centred (u -0.01 D); outer width
# 0.354 D; stroke 0.10 D; arms along the face's up axis to the hairline (painted on skin only, under the hair hidden).
Dm = h["interocular_mm"]
eyemid = 0.5 * (np.array(mi["eye_l"]["iris_uv"]) + np.array(mi["eye_r"]["iris_uv"])) * sc
T_ST = 0.10 * Dm; T_W = 0.354 * Dm; rc = (T_W - T_ST) / 2
cb = eyemid + np.array([0.0, 0.26 * Dm + T_ST / 2 + rc])          # centre of the U's bottom arc
T_TOP = cb[1] + 0.75 * Dm


def tilak_sdf(a_, b_):
    qa, qb = a_ - cb[0], b_ - cb[1]
    d_arc = np.abs(np.hypot(qa, qb) - rc)
    d_arc = np.where(qb <= 0, d_arc, np.inf)
    d_arm = np.where((qb > 0) & (qb < T_TOP - cb[1]), np.abs(np.abs(qa) - rc), np.inf)
    d_end = np.hypot(np.abs(qa) - rc, np.maximum(qb - (T_TOP - cb[1]), 0))
    d_end = np.where(qb >= T_TOP - cb[1], d_end, np.inf)
    return np.minimum(np.minimum(d_arc, d_arm), d_end) - T_ST / 2


info["tilak"] = {"stroke_mm": round(T_ST, 3), "outer_width_mm": round(T_W, 3), "bottom_ab": [round(float(cb[0]), 3), round(float(cb[1] - rc - T_ST / 2), 3)],
                 "top_b": round(float(T_TOP), 3), "from_art": "check/art_tilak_crop.png, D 339 px"}

# ------------------------------------------------------------------ design sheet ----------------------------------
def shade(g):
    fid = g["fid"]; ok = fid >= 0
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    nf = n[fid[ok]]; nf /= np.linalg.norm(nf, axis=1, keepdims=True)
    Ld = (-0.3 * eu + 0.5 * ev + 1.0 * en); Ld /= np.linalg.norm(Ld)
    im = np.full(fid.shape + (3,), 245, np.uint8); im[ok] = (40 + 200 * np.abs(nf @ Ld)[:, None]).astype(np.uint8)
    return im


tiles = []
for e in ("eye_l", "eye_r"):
    g = ef[e]["g"]; alm, iris, white, lash = eye_imgs[e]; im = shade(g); im2 = im.copy()
    im2[white] = [250, 250, 250]; im2[iris | lash] = [20, 20, 20]
    edge = (alm | lash) & ~ndi.binary_erosion(alm | lash); im[edge] = [255, 0, 0]
    tiles.append(np.concatenate([im, im2], 1))
Image.fromarray(np.concatenate(tiles, 0)).save(job.H / "renders/internal_design_eyes.png")
for nm, (g, raw, fin, lab_, rel_) in (("brows", brow_dbg), ("moustache", mou_dbg[:5])):
    im = shade(g); t = np.full(im.shape, 245, np.uint8); ok = g["fid"] >= 0; t[ok] = rgb[g["fid"][ok]]
    e1 = fin & ~ndi.binary_erosion(fin, iterations=2)
    a1 = im.copy(); a1[raw] = (0.5 * a1[raw] + [0, 60, 0]).astype(np.uint8); a1[e1] = [255, 0, 0]
    t[e1] = [0, 255, 0]
    Image.fromarray(np.concatenate([a1, t], 1)).save(job.H / f"renders/internal_design_{nm}.png")
json.dump(info, open(job.W / "s4.json", "w"), indent=1, default=float)
print(json.dumps(info, indent=1, default=float), flush=True)
if "--design-only" in sys.argv:
    sys.exit(0)

# ------------------------------------------------------------------ cuts + labels ---------------------------------
prot = np.zeros(len(F), bool)
L0 = L.copy()
arrs = [L, parent, prot, L0]
for name, g, S_out, S_in, zone, depth, labs in designs:
    hmimg = np.where(np.isfinite(g["h"]), g["h"], -99)
    for S in [S_out] + ([S_in] if S_in is not None else []):
        aV, bV, hV = abh(V)
        vz = hmap.sample(zone.astype(float), g, V, 0.0) > 0.5
        hm = hmap.sample(hmimg, g, V, -99)
        vm = np.flatnonzero(vz & (hV > hm - depth) & ((V - o) @ en > -8))
        sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S, g, V[vm], 9.0)
        V, F, arrs, ncut = cut_split(V, F, sv, arrs, tmin=0.06)
        info.setdefault("cuts", {})[f"{name}"] = info.get("cuts", {}).get(name, 0) + int(ncut)
    L, parent, prot, L0 = arrs
    c = V[F].mean(1); _, _, hc = abh(c)
    hm = hmap.sample(hmimg, g, c, -99)
    zf = (hmap.sample(zone.astype(float), g, c, 0.0) > 0.5) & (hc > hm - depth) & ((c - o) @ en > -8)
    so = hmap.sample(S_out, g, c, 9.0)
    if name.startswith("eye"):
        si = hmap.sample(S_in, g, c, 9.0)
        m = zf & (so < 0)
        L[m] = np.where(si[m] < 0, WH, BK); prot[m] = True
        # inside the zone but outside the design: back to skin (texture eye remains)
        back = zf & (so >= 0) & np.isin(L, [BK, WH])
        L[back] = SK
    else:
        m = zf & (so < 0) & (L != RD)
        L[m] = labs[0]; prot[m] = True
    arrs = [L, parent, prot, L0]
# tilak: analytic U in the head frame on the forehead (front faces, skin only)
aV, bV, hV = abh(V)
vm = (np.abs(aV - cb[0]) < rc + 2) & (bV > cb[1] - rc - 2) & (bV < T_TOP + 2) & (hV > -6)
sv = np.full(len(V), np.nan); sv[vm] = tilak_sdf(aV[vm], bV[vm])
V, F, arrs, ncut = cut_split(V, F, sv, arrs, tmin=0.06); info.setdefault("cuts", {})["tilak"] = int(ncut)
L, parent, prot, L0 = arrs
c = V[F].mean(1); ac, bc_, hc = abh(c)
fn_ = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fn_ /= np.maximum(np.linalg.norm(fn_, axis=1, keepdims=True), 1e-12)
mb = (hc > -6) & (tilak_sdf(ac, bc_) < 0) & (fn_ @ en > 0.3) & (L == SK)
L[mb] = RD; prot[mb] = True
info["tilak"]["mm2"] = round(float(job.areas(V, F)[mb].sum()), 3)
A1 = job.areas(V, F); chg = L != L0
info["changed_mm2"] = {f"{job.NAMES[x]}->{job.NAMES[y]}": round(float(A1[chg & (L0 == x) & (L == y)].sum()), 3)
                       for x in range(6) for y in range(6) if x != y and (chg & (L0 == x) & (L == y)).any()}
info["faces"] = len(F); info["seconds"] = round(time.time() - t0, 1)
np.savez(job.W / "face.npz", v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=parent)
np.save(job.W / "face_protect.npy", prot)
json.dump(info, open(job.W / "s4.json", "w"), indent=1, default=float)
print(json.dumps({k: info[k] for k in ("cuts", "changed_mm2", "faces", "seconds")}, indent=1))
