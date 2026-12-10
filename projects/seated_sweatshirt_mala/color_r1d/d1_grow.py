"""color_r1d d1: grow the brows and the moustache over EVERY sculpted hair strand (owner circles on r1c, 2026-12-10:
brow outer tail + both inner ends, both moustache corner curls left skin).  Input ../color_r1c/final_r1c.npz.
Strand texture found by SHAPE: fine band-pass relief bp = H - gauss(H, BP_SIG) on a head-frame height map (hmap.grid,
50 px/mm), strand energy E = sqrt(gauss(bp^2, E_SIG)).  Hair strands = dense parallel ridges/grooves: E well above
skin pores.  Threshold per feature from the data: between the skin ring (1.5-3.5 mm from the black) p95 and the
strand median inside the black.  Candidate = E > thr, within GROW mm of the current black, not eye / not the lips
(moustache: lips = smooth surface under the moustache foot; they fail E on their own), component touching the black.
Union with the r1c black (nothing is removed), close 0.3 / fill / open 0.2 / gauss 0.10 like r1c, conforming cut
(pipeline/conforming_cut.split on the SDF), only skin faces turn black.  r1c's moustache lip guard is DROPPED.
out: final_r1d.npz, work/d1.json, work/d1_<feature>.jpg (H | E | old (orange) / new (red) contours)
usage: d1_grow.py [BP_SIG=0.25] [E_SIG=0.2]"""
import sys, json, time, os
from pathlib import Path
HD = Path(__file__).resolve().parent
sys.path.insert(0, str(HD.parent / "color_r1"))
import numpy as np, job  # noqa: E402
sys.path.insert(0, str(job.H / "tools"))
import hmap  # noqa: E402
import meshops  # noqa: E402
from pipeline import conforming_cut as CC  # noqa: E402
from scipy import ndimage as ndi  # noqa: E402
from scipy.sparse import coo_matrix  # noqa: E402
from scipy.sparse.csgraph import connected_components  # noqa: E402
import cv2  # noqa: E402

W = HD / "work"; W.mkdir(exist_ok=True)
SK, BK, WH, RD = range(4)
PPM = 50
BP_SIG = float(os.environ.get("BP_SIG", "0.25")); E_SIG = float(os.environ.get("E_SIG", "0.2"))
MODE = os.environ.get("MODE", "tophat"); TH_R = float(os.environ.get("TH_R", "0.2"))
DRY = os.environ.get("DRY", "0") == "1"
GROW = float(os.environ.get("GROW", "2.2")); TMIX = float(os.environ.get("TMIX", "0.5"))
# try 1 (TMIX 0.5 everywhere): circles 4/5 kept 0.55/0.61 mm2 of strand texture on skin (curl strands fade: lower
# amplitude), circle 1 a lower strand row.  Tail + moustache now 0.3 (still >= skin p95).
TMIX_T = float(os.environ.get("TMIX_T", "0.3")); TMIX_M = float(os.environ.get("TMIX_M", "0.3"))
OUTN = os.environ.get("OUT", "final_r1d.npz")
t00 = time.time(); info = {"params": {"tmix_tail": TMIX_T, "tmix_moustache": TMIX_M, "mode": MODE, "tophat_r_mm": TH_R, "bp_sigma_mm": BP_SIG, "energy_sigma_mm": E_SIG, "grow_mm": GROW, "thr_mix": TMIX}}
z = np.load(HD.parent / "color_r1c/final_r1c.npz")
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
PAR = z["parent"].astype(np.int64); PROT = z["protect"].astype(bool); KIND = z["kind"].astype(np.int64)
ORIG = np.arange(len(F))
L0 = L.copy()
h = job.head(); o, eu, ev, en = h["origin"], h["right"], h["up"], h["normal"]


def abh(P):
    q = P - o
    return q @ eu, q @ ev, q @ en


def sdf(m, ppm):
    return (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / ppm


def disk(r_px):
    r = int(np.ceil(r_px)); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    return xx ** 2 + yy ** 2 <= r_px ** 2


def in_zone(P, g, zone, depth):
    hm = hmap.sample(np.where(np.isfinite(g["h"]), g["h"], -99), g, P, -99)
    _, _, hP = abh(P)
    return (hmap.sample(zone.astype(float), g, P, 0.0) > 0.5) & (hP > hm - depth) & ((P - o) @ en > -8)


def cut(S, g, zone, depth):
    global V, F, L, PAR, PROT, KIND, ORIG
    vm = in_zone(V, g, zone, depth)
    sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S, g, V[vm], 9.0)
    V, F, arrs, n = CC.split(V, F, sv, [L, PAR, PROT, KIND, ORIG])
    L, PAR, PROT, KIND, ORIG = arrs
    return int(n)


def mesh_ok():
    _, _, cnt = meshops.unique_edges(F, len(V))
    return {"faces": int(len(F)), "open": int((cnt == 1).sum()), "nonmanifold": int((cnt > 2).sum())}


def energy(g):
    ok = g["fid"] >= 0
    H = np.where(ok, g["h"], np.nan)
    Hf = np.where(ok, H, np.nanmedian(H))
    wt = ndi.gaussian_filter(ok.astype(float), BP_SIG * PPM)
    Hs = ndi.gaussian_filter(np.where(ok, Hf, 0.0), BP_SIG * PPM) / np.maximum(wt, 1e-6)
    bp = np.where(ok, Hf - Hs, 0.0)
    if MODE == "tophat":
        # white top-hat: narrow RAISED ridges (strands) stand out, valleys / creases (eye crease, lip line) give ~0
        th = Hf - ndi.grey_opening(Hf, footprint=disk(TH_R * PPM))
        E = ndi.gaussian_filter(np.where(ok, th, 0.0), E_SIG * PPM)
    else:
        E = np.sqrt(ndi.gaussian_filter(bp ** 2, E_SIG * PPM))
    # grazing (silhouette) pixels: height jumps make fake energy; slope > 60 deg -> drop
    gy, gx = np.gradient(Hf, 1.0 / PPM)
    steep = np.hypot(gx, gy) > np.tan(np.radians(60))
    return H, bp, E, ok & ~ndi.binary_dilation(steep, iterations=3)


def vis(x, lo, hi):
    y = np.clip((np.nan_to_num(x, nan=lo) - lo) / max(hi - lo, 1e-9), 0, 1)
    return cv2.cvtColor((y * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)


def grow(kind_id, ab, half, tag, sel_side=None, extra_block=None, tmix=None):
    tmix = TMIX if tmix is None else tmix
    g = hmap.grid(V, F, np.ones(len(F), bool), o, eu, ev, en, ab=ab, half=half, ppm=PPM)
    fid = g["fid"]; fc = np.maximum(fid, 0)
    H, bp, E, okE = energy(g)
    ok = fid >= 0
    A2 = g["a"]
    side = np.ones_like(ok) if sel_side is None else (sel_side * np.nan_to_num(A2) > 0)
    old = ok & (KIND[fc] == kind_id) & side
    eye = ok & (KIND[fc] == 1)
    block = ndi.binary_dilation(eye, structure=disk(0.35 * PPM)) | (ok & (L[fc] == RD)) | (ok & (L[fc] == WH))
    if extra_block is not None:
        block |= extra_block(g)
    d_old = ndi.distance_transform_edt(~old) / PPM
    inner = ndi.binary_erosion(old, structure=disk(0.25 * PPM)) & okE
    otherblack = ok & (L[fc] == BK) & ~old
    ring = (d_old > 1.5) & (d_old < 3.5) & okE & ~block & (L[fc] == SK) & \
        ~ndi.binary_dilation(otherblack, structure=disk(0.5 * PPM))
    e_str = float(np.median(E[inner])); e_sk90, e_sk95, e_sk99 = (float(x) for x in np.percentile(E[ring], [90, 95, 99]))
    thr = max(e_sk95, e_sk90 + tmix * (e_str - e_sk90))
    cand = (E > thr) & okE & ~block & (d_old < GROW) & side
    lb, n = ndi.label(cand | old)
    hit = np.unique(lb[old]); hit = hit[hit > 0]
    grown = np.isin(lb, hit) & ~block
    B = ndi.binary_fill_holes(ndi.binary_closing(grown | old, structure=disk(0.3 * PPM)))
    B = ndi.binary_opening(B, structure=disk(0.2 * PPM))
    lb, n = ndi.label(B)
    keep = np.unique(lb[old]); keep = keep[keep > 0]
    B = np.isin(lb, keep)
    B = (ndi.gaussian_filter((B & ~block).astype(np.float32), 0.10 * PPM) > 0.5) & ok
    B |= old                                     # nothing that r1c made black goes back to skin
    add = B & ~old
    # debug: H | E with old (orange) and new (red) outlines
    Hn = vis(H, np.nanpercentile(H, 2), np.nanpercentile(H, 99.5)); En = vis(E, 0, e_str * 1.6)
    for im in (Hn, En):
        for m, col in ((old, (0, 140, 255)), (B, (0, 0, 255)), (block, (0, 200, 0))):
            cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
            cv2.drawContours(im, cs, -1, col, 1)
    cv2.imwrite(str(W / f"d1_{tag}.jpg"), np.concatenate([Hn, En], 1))
    st = {"energy_strand_median_mm": round(e_str, 4), "energy_skin_p90_p95_p99_mm": [round(e_sk90, 4), round(e_sk95, 4), round(e_sk99, 4)],
          "thr_mm": round(thr, 4), "old_projected_mm2": round(float(old.sum()) / PPM ** 2, 2),
          "new_projected_mm2": round(float(B.sum()) / PPM ** 2, 2), "added_projected_mm2": round(float(add.sum()) / PPM ** 2, 2)}
    return g, B, old, block, add, st


def apply(g, B, old, block, kind_id, tag, sel_side=None):
    S_B = ndi.gaussian_filter(sdf(B, PPM), 0.02 * PPM)
    zone = ndi.binary_dilation(B | old, structure=disk(0.6 * PPM)) & ~block & (g["fid"] >= 0)
    n = cut(S_B, g, zone, 0.9)
    c = V[F].mean(1); a, _, _ = abh(c)
    zf = in_zone(c, g, zone, 0.9)
    if sel_side is not None:
        zf &= sel_side * a > 0
    fe = hmap.sample(S_B, g, V, 9.0)[F].mean(1)
    newb = zf & (fe < 0) & (L == SK)
    A_ = job.areas(V, F)
    L[newb] = BK; PROT[newb] = True; KIND[newb] = kind_id
    return {"cut_faces": n, "skin_to_black_mm2_3d": round(float(A_[newb].sum()), 3)}


# ---------------------------------------------------------------- brows
for side, sg in (("brow_img_left", -1), ("brow_img_right", 1)):
    c = V[F].mean(1); a, b, _ = abh(c); A_ = job.areas(V, F)
    sel = (KIND == 2) & (sg * a > 0)
    ca, cb = float((a[sel] * A_[sel]).sum() / A_[sel].sum()), float((b[sel] * A_[sel]).sum() / A_[sel].sum())
    g, B, old, block, add, st = grow(2, (ca, cb), 8.0, side, sel_side=sg)
    if not DRY:
        st.update(apply(g, B, old, block, 2, side, sel_side=sg))
    st["centre_ab"] = [round(ca, 3), round(cb, 3)]
    info[side] = st; print(side, json.dumps(st), flush=True)

# ---------------------------------------------------------------- turned passes (circle 1 brow tail, circle 5 curl)
# the image-left brow tail wraps round the temple and the image-right moustache curl turns away with the cheek: in the
# head frame both are grazing (> 60 deg, dropped by energy()).  Extra pass in a frame turned DEG about the head up axis
# towards that side (sg -1 = image-left / -a, +1 = image-right / +a), centred on the feature's end.
def turned(kind_id, sg, deg, half, tag, tmix):
    global eu, en
    TD = np.radians(deg)
    o_, eu_, ev_, en_ = o, eu, ev, en
    c = V[F].mean(1); a, b, _ = abh(c)
    tl = (KIND == kind_id) & (sg * a > 0)
    i_end = np.argmax(sg * a[tl]); p_end = c[tl][i_end]
    eu = np.cos(TD) * eu_ - sg * np.sin(TD) * en_; en = np.cos(TD) * en_ + sg * np.sin(TD) * eu_
    q = p_end - o
    g, B, old, block, add, st = grow(kind_id, (float(q @ eu), float(q @ ev)), half, tag, tmix=tmix)
    if not DRY:
        st.update(apply(g, B, old, block, kind_id, tag))
    st["turned_deg"] = round(float(deg) * sg, 1); st["end_head_ab"] = [round(float(a[tl][i_end]), 3), round(float(b[tl][i_end]), 3)]
    info[tag] = st; print(tag, json.dumps(st), flush=True)
    eu, en = eu_, en_


TDEG = float(os.environ.get("TEMPLE_DEG", "45"))
if TDEG > 0:
    turned(2, -1, TDEG, 5.0, "brow_img_left_tail", TMIX_T)

# ---------------------------------------------------------------- moustache (no lip guard)
SC = job.s0()["scale"]
mi = json.load(open(job.JOBD / "intake/measure.json"))["heads"]["person1"]
mL = np.array(mi["mouth"]["left_uv"]) * SC; mR = np.array(mi["mouth"]["right_uv"]) * SC
mc = 0.5 * (mL + mR)
c = V[F].mean(1); a, b, _ = abh(c); A_ = job.areas(V, F)
sel = KIND == 3
ab0 = (float((a[sel] * A_[sel]).sum() / A_[sel].sum()), float((b[sel] * A_[sel]).sum() / A_[sel].sum()) - 1.0)
g, B, old, block, add, st = grow(3, ab0, 13.0, "moustache", tmix=TMIX_M)
if not DRY:
    st.update(apply(g, B, old, block, 3, "moustache"))
st["mouth_corners_ab"] = [mL.round(3).tolist(), mR.round(3).tolist()]
info["moustache"] = st; print("moustache", json.dumps(st), flush=True)
# turned pass for the img-right curl (40 deg about up) added only 0.3 mm2: the curl hangs DOWN over the lip corner, it
# is grazing from below, not from the side.  The owner looks from the BUST FRONT: pass in the bust-front frame
# (en = world -Y, ev = world +Z), the view where the circles were drawn.
def bust_front(kind_id, half, tag, tmix):
    global eu, ev, en
    eu_, ev_, en_ = eu, ev, en
    enW = np.array([0.0, -1.0, 0.0]); evW = np.array([0.0, 0.0, 1.0]); euW = np.cross(evW, enW)
    if euW @ eu_ < 0:
        euW = -euW
    c = V[F].mean(1); A_ = job.areas(V, F); sel = KIND == kind_id
    p = (c[sel] * A_[sel, None]).sum(0) / A_[sel].sum()
    eu, ev, en = euW, evW, enW
    q = p - o
    g, B, old, block, add, st = grow(kind_id, (float(q @ eu), float(q @ ev) - 1.0), half, tag, tmix=tmix)
    if not DRY:
        st.update(apply(g, B, old, block, kind_id, tag))
    st["frame"] = "bust front (world -Y)"
    info[tag] = st; print(tag, json.dumps(st), flush=True)
    eu, ev, en = eu_, ev_, en_


if os.environ.get("BUSTFRONT", "1") == "1":
    bust_front(3, 13.0, "moustache_bust_front", TMIX_M)
# bust-front pass added 0.86 mm2 but the curl strands at the mouth corners stayed skin: they sit on the UNDERSIDE of
# the moustache overhang (slope > 60 deg from the front, work/dbg_c5.png).  Pass from BELOW: head frame tilted
# UNDER_DEG down (camera under the mouth looking up), centred on each moustache end.
def under(kind_id, sg, deg, half, tag, tmix):
    global eu, ev, en
    eu_, ev_, en_ = eu, ev, en
    T = np.radians(deg)
    c = V[F].mean(1); a, b, _ = abh(c)
    tl = (KIND == kind_id) & (sg * a > 0)
    i_end = np.argmax(sg * a[tl]); p_end = c[tl][i_end]
    en = np.cos(T) * en_ - np.sin(T) * ev_; ev = np.cos(T) * ev_ + np.sin(T) * en_
    q = p_end - o
    g, B, old, block, add, st = grow(kind_id, (float(q @ eu), float(q @ ev) - 0.5), half, tag, tmix=tmix)
    if not DRY:
        st.update(apply(g, B, old, block, kind_id, tag))
    st["under_deg"] = deg; st["end_head_ab"] = [round(float(a[tl][i_end]), 3), round(float(b[tl][i_end]), 3)]
    info[tag] = st; print(tag, json.dumps(st), flush=True)
    eu, ev, en = eu_, ev_, en_


UDEG = float(os.environ.get("UNDER_DEG", "40"))
if UDEG > 0:
    under(3, -1, UDEG, 3.5, "moustache_img_left_curl_under", TMIX_M)
    under(3, 1, UDEG, 3.5, "moustache_img_right_curl_under", TMIX_M)
CDEG = float(os.environ.get("CURL_DEG", "0"))
if CDEG > 0:
    turned(3, 1, CDEG, 4.0, "moustache_img_right_curl", TMIX_M)

# ---------------------------------------------------------------- final
if DRY:
    sys.exit(0)
fa, fb, _ = meshops.face_adjacency(F, len(V))
nbod, _ = connected_components(coo_matrix((np.ones(len(fa)), (fa, fb)), shape=(len(F), len(F))), directed=False)
A = job.areas(V, F)
chg = L != L0[ORIG]
info["final"] = {"mesh": mesh_ok(), "bodies": int(nbod), "changed_mm2_total": round(float(A[chg].sum()), 3),
                 "changed_mm2_by_kind": {int(k): round(float(A[chg & (KIND == k)].sum()), 3) for k in range(4)},
                 "label_pct": {job.NAMES[i]: round(float(A[L == i].sum() / A.sum() * 100), 2) for i in range(4)},
                 "seconds": round(time.time() - t00, 1)}
np.savez(HD / OUTN, v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8),
         parent=PAR.astype(np.int32), protect=PROT, kind=KIND.astype(np.uint8), orig=ORIG.astype(np.int32))
json.dump(info, open(W / OUTN.replace("final_r1d", "d1").replace(".npz", ".json"), "w"), indent=1, default=float)
print("final", json.dumps(info["final"]), flush=True)
