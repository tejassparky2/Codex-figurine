"""color_r1 s3: designed face features, conforming cuts (face_trace.cut_split on a 2D signed distance in each face
frame, so the outline is exact from the front and follows every surface layer behind it), all marked protect.
  DAD (person1, frame work/frames.json; a = right, b = up, mm from the iris midpoint), RULES 4.10 / PROVEN C3:
    - openings measured on the grey sculpt (face/eyegrid_{l,r}.png, 120 px/mm):
        left  inner (-3.38,-0.50) outer (-9.13,+0.08) upper margin +1.00 lower -1.12 ; iris dome (-6.30, 0.00) r 1.12
        right inner (+3.97,-0.42) outer (+9.63, 0.00) upper margin +1.00 lower -1.20 ; iris dome (+6.84,-0.04) r 1.12
    - ONE almond (mean width / upper / lower heights), mirrored, placed on each eye's own corners;
    - iris r = IRIS_K x opening height (0.58, the owner-approved r1e factor; = the sculpted dome + 0.1 mm and the art's
      iris/eye-width ratio 0.40), centred in each almond (the sculpt and the art look straight: same gaze), clipped by
      the lids, white on both sides, no catchlight;
    - upper lash = constant-width band LASH outside the upper lid curve, square ends, nothing black on the lower lid;
    - brows traced from the ART (dark pixels above each eye), mapped by the similarity that takes the art's iris centres
      onto the sculpt's, smoothed (sigma 0.12 mm), opened to >= ~0.45 mm wide.
  BOY (person2, front frame at the mouth: a = +x, b = +z, origin (27.5, -30, 126)), RULES 4.3:
    - ONE white crescent = the whole sculpted mouth opening (upper teeth, lower teeth and the gap between them),
      pinned at the corners (-4.56,+0.75) / (+3.69,+0.75), upper edge under the upper lip (+1.65 at the middle),
      lower edge on the lower lip (-1.55); lips skin; nothing black / pink / orange inside the mouth.
in: ft.npz ; out: faces.npz (v, f, l, parent, protect, person) + faces.json + design pngs
usage: s3_faces.py in.npz out.npz"""
import sys, json, time
sys.path.insert(0, "projects/football_dad_son/color_r1"); sys.path.insert(0, "scripts")
import numpy as np, job
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from PIL import Image
from face_trace import cut_split

t0 = time.time()
IRIS_K, LASH, LASH_T0 = 0.58, 0.42, 0.10
z = np.load(sys.argv[1])
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
par = z["parent"].astype(np.int64); prot = z["protect"].astype(bool); per = z["person"].astype(np.int8)
info = {}
PPM = 100


class Frame:
    def __init__(s, o, eu, ev, en, box):      # box = (a0, a1, b0, b1)
        s.o, s.eu, s.ev, s.en = (np.asarray(t, float) for t in (o, eu, ev, en)); s.box = box
        a0, a1, b0, b1 = box
        s.W = int((a1 - a0) * PPM); s.H = int((b1 - b0) * PPM)
        aa = a0 + (np.arange(s.W) + 0.5) / PPM; bb = b1 - (np.arange(s.H) + 0.5) / PPM
        s.A, s.B = np.meshgrid(aa, bb)

    def abh(s, P):
        q = P - s.o
        return q @ s.eu, q @ s.ev, q @ s.en

    def sample(s, img, a, b, fill=9.0):
        a0, a1, b0, b1 = s.box
        x = (a - a0) * PPM - 0.5; y = (b1 - b) * PPM - 0.5
        ok = (x >= 0) & (y >= 0) & (x < s.W - 1) & (y < s.H - 1)
        out = np.full(len(a), fill)
        out[ok] = ndi.map_coordinates(img, [y[ok], x[ok]], order=1)
        return out


def sdf(m):
    return (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / PPM


def prof(t, p=0.85):
    return np.clip(4 * t * (1 - t), 0, 1) ** p


def paint(V, F, arrs, fr, S, sel_v, sel_f, label, name, tmin=0.06, vis=False):
    """cut along S = 0 (vertices sel_v), then faces sel_f with S(centroid) < 0 -> label + protect."""
    a, b, h = fr.abh(V)
    sv = np.full(len(V), np.nan); sv[sel_v] = fr.sample(S, a[sel_v], b[sel_v])
    V, F, arrs, ncut = cut_split(V, F, sv, arrs, tmin=tmin)
    L, par, prot, per = arrs
    c = V[F].mean(1); ca, cb, ch = fr.abh(c)
    if vis:
        arrs_tmp = [L, par, prot, per]; globals()["arrs"] = arrs_tmp
        vf, _ = vis_sets(V, F)
        sf = (per == 0) & (np.linalg.norm(c - fr.o, axis=1) < 22) & vf
    else:
        sf = sel_f(c, ca, cb, ch, per)
    m = sf & (fr.sample(S, ca, cb) < 0)
    L[m] = label; prot[m] = True
    A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    info.setdefault("painted", {})[name] = {"faces": int(m.sum()), "mm2": round(float(A[m].sum()), 3), "cut": int(ncut)}
    return V, F, [L, par, prot, per]


arrs = [L, par, prot, per]
# ------------------------------------------------------------------ DAD
fj = json.load(open(job.H / "work/frames.json"))["person1"]
fr = Frame(fj["origin"], fj["right"], fj["up"], fj["normal"], (-11.5, 11.5, -3.5, 6.0))
EYES = {"l": dict(inner=(-3.38, -0.50), outer=(-9.13, 0.08), up=1.00, lo=-1.12),
        "r": dict(inner=(3.97, -0.42), outer=(9.63, 0.00), up=1.00, lo=-1.20)}
pp = {}
for s_, e in EYES.items():
    (ai, bi), (ao, bo) = e["inner"], e["outer"]; cm = 0.5 * (bi + bo)
    pp[s_] = dict(W=abs(ao - ai), Hu=e["up"] - cm, Hl=cm - e["lo"])
Wm = float(np.mean([p["W"] for p in pp.values()])); Hu = float(np.mean([p["Hu"] for p in pp.values()]))
Hl = float(np.mean([p["Hl"] for p in pp.values()])); OH = Hu + Hl; R_IRIS = IRIS_K * OH
info["dad_eye_shape"] = {"width": round(Wm, 3), "upper": round(Hu, 3), "lower": round(Hl, 3), "open_h": round(OH, 3),
                         "iris_r": round(R_IRIS, 3), "lash": LASH}
A2, B2 = fr.A, fr.B
pts = np.c_[A2.ravel(), B2.ravel()]
masks = {}
for s_, e in EYES.items():
    (ai, bi), (ao, bo) = e["inner"], e["outer"]
    amid = 0.5 * (ai + ao); sg = np.sign(ao - ai); a_in, a_out = amid - sg * Wm / 2, amid + sg * Wm / 2
    chord = lambda a_: bi + (bo - bi) * ((a_ - ai) / (ao - ai))  # noqa
    t = (A2 - a_in) / (a_out - a_in)
    up = chord(A2) + Hu * prof(t); lo = chord(A2) - Hl * prof(t)
    alm = (t > 0) & (t < 1) & (B2 < up) & (B2 > lo)
    ic = (float(amid), float(chord(amid) + 0.5 * (Hu - Hl)))
    iris = (np.hypot(A2 - ic[0], B2 - ic[1]) < R_IRIS) & alm
    tt = np.linspace(LASH_T0, 1.0, 800); ac_ = a_in + tt * (a_out - a_in)
    curve = np.c_[ac_, chord(ac_) + Hu * prof(tt)]
    d, k = cKDTree(curve).query(pts); d = d.reshape(A2.shape); k = k.reshape(A2.shape)
    tan = np.gradient(curve, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True)
    along = (A2 - curve[k, 0]) * tan[k, 0] + (B2 - curve[k, 1]) * tan[k, 1]
    endcut = ((k == 0) & (along < 0)) | ((k == len(tt) - 1) & (along > 0))
    lash = (d <= LASH) & (B2 >= up - 0.01) & ~alm & ~endcut
    masks[s_] = dict(alm=alm, iris=iris, lash=lash, ic=ic)
    row = int(np.argmin(np.abs(B2[:, 0] - ic[1]))); wr = (alm & ~iris)[row]; ra = A2[row]
    info.setdefault("dad_eyes", {})[s_] = {"iris_centre": [round(ic[0], 3), round(ic[1], 3)],
                                         "white_each_side_mm": [round(float(wr[ra < ic[0]].sum()) / PPM, 3),
                                                                round(float(wr[ra > ic[0]].sum()) / PPM, 3)],
                                         "lash_mm2": round(float(lash.sum()) / PPM ** 2, 3)}
# brows from the art: similarity art -> (a, b) by the iris centres
art = np.asarray(Image.open(job.JOBD / "approved/football_v1_aurasr4x.jpg").convert("L"), float)


def iris_art(x0, y0, r=40):
    sub = art[y0 - r:y0 + r, x0 - r:x0 + r]; m = sub < np.percentile(sub, 8)
    yy, xx = np.nonzero(m)
    return np.array([x0 - r + xx.mean(), y0 - r + yy.mean()])


pl, pr = iris_art(1055, 450), iris_art(1261, 470)
ql, qr = np.array(masks["l"]["ic"]), np.array(masks["r"]["ic"])
P1, P2 = complex(pl[0], -pl[1]), complex(pr[0], -pr[1]); Q1, Q2 = complex(*ql), complex(*qr)
kk = (Q2 - Q1) / (P2 - P1)
info["art_map"] = {"iris_art": [pl.round(1).tolist(), pr.round(1).tolist()], "mm_per_px": round(abs(kk), 5),
                   "rot_deg": round(float(np.degrees(np.angle(kk))), 2)}
zc = (A2 + 1j * B2 - Q1) / kk + P1; ax_, ay_ = zc.real, -zc.imag
brow = np.zeros_like(A2, bool)
for s_, p_ in (("l", pl), ("r", pr)):
    x0, x1, y0, y1 = int(p_[0] - 80), int(p_[0] + 80), int(p_[1] - 100), int(p_[1] - 22)
    box = art[y0:y1, x0:x1]
    sk = float(np.median(art[int(p_[1] - 140):int(p_[1] - 110), x0:x1]))      # forehead skin level
    dark = box < 0.70 * sk
    lb, n = ndi.label(dark)
    if n:
        sizes = ndi.sum(dark, lb, range(1, n + 1)); dark = lb == (1 + int(np.argmax(sizes)))
    dark = ndi.binary_closing(dark, iterations=3); dark = ndi.binary_fill_holes(dark)
    full = np.zeros_like(art, bool); full[y0:y1, x0:x1] = dark
    inside = (ax_ >= 0) & (ay_ >= 0) & (ax_ < art.shape[1] - 1) & (ay_ < art.shape[0] - 1)
    vals = np.zeros_like(A2); vals[inside] = ndi.map_coordinates(full.astype(float), [ay_[inside], ax_[inside]], order=1)
    brow |= vals > 0.5
    info.setdefault("brow_art", {})[s_] = {"box": [x0, x1, y0, y1], "skin_L": sk, "px": int(dark.sum())}
    Image.fromarray((np.dstack([box] * 3) * np.where(dark[..., None], [0.4, 0.4, 1.0], 1)).clip(0, 255).astype(np.uint8)
                    ).save(sys.argv[2].replace(".npz", f"_brow_art_{s_}.png"))
# outer ends: the art's eyes are larger than the sculpt's (iris-centre map stretches the brows outward), so each brow
# ends at most BROW_OUT mm beyond its eye's outer corner; the end is rounded by the smoothing below
BROW_OUT = 1.0
brow &= (A2 > EYES["l"]["outer"][0] - BROW_OUT) & (A2 < EYES["r"]["outer"][0] + BROW_OUT)
S0 = sdf(brow)
a_mid = 0.5 * (masks["l"]["ic"][0] + masks["r"]["ic"][0])
am = 2 * a_mid - A2                                            # mirrored a of every pixel
xm = (am - fr.box[0]) * PPM - 0.5
Smir = ndi.map_coordinates(S0, [np.arange(A2.shape[0])[:, None] * np.ones_like(xm), xm], order=1, mode="nearest")
Ssym = 0.5 * (S0 + Smir)                                       # mirror-symmetric brow pair (review 2026-12-08)
info["brow_mirror_a"] = round(float(a_mid), 3)
Sb = ndi.gaussian_filter(Ssym, 0.22 * PPM)
brow = ndi.binary_opening(Sb < 0, iterations=int(0.25 * PPM))
# taper: per column, keep the bottom edge, scale the thickness to 0 over the outer TAPER_O mm (0.35 at the inner end)
TAPER_O, TAPER_I = 1.6, 0.5
nb = np.zeros_like(brow)
for side in (-1, 1):
    cols = np.flatnonzero((brow & (np.sign(A2) == side)).any(0))
    if not len(cols):
        continue
    aa = A2[0, cols]; a_out, a_in = (aa.min(), aa.max()) if side < 0 else (aa.max(), aa.min())
    for j, a_ in zip(cols, aa):
        rows = np.flatnonzero(brow[:, j])
        top, bot = B2[rows, j].max(), B2[rows, j].min()
        do, di = abs(a_out - a_), abs(a_ - a_in)
        k = min(1.0, (do / TAPER_O) ** 0.6) * (0.35 + 0.65 * min(1.0, di / TAPER_I))
        nb[:, j] = (B2[:, j] >= bot) & (B2[:, j] <= bot + max(0.0, (top - bot) * k))
brow = ndi.binary_opening(nb, iterations=int(0.1 * PPM))
Sb = ndi.gaussian_filter(sdf(brow), 0.15 * PPM)
for s_ in ("l", "r"):
    bb = brow & ((A2 < 0) if s_ == "l" else (A2 > 0))
    if bb.any():
        info["brow_art"][s_]["ab_box"] = [round(float(A2[bb].min()), 2), round(float(A2[bb].max()), 2),
                                        round(float(B2[bb].min()), 2), round(float(B2[bb].max()), 2)]
        info["brow_art"][s_]["mm2"] = round(float(bb.sum()) / PPM ** 2, 3)
im = np.full(A2.shape + (3,), 222, np.uint8)
for s_, m in masks.items():
    im[m["alm"]] = 250; im[m["iris"] | m["lash"]] = 20
im[brow] = 60
Image.fromarray(im).save(sys.argv[2].replace(".npz", "_dad_design.png"))
# paint the dad: reset non-skin in the eye zones -> skin, then the almond+lash white, then black (iris, lash), brows
c = V[F].mean(1); ca, cb, ch = fr.abh(c)
dadhead = (per == 0) & (np.linalg.norm(c - fr.o, axis=1) < 22)
zone = dadhead & (np.abs(np.abs(ca) - 6.5) < 4.2) & (cb > -2.6) & (cb < 1.9) & (ch > -4.5) & (L != job.SKIN)
info["dad_eye_zone_reset_faces"] = int(zone.sum()); L[zone] = job.SKIN
eye_white = np.zeros_like(A2, bool); eye_black = np.zeros_like(A2, bool)
for m in masks.values():
    eye_white |= m["alm"] & ~m["iris"]; eye_black |= m["iris"] | m["lash"]
fsel = lambda c_, a_, b_, h_, p_: (p_ == 0) & (np.linalg.norm(c_ - fr.o, axis=1) < 22) & (h_ > -4.5)  # noqa
vs = lambda V_, hmin=-4.5, bmin=-99: np.flatnonzero((np.linalg.norm(V_ - fr.o, axis=1) < 22) & (fr.abh(V_)[2] > hmin)  # noqa
                                                    & (fr.abh(V_)[1] > bmin))
sys.path.insert(0, str(job.H / "face")); import hmap  # noqa
DEPTH = 0.35


def vis_sets(V, F):
    c_ = V[F].mean(1)
    near_ = (np.linalg.norm(c_ - fr.o, axis=1) < 22) & (per_now() == 0)
    g_ = hmap.grid(V, F, near_, fr.o, fr.eu, fr.ev, fr.en, ab=(0.0, 0.0), half=11.5, ppm=60)
    hmf = hmap.sample(np.where(np.isfinite(g_["h"]), g_["h"], -99), g_, c_, -99)
    hmv = hmap.sample(np.where(np.isfinite(g_["h"]), g_["h"], -99), g_, V, -99)
    return fr.abh(c_)[2] > hmf - DEPTH, np.flatnonzero((np.linalg.norm(V - fr.o, axis=1) < 22) & (fr.abh(V)[2] > hmv - DEPTH))


per_now = lambda: arrs[3]  # noqa
visf, visv = vis_sets(V, F)
fsel_e = lambda c_, a_, b_, h_, p_: (p_ == 0) & (np.linalg.norm(c_ - fr.o, axis=1) < 22) & VISF[0]  # noqa
VISF = [visf]
V, F, arrs = paint(V, F, arrs, fr, ndi.gaussian_filter(sdf(eye_white | eye_black), 0.05 * PPM), visv, lambda *a_: None, job.WHITE,
                   "dad_eye_almond+lash", vis=True)
V, F, arrs = paint(V, F, arrs, fr, ndi.gaussian_filter(sdf(eye_black), 0.05 * PPM), vis_sets(V, F)[1], None, job.BLACK,
                   "dad_iris+lash", vis=True)
fsel_b = lambda c_, a_, b_, h_, p_: (p_ == 0) & (np.linalg.norm(c_ - fr.o, axis=1) < 22) & (h_ > -5.5) & (b_ > 1.2)  # noqa
V, F, arrs = paint(V, F, arrs, fr, Sb, vs(V, -5.5, 1.0), fsel_b, job.BLACK, "dad_brows")
# ------------------------------------------------------------------ BOY teeth crescent
fb = Frame([27.5, -30.0, 126.0], [1, 0, 0], [0, 0, 1], [0, -1, 0], (-6.0, 6.0, -4.0, 4.0))
A2, B2 = fb.A, fb.B
la, ra_, cbm = -4.56, 3.69, 0.75
t = (A2 - la) / (ra_ - la)
up = cbm + 0.90 * prof(t, 0.35); lo = cbm - 2.30 * prof(t, 0.6)
cres = (t > 0) & (t < 1) & (B2 < up) & (B2 > lo)
Sc = ndi.gaussian_filter(sdf(cres), 0.04 * PPM)
Image.fromarray(np.where(cres, 250, 120).astype(np.uint8)).save(sys.argv[2].replace(".npz", "_boy_teeth.png"))
L, par, prot, per = arrs
sys.path.insert(0, str(job.H / "face")); import hmap  # noqa
fsel_t = lambda c_, a_, b_, h_, p_: (np.abs(a_) < 6) & (np.abs(b_) < 4) & (h_ > -8.0) & (h_ < 3.0)     & (np.linalg.norm(c_ - [27.5, -30.0, 126.0], axis=1) < 9)  # noqa
c = V[F].mean(1); ca, cb, ch = fb.abh(c)
mb = fsel_t(c, ca, cb, ch, per) & (L != job.SKIN) & (fb.sample(Sc, ca, cb) < 0.8)
L[mb] = job.SKIN; info["boy_mouth_reset_faces"] = int(mb.sum())
a, b, h = fb.abh(V)
vsel = np.flatnonzero((np.abs(a) < 6) & (np.abs(b) < 4) & (h > -8.0) & (h < 3.0) & (np.linalg.norm(V - fb.o, axis=1) < 9))
V, F, arrs = paint(V, F, [L, par, prot, per], fb, Sc, vsel, fsel_t, job.WHITE, "boy_teeth_crescent")
# the mouth cavity walls next to the crescent that are HIDDEN from the front (behind the lips) -> white too, so the
# mouth reads as one white crescent from the sides; the front outline is unchanged
L, par, prot, per = arrs
c = V[F].mean(1); ca, cb, ch = fb.abh(c)
near = np.linalg.norm(c - fb.o, axis=1) < 12
g = hmap.grid(V, F, near, fb.o, fb.eu, fb.ev, fb.en, ab=(0.0, 0.0), half=6.0, ppm=80)
hm = hmap.sample(np.where(np.isfinite(g["h"]), g["h"], -99), g, c, -99)
cav = near & (fb.sample(Sc, ca, cb) < 0.7) & (ch < hm - 0.3) & (ch > -8.0) & (L != job.WHITE)
L[cav] = job.WHITE; prot[cav] = True
A_ = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
info["boy_mouth_cavity_hidden_to_white"] = {"faces": int(cav.sum()), "mm2": round(float(A_[cav].sum()), 3)}
arrs = [L, par, prot, per]
info["crescent"] = {"corners": [[la, cbm], [ra_, cbm]], "upper_mid": cbm + 0.9, "lower_mid": cbm - 2.3,
                    "design_mm2": round(float(cres.sum()) / PPM ** 2, 3)}
L, par, prot, per = arrs
np.savez(sys.argv[2], v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), parent=par.astype(np.int32),
         protect=prot, person=per)
info["faces"] = int(len(F)); info["seconds"] = round(time.time() - t0, 1)
json.dump(info, open(sys.argv[2].replace(".npz", ".json"), "w"), indent=1)
print(json.dumps(info, indent=1))
