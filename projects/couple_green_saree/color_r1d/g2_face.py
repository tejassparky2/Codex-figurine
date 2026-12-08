"""r1d G2: his glasses frame, eyes, lash and brows on the final part (BRIEF items 1, 3, 4).
 1 FRAME = one object by geometry: g1 mask (thin sculpted frame lifted from the prefuse part + the g0 smooth fill);
   at the bridge (fused to the nose, not thin) the texture black there seeds it.  The frame / face boundary is then
   min-cut onto the concave crease where the frame meets the face (family r14 snap: cost low in concave creases,
   band SNAP_R mm, the fill fixed) and cut sub-triangle.
 2 every non-frame black / white face in his eye-brow window -> skin (texture fringes, r1b eyes, brow blobs).
 3 EYES (RULES 4.10, the s4b design): face-frame camera with the frame HIDDEN; openings = face_trace's traced eye
   whites (r1 glasses.npz, traced on the sculpt) -> one mirrored almond; iris 0.58 x opening (opening < 1.8 mm) +
   lash, clipped by the lids, mirror-symmetric gaze, no catchlight; lower horns to the lid.
   NEW: the lash meets the rim: skin between the lash top and the frame (as seen face-on WITH the frame) narrower
   than 2 x LASH_GAP mm -> lash (removes the 0.60 mm2 lid strip, option a).
 4 BROWS: relief pads on the sculpted brow ridge (s4b), made SYMMETRIC (left SDF averaged with the mirrored right),
   walls painted (grown to the foot).
Writes out.npz (part frame) + out_prot.npy (frame, eyes, lash, brows) + out_frame.npy + out.npz.json.
usage: g2_face.py in.npz frame_mask.npy out.npz"""
import sys, json, time, os
import numpy as np
from scipy import ndimage as ndi
from skimage.morphology import convex_hull_image
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
import r1d, rv, ffcam, hmap  # noqa
sys.path.insert(0, str(r1d.ROOT / "projects/family_70th_birthday/color_r14"))
import snap as SNAP  # noqa
from face_trace import cut_split  # noqa
SK, BK, WH = 0, 1, 2
PPM, HALF, AB = 80, 7.0, (0.0, 1.2)
LASH_IN, LASH_OUT, LASH_OPEN = 0.45, 0.65, 0.18
LASH_GAP = float(os.environ.get("LASH_GAP", 0.28))
WOPEN, WMIN, HORN = 0.22, 0.5, 0.3
BROW_MEMB, BROW_T, BROW_GROW, BLUR_BROW, BROW_HMAX = 0.4, 0.05, 0.15, 0.08, 1.25
BLUR_EYE = 0.04
DEPTH_E, DEPTH_B = 1.0, 0.6
SNAP_R = float(os.environ.get("SNAP_R", 0.8))
WIN = dict(a=8.3, b0=-3.4, b1=4.5)


def sdf(m, ppm=PPM):
    return (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / ppm


def disk(r_px):
    r = max(1, int(round(r_px))); y, x = np.mgrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


def areas(V, F):
    return 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)


t0 = time.time(); info = {}
z = r1d.load(sys.argv[1], "groom")
V = z["V"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
frame = np.load(sys.argv[2]).astype(bool)
cap = z["cap"].astype(bool); src = z["src"].astype(np.int64)
fill = (src == -1) & ~cap
o, eu, ev, en, D = r1d.frame("groom")


def abh(P):
    q = P - o
    return q @ eu, q @ ev, q @ en


# ---------- 1 frame: thin + fill (3D) + face-on top-hat (rims resting on the nose / cheek, bridge) ----------
c = V[F].mean(1); ac, bc, hc = abh(c)
am0 = -0.221                                   # s4b mirror line (a)
TPPM, THALF, TAB, TR, TT = 60, 10.5, (0.0, 0.5), 0.9, float(os.environ.get("TOPHAT_T", 0.2))
DV = float(os.environ.get("FR_DV", 0.15)); OWN_MIN = 0.45
YAWS = [float(x) for x in os.environ.get("FR_YAWS", "0,45,-45").split(",")]


def basis(yaw):
    t = np.radians(yaw)
    en2 = np.cos(t) * en + np.sin(t) * eu; eu2 = np.cos(t) * eu - np.sin(t) * en
    return eu2 / np.linalg.norm(eu2), ev, en2 / np.linalg.norm(en2)


def view_field(V, F, frame, cap, yaw):
    """smooth 2D frame outline in a near-ortho view turned `yaw` about his up axis: top-hat (rim proud of the face
    under it) near the known thin frame, gaps bridged, small spurs opened, signed distance blurred."""
    eu2, ev2, en2 = basis(yaw)
    gt = hmap.grid(V, F, ~cap, o, eu2, ev2, en2, ab=TAB, half=THALF, ppm=TPPM)
    ht = gt["h"].copy(); ht[~np.isfinite(ht)] = np.nanmin(ht)
    k_ = int(TR * TPPM); yy_, xx_ = np.mgrid[-k_:k_ + 1, -k_:k_ + 1]
    th = ht - ndi.grey_opening(ht, footprint=xx_ * xx_ + yy_ * yy_ <= k_ * k_)
    fidt = gt["fid"]
    fpx = (fidt >= 0) & frame[np.clip(fidt, 0, None)]
    zone = ndi.distance_transform_edt(~fpx) / TPPM < float(os.environ.get("TOPHAT_ZONE", 0.7))
    M2 = (th > TT) & zone
    lbm, _ = ndi.label(M2)
    keepc = np.unique(lbm[M2 & fpx]); keepc = keepc[keepc > 0]
    M2 = np.isin(lbm, keepc) | fpx
    M2 = (ndi.binary_closing(M2, structure=disk(float(os.environ.get("FR_CLOSE", 0.35)) * TPPM)) & zone) | M2
    M2 = ndi.binary_opening(M2, structure=disk(0.08 * TPPM))
    holes = ndi.binary_fill_holes(M2) & ~M2
    lh, nh = ndi.label(holes)
    if nh:
        ha = ndi.sum(holes, lh, range(1, nh + 1)) / TPPM ** 2
        M2 |= np.isin(lh, 1 + np.flatnonzero(ha < 0.3))
    if os.environ.get("FR_DEBUG"):
        from PIL import Image
        im = np.zeros(M2.shape + (3,), np.uint8); im[..., 0] = (th > TT) * 255; im[..., 1] = M2 * 255; im[..., 2] = fpx * 255
        Image.fromarray(im).save(os.environ["FR_DEBUG"].replace(".png", f"_{int(yaw)}.png"))
    Sfr = ndi.gaussian_filter(sdf(M2, TPPM), float(os.environ.get("FR_BLUR", 0.05)) * TPPM)
    return gt, Sfr, en2


def fnormals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


WINF = lambda aa, bb: (np.abs(aa) < 10.4) & (bb > -4.6) & (bb < 4.6)
A0 = areas(V, F); nA0 = float(A0[frame].sum())
frame3d = frame.copy()
views = [view_field(V, F, frame3d, cap, y) for y in YAWS]
# per-vertex owner view (smoothed vertex normals: the face normals of this sculpt are noisy), one field, one cut
from scipy.sparse import coo_matrix
fn_ = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
vn = np.zeros_like(V)
for k_ in range(3):
    np.add.at(vn, F[:, k_], fn_)
ii_ = np.r_[F[:, 0], F[:, 1], F[:, 2]]; jj_ = np.r_[F[:, 1], F[:, 2], F[:, 0]]
Wm = coo_matrix((np.ones(len(ii_)), (ii_, jj_)), shape=(len(V), len(V))).tocsr(); Wm = Wm + Wm.T; Wm.data[:] = 1
deg = np.maximum(np.asarray(Wm.sum(1)).ravel(), 1)
for _ in range(int(os.environ.get("FR_NSMOOTH", 12))):
    vn = 0.5 * vn + 0.5 * (Wm @ vn) / deg[:, None]
vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
dots = np.stack([vn @ v[2] for v in views], 1)
own = np.argmax(dots, 1); ownok = dots.max(1) > OWN_MIN
aV, bV, hV = abh(V)
sv = np.full(len(V), np.nan)
vbad = np.zeros(len(V), bool); vbad[F[cap | fill].ravel()] = True
for k, (gt, Sfr, en2) in enumerate(views):
    m = np.flatnonzero((own == k) & ownok & WINF(aV, bV) & ~vbad)
    hv = (V[m] - o) @ en2
    visv = hv > hmap.sample(np.where(np.isfinite(gt["h"]), gt["h"], -99), gt, V[m], -99) - DV
    m = m[visv]
    sv[m] = hmap.sample(Sfr, gt, V[m], 9.0)
V, F, arrs_, ncf = cut_split(V, F, sv, [L, cap, src, fill, frame3d], tmin=0.06)
L, cap, src, fill, frame3d = arrs_
s2 = np.full(len(V), np.nan); s2[:len(sv)] = sv; s2[len(sv):] = 0.0
fv = s2[F]
vis_any = np.isfinite(fv).all(1) & ~cap & ~fill
with np.errstate(invalid="ignore"):
    fm_ = np.nanmean(np.where(np.isfinite(fv), fv, np.nan), 1)
frame = np.where(vis_any, fm_ < 0, frame3d)
frame |= fill
if os.environ.get("FR_UNION", "1") == "1":
    frame |= frame3d
# crease snap (family r14 snap.py): min-cut of the frame / face line onto the concave foot of the frame, sub-triangle
aS, bS, hS = abh(V[F].mean(1))
regS = WINF(aS, bS) & (hS > -9) & ~cap
fixS = fill.copy()
for it_, (rr, ee) in enumerate([(SNAP_R, 0.25), (SNAP_R * 0.6, 0.15)]):
    V, F, L, arrs_, frame = SNAP.snap(V, F, L, frame, regS, fixS, [cap, src, fill, frame3d, vis_any], R=rr, eps=ee,
                                       fixed_side=frame, smooth_it=4, fill=None)
    regS, fixS, cap, src, fill, frame3d, vis_any = arrs_
    frame |= fill
A1 = areas(V, F)
info["frame"] = {"mm2_3d": round(nA0, 2), "mm2_final": round(float(A1[frame].sum()), 2), "views": YAWS,
                 "visible_to_frame_mm2": round(float(A1[vis_any & frame & ~frame3d].sum()), 2),
                 "visible_to_skin_mm2": round(float(A1[vis_any & ~frame & frame3d].sum()), 2), "cut_faces": int(ncf), "faces": len(F)}
L[frame] = BK
# ---------- 2 clean the window ----------
c = V[F].mean(1); ac, bc, hc = abh(c)
win = (np.abs(ac - am0) < WIN["a"]) & (bc > WIN["b0"]) & (bc < WIN["b1"]) & (hc > -9) & ~cap & ~frame
old = L.copy()
L[win & np.isin(L, [BK, WH])] = SK
info["window_black_white_to_skin_mm2"] = round(float(A1[win & (old != L)].sum()), 2)
# ---------- 3/4 design on the face-frame camera, frame hidden ----------
keep = ~frame & ~cap
g = hmap.grid(V, F, keep, o, eu, ev, en, ab=AB, half=HALF, ppm=PPM)
fid = g["fid"]; Wp = g["W"]
jj, ii = np.meshgrid(np.arange(Wp), np.arange(Wp))
ok = fid >= 0
Aa = np.c_[jj[ok], ii[ok], np.ones(ok.sum())]
ca = np.linalg.lstsq(Aa, g["a"][ok], rcond=None)[0]; cb = np.linalg.lstsq(Aa, g["b"][ok], rcond=None)[0]
A2 = ca[0] * jj + ca[1] * ii + ca[2]; B2 = cb[0] * jj + cb[1] * ii + cb[2]
# openings from r1's face_trace eye whites (glasses.npz, whole couple, working frame; its glasses hidden)
gz = np.load(r1d.JOBD / "color_r1/work/glasses.npz")
gl0 = np.load(r1d.JOBD / "color_r1/work/glasses_glasses.npy")
g0 = hmap.grid(gz["v"].astype(float), gz["f"].astype(np.int64), (gz["person"] == 0) & ~gl0, o, eu, ev, en, ab=AB, half=HALF, ppm=PPM)
lab0 = np.where(g0["fid"] >= 0, gz["l"][np.clip(g0["fid"], 0, None)], -1)
del gz
O = {}
for side, sg in (("l", -1), ("r", 1)):
    winp = (np.sign(A2) == sg) & (np.abs(A2) > 1.2) & (np.abs(A2) < 7.0) & (np.abs(B2) < 1.6)
    Wm = (lab0 == WH) & winp
    lb, n = ndi.label(Wm)
    if n > 1:
        ar = ndi.sum(Wm, lb, range(1, n + 1)); Wm = np.isin(lb, 1 + np.flatnonzero(ar >= 0.05 * ar.max()))
    O[side] = convex_hull_image(Wm)
am = 0.5 * (A2[O["l"]].mean() + A2[O["r"]].mean())
jmir = np.clip(np.round((2 * am - A2 - ca[1] * ii - ca[2]) / ca[0]).astype(int), 0, Wp - 1)
S = ndi.gaussian_filter(0.5 * (sdf(O["l"]) + sdf(O["r"])[ii, jmir]), BLUR_EYE * PPM)
almL = S < 0
a_in, a_out = A2[almL].max(), A2[almL].min(); acn = 0.5 * (a_in + a_out)
yy_, xx_ = np.nonzero(almL); jc = int(xx_[np.argmin(np.abs(A2[yy_, xx_] - acn))])
colm = almL[:, jc]; bt, bb_ = B2[colm, jc].max(), B2[colm, jc].min()
oh = float(bt - bb_); ow = float(a_in - a_out); bcn = 0.5 * (bt + bb_)
R_iris = (0.58 if oh < 1.8 else 0.8) * oh
bin_ = B2[almL][np.argmax(A2[almL])]; bout = B2[almL][np.argmin(A2[almL])]
chord = bout + (A2 - a_out) / max(a_in - a_out, 1e-6) * (bin_ - bout)
frac = np.clip((acn - A2) / max(acn - a_out, 1e-6), 0, 1)
wl = LASH_IN + (LASH_OUT - LASH_IN) * frac
lashL = (S > 0) & (S <= wl) & (B2 > chord) & (A2 < a_in - 0.5) & (A2 > a_out - 0.15)
lashL = ndi.binary_opening(lashL, structure=disk(LASH_OPEN * PPM))
irisd = np.hypot(A2 - acn, B2 - bcn) - R_iris
w0 = almL & (irisd > 0)
opened = ndi.binary_opening(w0, structure=disk(WOPEN * PPM))
removed = w0 & ~opened & (B2 <= bcn)
whiteL = w0 & ~removed
lbw, nw = ndi.label(whiteL)
w_areas = ndi.sum(whiteL, lbw, range(1, nw + 1)) / PPM ** 2 if nw else np.zeros(0)
small = whiteL & ~np.isin(lbw, 1 + np.flatnonzero(w_areas >= WMIN))
whiteL &= ~small
blackL = almL & ((irisd <= 0) | (small & (irisd < HORN)))
E_L = whiteL | blackL
# frame as seen face-on WITH the frame (same camera): pixels whose first hit is a frame face
gF = hmap.grid(V, F, ~cap, o, eu, ev, en, ab=AB, half=HALF, ppm=PPM)
frmV = (gF["fid"] >= 0) & frame[np.clip(gF["fid"], 0, None)]
eyes = {}
for side in ("l", "r"):
    if side == "l":
        lash, E, Wt = lashL, E_L, whiteL
    else:
        lash, E, Wt = lashL[ii, jmir], E_L[ii, jmir], whiteL[ii, jmir]
    # lash meets the rim: thin skin between lash and frame (above the lash) -> lash
    both = lash | frmV
    clo = ndi.binary_closing(both, structure=disk(LASH_GAP * PPM)) & ~both
    lash_a = A2[lash]; lash_b0 = B2[lash].min()
    gap = clo & (A2 >= lash_a.min() - 0.1) & (A2 <= lash_a.max() + 0.1) & (B2 > lash_b0) & ~E
    lbg, ng = ndi.label(gap)
    if ng:   # keep only gap pieces touching the lash
        tl = np.unique(lbg[ndi.binary_dilation(lash, iterations=2) & gap]); tl = tl[tl > 0]
        gap = np.isin(lbg, tl)
    lash2 = lash | gap
    info.setdefault("lash_to_rim_mm2", {})[side] = round(float(gap.sum()) / PPM ** 2, 3)
    eyes[side] = dict(S=ndi.gaussian_filter(sdf(E), BLUR_EYE * PPM), Sw=ndi.gaussian_filter(sdf(Wt), BLUR_EYE * PPM),
                      Sl=ndi.gaussian_filter(sdf(lash2), BLUR_EYE * PPM),
                      ia=acn if side == "l" else 2 * am - acn, ib=bcn)
info["eyes"] = {"mirror_a_mm": round(float(am), 3), "open_w_mm": round(ow, 2), "open_h_mm": round(oh, 2),
                "iris_r_mm": round(R_iris, 3), "iris_centres_ab": [[round(float(acn), 3), round(float(bcn), 3)],
                                                                  [round(float(2 * am - acn), 3), round(float(bcn), 3)]],
                "white_pieces_mm2": [round(float(x), 3) for x in sorted(w_areas)],
                "white_kept_mm2_per_eye": round(float(whiteL.sum()) / PPM ** 2, 3)}
# brows: relief pads, symmetric
hf = g["h"].copy(); med = np.nanmedian(hf)
bad = ~np.isfinite(hf) | (hf < med - 4)
jx = ndi.distance_transform_edt(bad, return_distances=False, return_indices=True); hf = hf[jx[0], jx[1]]
rel = hf - ndi.gaussian_filter(hf, BROW_MEMB * PPM)
band = (B2 > 1.0) & (B2 < 4.2) & (np.abs(A2 - am) > 0.8) & (np.abs(A2 - am) < 7.8)
brow = {}
for side, sg in (("l", -1), ("r", 1)):
    m = (rel > BROW_T) & band & (np.sign(A2 - am) == sg)
    top = np.zeros_like(m)
    for jcol in np.flatnonzero(m.any(0)):
        col = m[:, jcol]; r0 = int(np.argmax(col)); r1 = r0
        while r1 + 1 < len(col) and col[r1 + 1] and (r1 + 1 - r0) < BROW_HMAX * PPM:
            r1 += 1
        top[r0:r1 + 1, jcol] = True
    lb, n = ndi.label(top); ar = ndi.sum(top, lb, range(1, n + 1)) / PPM ** 2
    core = lb == 1 + int(np.argmax(ar)); others = m & ~core
    grow = (ndi.binary_dilation(core, iterations=int(BROW_GROW * PPM)) & (rel > 0.0) & band
            & ~ndi.binary_dilation(others, iterations=int(0.06 * PPM)))
    lg, _ = ndi.label(grow | core)
    grow = lg == lg[np.nonzero(core)[0][0], np.nonzero(core)[1][0]]
    brow[side] = sdf(grow | core)
Sb_sym = 0.5 * (brow["l"] + brow["r"][ii, jmir])          # left-side pad, averaged with the mirrored right
Sb_sym = ndi.gaussian_filter(Sb_sym, BLUR_BROW * PPM)
Sbrow = np.minimum(np.where(np.sign(A2 - am) < 0, Sb_sym, 9.0), np.where(np.sign(A2 - am) > 0, Sb_sym[ii, jmir], 9.0))
for side, sg in (("l", -1), ("r", 1)):
    mm = (Sbrow < 0) & (np.sign(A2 - am) == sg)
    info.setdefault("brows", {})[side] = {"area_mm2": round(float(mm.sum()) / PPM ** 2, 2),
                                          "centre_ab": [round(float(A2[mm].mean()), 2), round(float(B2[mm].mean()), 2)],
                                          "len_mm": round(float(np.ptp(A2[mm])), 2),
                                          "own_clay_mm2": round(float((brow[side] < 0).sum()) / PPM ** 2, 2)}


# ---------- apply: conforming cuts ----------
def zone_eye(aa, bb, side):
    e = eyes[side]
    return (np.abs(aa - e["ia"]) < 2.7) & (bb > e["ib"] - 1.5) & (bb < e["ib"] + 1.5)


def zone_brow(aa, bb):
    return (bb > 0.9) & (bb < 4.3) & (np.abs(aa - am) > 0.6) & (np.abs(aa - am) < 8.0)


prot = frame.copy()
arrs = [L, cap, src, fill, frame, prot]
fields = []
for side in ("l", "r"):
    e = eyes[side]
    for k in ("S", "Sw", "Sl"):
        fields.append((side, k, e[k]))
fields.append(("b", "brow", Sbrow))
ncut = {}
for side, k, img in fields:
    aV, bV, _ = abh(V)
    vz = zone_brow(aV, bV) if side == "b" else zone_eye(aV, bV, side)
    L_, cap_, src_, fill_, frame_, prot_ = arrs
    vok = np.zeros(len(V), bool); vok[F[~frame_ & ~cap_].ravel()] = True
    vfr = np.zeros(len(V), bool); vfr[F[frame_ | cap_].ravel()] = True
    vm = np.flatnonzero(vz & vok & ~vfr)
    s = np.full(len(V), np.nan); s[vm] = hmap.sample(img, g, V[vm], 9.0)
    V, F, arrs, nc = cut_split(V, F, s, arrs, tmin=0.06)
    ncut[f"{side}_{k}"] = int(nc)
L, cap, src, fill, frame, prot = arrs
info["cuts"] = ncut
c = V[F].mean(1); ac_, bc_, hc_ = abh(c)
Aar = areas(V, F)
hmapv = hmap.sample(np.where(np.isfinite(g["h"]), g["h"], -99), g, c, -99)
mine = ~frame & ~cap & (hc_ > hmapv - DEPTH_E)
mine_b = ~frame & ~cap & (hc_ > hmapv - DEPTH_B)
old = L.copy()
zb = mine_b & zone_brow(ac_, bc_)
sb = hmap.sample(Sbrow, g, c, 9.0)
newb = zb & (sb < 0)
L[newb] = BK; prot[newb] = True
for side in ("l", "r"):
    e = eyes[side]
    ze = mine & zone_eye(ac_, bc_, side) & ~newb & np.isin(L, [SK, BK, WH])
    se = hmap.sample(e["S"], g, c, 9.0); sl = hmap.sample(e["Sl"], g, c, 9.0); sw = hmap.sample(e["Sw"], g, c, 9.0)
    lab_e = np.full(len(F), SK)
    lab_e[se < 0] = BK; lab_e[(se < 0) & (sw < 0)] = WH; lab_e[(se >= 0) & (sl < 0)] = BK
    L[ze] = lab_e[ze]; prot[ze & (lab_e != SK)] = True
chg = old != L
info["design_changed_mm2"] = {f"{x}->{y}": round(float(Aar[chg & (old == x) & (L == y)].sum()), 2)
                              for x in range(6) for y in range(6) if x != y and (chg & (old == x) & (L == y)).any()}
info["faces"] = int(len(F)); info["seconds"] = round(time.time() - t0, 1)
out = {"v": r1d.to_part(V, "groom").astype(np.float64), "f": F.astype(np.int32), "l": L.astype(np.int16), "cap": cap, "src": src}
np.savez(sys.argv[3], **out)
np.save(sys.argv[3].replace(".npz", "_prot.npy"), prot)
np.save(sys.argv[3].replace(".npz", "_frame.npy"), frame)
json.dump(info, open(sys.argv[3] + ".json", "w"), indent=1)
print(json.dumps(info, indent=1))
