"""A17b (from the A17 build): slim spreading tails + hidden back bridges, revolved neck, per-angle ring, key tab moved to the back
(figure_a17.npz, only inside the upper socket). A17 wand closer to the art (owner: "Match wand close to photo"). staff_a5.npz -> staff_a17.npz (+ a17_build.json).
1 ribbons: old short Tripo strip + the A1 rib removed; two red tails (radial fin at the viewer's left, angle RIB_A in the
  a2c frame): inner tail fused to the shaft, outer tail joined to it by a recessed web (front face 0.5 mm back) that
  stops WEB_END above the tails, so only the last ~2.5 mm hang free; swallow-tail V ends, corners rounded r >= 0.6.
2 fit: the 3.3 mm red collar is replaced by a 0.6 mm ring on the landing (same hair-narrowed profile) + a small key
  housing over the figure's tab (notch unchanged: r 2.0-3.35, half width 0.65, 1.35 high). Figure NOT changed.
3 tip: gold teardrop ferrule (neck groove r 1.6, bulb r 2.0 = rod, point with tip radius 0.8), same end t; max r 2.0 so
  it still passes the 4.3 mm sockets on insertion.
4 head: unchanged (see report).
usage (cwd work/): a17_build.py"""
import json, sys, numpy as np, manifold3d as mf
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT))
from pipeline import conforming_cut as CC
G = json.load(open("a2c_frame.json")); m, d, U, B = (np.array(G[k]) for k in ("m", "d", "U", "B"))
T_SEAT, T_TIP, T_GOLD = G["t_seat"], G["t_tip"], G["t_gold"]
RING_H = 0.6; KEY = np.radians(G["tab"]["angle_deg"]); NT = G["notch"]
T_NECK = 53.9          # gold neck flare starts at t 54.0 (probe); full-ring cut below, wedge cut above
RIB_A = 120.0          # deg in the U/B frame: 120 = -x = viewer's left in the front view
RIB_TOP = 54.6  # (A17b: shaft top)         # ribbons start inside the neck flare (r 3.1 at t 54.5-56)
SHAFT_R = 2.25
mf.set_circular_segments(96)
FR = np.c_[U, B, d]
def xf(man, t=0.0): return man.transform(np.c_[U, B, d, m + t * d])
z = dict(np.load("staff_a5.npz")); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64)
L0, K0, RGB0, PAR0 = z["l"].astype(np.int16), z["kind"].astype(np.int8), z["rgb"], z["parent"]
staff = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32), face_id=np.arange(len(F), dtype=np.uint32)))
print("staff_a5 (A17b base) status", staff.status(), "bodies", len(staff.decompose()), "vol %.1f" % staff.volume())
ORIG = None
TAGS = {}
def reg(man, tag):
    man = man.as_original(); TAGS[man.original_id()] = tag; return man
# ---------- cuts: collar + notch + rib + old ribbon (full ring below the neck), old ribbon in the wedge above
def annulus(r_in, r_out, t0, t1):
    return xf(mf.Manifold.cylinder(t1 - t0, r_out, r_out, 96) - mf.Manifold.cylinder(t1 - t0 + 0.2, r_in, r_in, 96).translate((0, 0, -0.1)), t0)
cutA = annulus(2.03, 20, T_SEAT - 0.6, T_NECK)
wedge_pts = [(0, 0)] + [(25 * np.cos(np.radians(a)), 25 * np.sin(np.radians(a))) for a in np.linspace(60, 200, 15)]
# neck profile from the sectors outside the ribbon wedge (r95 per 0.25 mm)
pv5 = V - m; t5 = pv5 @ d; r5 = np.hypot(pv5 @ U, pv5 @ B); a5 = np.degrees(np.arctan2(pv5 @ B, pv5 @ U)); ow = (a5 < 60) | (a5 > 200)
NT0, NT1 = T_NECK - 0.3, 57.6
tn = np.arange(NT0, NT1 + 0.01, 0.25); rn = np.array([np.percentile(r5[ow & (np.abs(t5 - q) < 0.2)], 95) for q in tn]); rn = np.maximum(rn, SHAFT_R)
rn = np.convolve(np.r_[rn[0], rn, rn[-1]], [0.25, 0.5, 0.25], "valid")
print("neck profile r: " + " ".join("%.1f:%.2f" % (a_, b_) for a_, b_ in zip(tn[::2], rn[::2])))
def neckrev(dr):
    pts = [(0.0, 0.0)] + [(float(q + dr), float(h - NT0)) for q, h in zip(rn, tn)] + [(0.0, float(NT1 - NT0))]
    return xf(mf.Manifold.revolve(mf.CrossSection([pts]), 96), NT0)
cutW = xf(mf.Manifold.extrude(mf.CrossSection([wedge_pts]), 57.2 - (T_NECK - 0.1)), T_NECK - 0.1) - neckrev(0.0)
# bottom: everything below T_GOLD goes (rebuilt as the ferrule)
cutT = xf(mf.Manifold.cylinder(20, 6, 6, 96), T_GOLD - 20)
cut = reg(mf.Manifold.batch_boolean([cutA, cutW, cutT], mf.OpType.Add), "cut")
base = staff - cut
# ---------- new shaft section T_SEAT-0.3 .. neck (r 2.25), clean and round
shaft = reg(xf(mf.Manifold.cylinder(RIB_TOP + 0.3 - (T_SEAT - 0.3), SHAFT_R, SHAFT_R, 96), T_SEAT - 0.3), "shaft")

# ================= A17b (owner reference wand_ref_owner.jpg) =================
LEN = 141.94; T_TOP = 88.37
def tf_(frac): return T_TOP - frac * LEN
T_COLLAR = tf_(0.27)                       # gold bottom collar band (about t 50.0)
T_BOW = tf_(0.17)                          # bow knot (about t 64.2)
TAIL_END = (tf_(0.38), tf_(0.40))           # inner / outer tail ends
print("t: collar %.2f bow %.2f tails end %.2f / %.2f" % (T_COLLAR, T_BOW, *TAIL_END))
# --- ring: only where the hand around the landing is at least as high as the seat (back + sides): <= 0.6 mm proud
fz = np.load("figure_a16d.npz"); FV = fz["v"].astype(np.float64) - m
ftv = FV @ d; frv = np.hypot(FV @ U, FV @ B); fav = np.degrees(np.arctan2(FV @ B, FV @ U))
prof = np.array(G["collar_profile"]); AG, allowed = prof[:, 0], prof[:, 1]
ring_ang = []
for a0 in range(-180, 180, 5):
    q = (frv > 4.05) & (frv < 5.2) & (ftv > 18) & (ftv < 29.4) & (fav >= a0) & (fav < a0 + 5)
    if q.any() and ftv[q].max() >= T_SEAT + 1.0: ring_ang.append(a0)      # only behind the 3 mm back wall
ring_ang = np.array(ring_ang); print("ring sectors (deg):", ring_ang.min(), "..", ring_ang.max(), len(ring_ang))
RING_H = 0.6
pieces = []
for a0 in ring_ang:
    gg = np.linspace(a0 - 0.5, a0 + 5.5, 5); rr = np.interp(gg, np.r_[AG - 360, AG, AG + 360], np.r_[allowed] * 3 if False else np.r_[allowed, allowed, allowed])
    pts = [(0.0, 0.0)] + [(q * np.cos(np.radians(g)), q * np.sin(np.radians(g))) for g, q in zip(gg, rr)]
    pieces.append(mf.Manifold.extrude(mf.CrossSection([pts]), RING_H))
ring = reg(xf(mf.Manifold.batch_boolean(pieces, mf.OpType.Add), T_SEAT), "ring")
# --- key: tab moved to the BACK (0 deg, behind the 3 mm hand wall); the ring carries the notch, no housing
KEY_NEW = 0.0
def kbox_at(ang, r0, r1, hw, t0, t1):
    uk = np.cos(np.radians(ang)) * U + np.sin(np.radians(ang)) * B; bk = np.cross(d, uk)
    return mf.Manifold.cube((r1 - r0, 2 * hw, t1 - t0)).translate((r0, -hw, 0)).transform(np.c_[uk, bk, d, m + t0 * d])
TB = G["tab"]
notch = reg(kbox_at(KEY_NEW, NT["r0"] - 0.01, NT["r1"], NT["half_w"], T_SEAT - 0.5, T_SEAT + NT["h"]), "notch")
# --- gold neck: longer, collar band at 0.27
collar = reg(xf(mf.Manifold.revolve(mf.CrossSection([[(0, 0), (2.6, 0), (2.95, 0.35), (2.95, 1.15), (2.6, 1.5), (0, 1.5)]]), 96), T_COLLAR - 0.75), "collar")
# --- bow at T_BOW on the front-left of the neck
BOW_A = 150.0
ab = np.radians(BOW_A); e_b = np.cos(ab) * U + np.sin(ab) * B; zw = np.array([0, 0, 1.0])
q = (np.abs(t5 - T_BOW) < 0.6) & (np.abs(((a5 - BOW_A) + 180) % 360 - 180) < 25); R_NECK = float(np.percentile(r5[q], 90)) if q.any() else 4.0
print("neck radius at the bow: %.2f" % R_NECK)
K0p = m + T_BOW * d + e_b * (R_NECK + 0.5)            # knot centre
side = np.cross(d, e_b); side /= np.linalg.norm(side)  # tangent, horizontal-ish
if side[0] > 0: side = -side                             # side points to the viewer's left (-x)
def ellipsoid(c, ax1, a1, ax2, a2, ax3, a3):
    M = np.c_[ax1 * a1, ax2 * a2, ax3 * a3, c]
    return mf.Manifold.sphere(1.0, 48).transform(M)
knot = ellipsoid(K0p, side, 1.5, d, 1.4, e_b, 1.1)
loops = []
for sg in (+1, -1):
    ang = np.radians(18)
    ax = sg * side * np.cos(ang) + d * np.sin(ang); ax /= np.linalg.norm(ax)
    up = np.cross(e_b, ax); up /= np.linalg.norm(up)
    c = K0p + ax * 4.1 - e_b * 0.2
    loops.append(ellipsoid(c, ax, 4.3, up, 2.0, e_b, 1.0))      # solid loop 8.6 x 4.0 x 2.0
bow = reg(mf.Manifold.batch_boolean([knot] + loops, mf.OpType.Add), "bow")
# --- two tails from the knot, hanging (world -z) and a little out to the viewer's left; V ends; back bridges
H = 1.3
def tail_solid(Ct, Cb, w_top=1.8, w_bot=1.6, notch_h=1.3):
    L_ = np.linalg.norm(Ct - Cb); ldir = (Ct - Cb) / L_
    w = np.cross(ldir, e_b); w /= np.linalg.norm(w); nrm = np.cross(w, ldir)
    if nrm @ e_b < 0: w = -w; nrm = -nrm
    pts = [(-w_bot / 2, 0), (0, notch_h), (w_bot / 2, 0), (w_top / 2, L_), (-w_top / 2, L_)]
    cs = mf.CrossSection([pts]).offset(-0.25, mf.JoinType.Round).offset(0.25, mf.JoinType.Round)
    return mf.Manifold.extrude(cs, H).translate((0, 0, -H / 2)).transform(np.c_[w, ldir, nrm, Cb]), ldir, nrm, L_
def axis_t(p): return float((p - m) @ d)
tails, TL = [], []
for k, (dx, out) in enumerate(((-1.0, 1.5), (1.2, 5.5))):        # inner drifts 1.5 mm, outer 5.5 mm to the viewer's left
    Ct = K0p + side * dx - d * 0.8
    zt = Ct[2]; ze = (m + TAIL_END[k] * d)[2]
    Cb = np.array([Ct[0], Ct[1], ze]) + side * out
    sol, ldir, nrm, L_ = tail_solid(Ct, Cb)
    tails.append(sol); TL.append((Ct, Cb, ldir, nrm, L_))
    print("tail %d: length %.1f, bottom t %.2f, drift from vertical %.1f mm" % (k, L_, axis_t(Cb), out))
tailsM = reg(mf.Manifold.batch_boolean(tails, mf.OpType.Add), "tails")
def capsule(p, q_, r=0.6):
    return mf.Manifold.hull(mf.Manifold.sphere(r, 24).translate(tuple(p)) + mf.Manifold.sphere(r, 24).translate(tuple(q_)))
br, BR = [], []
for k in range(2):
    Ct, Cb, ldir, nrm, L_ = TL[k]
    for v in np.arange(2.0, L_ - 2.5, 5.8):
        P = Cb + ldir * v - nrm * 0.85
        if k == 0:   # inner tail -> shaft / neck
            tq = axis_t(P); Pa = m + tq * d; hz = (P - Pa) - ((P - Pa) @ d) * d; hz /= np.linalg.norm(hz)
            Q = Pa + hz * 1.0
        else:        # outer -> inner tail at the same height
            Ct0, Cb0, l0, n0, L0_ = TL[0]; v0 = (P[2] - Cb0[2]) / l0[2]; Q = Cb0 + l0 * np.clip(v0, 1.0, L0_ - 1) - n0 * 0.85
        br.append(capsule(P, Q)); BR.append((k, float(np.linalg.norm(Q - P)), axis_t(P)))
bridges = reg(mf.Manifold.batch_boolean(br, mf.OpType.Add), "bridges")
print("bridges: %d, lengths %s mm, spacing 5.8 mm" % (len(BR), [round(b[1], 1) for b in BR]))
# --- tip cap: gold cylinder cap with one raised ring (grooves either side), 0.05 of the length, max r 2.0
L_F = 0.05 * LEN; T_CAPTOP = T_TIP + L_F
def r_cap(h):
    if h <= 2.0: return np.sqrt(max(4.0 - (2.0 - h) ** 2, 0.0)) * 0.999
    for g0, g1 in ((3.0, 3.6), (4.6, 5.2)):
        if g0 <= h <= g1: u = (h - g0) / (g1 - g0); return 2.0 - 0.32 * np.sin(u * np.pi)
    return 2.0 if not (3.6 < h < 4.6) else 2.0
hs = np.r_[np.linspace(0, 2.0, 40), np.linspace(2.05, L_F, 120)]
prof_pts = [(0.0, 0.0)] + [(max(r_cap(h), 1e-3), h) for h in hs[1:]] + [(1.99, L_F + 0.6), (0.0, L_F + 0.6)]

fer = reg(xf(mf.Manifold.revolve(mf.CrossSection([prof_pts]), 96), T_TIP), "ferrule")
cutT2 = reg(xf(mf.Manifold.cylinder(20, 6, 6, 96), T_CAPTOP - 20), "cut")
shaft2 = reg(xf(mf.Manifold.cylinder(57.0 - (T_SEAT - 0.3), SHAFT_R, SHAFT_R, 96), T_SEAT - 0.3), "shaft")
new = mf.Manifold.batch_boolean([base - cutT2, shaft2, ring, collar, bow, tailsM, bridges, fer], mf.OpType.Add) - notch
bod = sorted(new.decompose(), key=lambda q_: -q_.volume()); print("bodies %d, dropped vol %.5f" % (len(bod), sum(b.volume() for b in bod[1:])))
new = bod[0]; print("A17b status", new.status(), "vol %.1f genus %d" % (new.volume(), new.genus()))
mg = new.to_mesh(); V2 = np.asarray(mg.vert_properties)[:, :3].astype(np.float64); F2 = np.asarray(mg.tri_verts).astype(np.int64)
ri, ro, fid = np.asarray(mg.run_index), np.asarray(mg.run_original_id), np.asarray(mg.face_id)
run = np.searchsorted(ri[1:], np.arange(len(F2)) * 3, side="right"); oid = ro[run]
fm = ~np.isin(oid, list(TAGS)); tag = np.array([TAGS.get(o, "orig") for o in oid])
KIND = {"cut": 13, "shaft": 13, "ring": 11, "notch": 11, "bow": 10, "tails": 10, "bridges": 14, "collar": 12, "ferrule": 12}
kind = np.zeros(len(F2), np.int8); l = np.full(len(F2), 5, np.int16); par = np.full(len(F2), -1, np.int32)
kind[fm] = K0[fid[fm]]; l[fm] = L0[fid[fm]]; par[fm] = PAR0[fid[fm]]
for k_, v_ in KIND.items(): kind[tag == k_] = v_
cf = V2[F2].mean(1) - m; tf = cf @ d
l[fm & (tf > T_COLLAR) & (tf < 66) & (kind != 0)] = l[fm & (tf > T_COLLAR) & (tf < 66) & (kind != 0)]
gold = (tag == "collar") | ((tag == "cut") & (tf > T_COLLAR)) | ((tag == "shaft") & (tf > T_COLLAR)) | (fm & (tf > T_COLLAR) & (tf < 60) & (L0[np.where(fm, fid, 0)] == 5) & (kind == 1))
l[gold] = 3
sv = (V2 - m) @ d - T_CAPTOP
vsel = np.zeros(len(V2), bool); vsel[F2[np.isin(tag, ["ferrule", "cut"]) & (tf < T_CAPTOP + 2)].ravel()] = True; sv[~vsel] = np.nan
pid = np.arange(len(F2))
V3, F3, arrs, ncut = CC.split(V2, F2, sv, [l, kind, pid]); l3, kind3, pid3 = arrs
tf3 = (V3[F3].mean(1) - m) @ d; tag3 = tag[pid3]
l3[np.isin(tag3, ["ferrule", "cut"]) & (tf3 < T_CAPTOP)] = 3; l3[(tag3 == "ferrule") & (tf3 > T_CAPTOP)] = 5
rgb3 = np.zeros((len(F3), 3), np.uint8); rgb3[:] = (187, 29, 17)
o3 = fm[pid3]; rgb3[o3] = RGB0[fid[pid3[o3]]]
par3 = par[pid3]
E = np.sort(np.r_[F3[:, [0, 1]], F3[:, [1, 2]], F3[:, [2, 0]]], 1); _, cnt = np.unique(E, axis=0, return_counts=True)
print("faces %d, edges not shared by 2: %d, cap cut faces %d" % (len(F3), (cnt != 2).sum(), ncut))
np.savez("staff_a17b.npz", v=V3.astype(np.float32), f=F3.astype(np.int32), l=l3.astype(np.int16), rgb=rgb3, parent=par3, kind=kind3.astype(np.int8))
# ================= figure: key tab from -130 deg to the back (0 deg), inside the upper socket only
FVabs = fz["v"].astype(np.float64); FFi = fz["f"].astype(np.int64)
fman = mf.Manifold(mf.Mesh(vert_properties=FVabs.astype(np.float32), tri_verts=FFi.astype(np.uint32), face_id=np.arange(len(FFi), dtype=np.uint32)))
FT = {}
def regf(man, tg): man = man.as_original(); FT[man.original_id()] = tg; return man
old = regf(kbox_at(TB["angle_deg"], TB["r0"] - 0.1, TB["r1"] + 0.1, TB["half_w"] + 0.1, T_SEAT + 0.0005, T_SEAT + TB["h"] + 0.3), "oldcut")
newtab = regf(kbox_at(KEY_NEW, TB["r0"], TB["r1"], TB["half_w"], T_SEAT - 1.0, T_SEAT + TB["h"]), "tab")
fig = (fman - old) + newtab
fb = sorted(fig.decompose(), key=lambda q_: -q_.volume()); print("figure bodies %d (a16d: check), dropped %.4f mm3" % (len(fb), sum(b.volume() for b in fb[1:])))
fig = fb[0]
mg = fig.to_mesh(); FV2 = np.asarray(mg.vert_properties)[:, :3].astype(np.float64); FF2 = np.asarray(mg.tri_verts).astype(np.int64)
ri, ro, ffid = np.asarray(mg.run_index), np.asarray(mg.run_original_id), np.asarray(mg.face_id)
run = np.searchsorted(ri[1:], np.arange(len(FF2)) * 3, side="right"); foid = ro[run]; ffm = ~np.isin(foid, list(FT))
fl = np.zeros(len(FF2), np.int16); fk = np.full(len(FF2), 6, np.int8); fr_ = np.tile(np.array([205, 140, 95], np.uint8), (len(FF2), 1)); fp = np.full(len(FF2), -1, np.int32)
fl[ffm] = fz["l"][ffid[ffm]]; fk[ffm] = fz["kind"][ffid[ffm]]; fr_[ffm] = fz["rgb"][ffid[ffm]]; fp[ffm] = fz["parent"][ffid[ffm]]
fk[foid == newtab.original_id()] = 8
np.savez("figure_a17.npz", v=FV2.astype(np.float32), f=FF2.astype(np.int32), l=fl, rgb=fr_, parent=fp, kind=fk)
E = np.sort(np.r_[FF2[:, [0, 1]], FF2[:, [1, 2]], FF2[:, [2, 0]]], 1); _, cnt = np.unique(E, axis=0, return_counts=True)
PS = m + T_SEAT * d
def lab_area(Vv, Ff, Ll):
    c = Vv[Ff].mean(1); far = np.linalg.norm(c - PS, axis=1) > 6.0
    ar = np.linalg.norm(np.cross(Vv[Ff[:, 1]] - Vv[Ff[:, 0]], Vv[Ff[:, 2]] - Vv[Ff[:, 0]]), axis=1) / 2
    return far.sum(), {int(k): round(float(ar[far & (Ll == k)].sum()), 4) for k in np.unique(Ll)}
n0, A0 = lab_area(fz["v"].astype(float), fz["f"].astype(np.int64), fz["l"]); n1, A1 = lab_area(FV2, FF2, fl)
# per-face label diff outside the sphere: match far faces by centroid
from scipy.spatial import cKDTree
c0 = fz["v"].astype(float)[fz["f"]].mean(1); c1 = FV2[FF2].mean(1)
f0 = np.linalg.norm(c0 - PS, axis=1) > 6; f1 = np.linalg.norm(c1 - PS, axis=1) > 6
dd, ii = cKDTree(c0[f0]).query(c1[f1]); mt = dd < 1e-4; diff = int((fz["l"][f0][ii][mt] != fl[f1][mt]).sum()); unmatched = int((dd > 1e-4).sum())
print("figure_a17: faces %d (a16d %d), open edges %d; outside 6 mm sphere: faces %d vs %d, label diff %d faces, unmatched %d; label areas equal: %s" % (
    len(FF2), len(fz["f"]), int((cnt != 2).sum()), n1, n0, diff, unmatched, A0 == A1))
# ================= checks vs figure_a17
FV = FV2 - m
ov = mf.Manifold.batch_boolean([new, fig], mf.OpType.Intersect).volume()
def sweep(VS):
    pS = VS - m; tS = pS @ d; xS = pS @ U; yS = pS @ B; g = 0.25
    sel = tS > T_SEAT - 0.01
    key = lambda x, y: (np.floor(x / g).astype(np.int64) * 100000 + np.floor(y / g).astype(np.int64))
    ks = key(xS[sel], yS[sel]); o = np.argsort(ks); ks, tmin = ks[o], tS[sel][o]
    uk, st = np.unique(ks, return_index=True); tlow = np.minimum.reduceat(tmin, st)
    kf = key(FV @ U, FV @ B); tF = FV @ d
    pos = np.searchsorted(uk, kf); ok = pos < len(uk); ok[ok] = uk[pos[ok]] == kf[ok]
    blk = np.zeros(len(FV), bool); blk[ok] = tF[ok] > tlow[pos[ok]] + 0.05
    xg, yg = np.floor((FV @ U) / g).astype(np.int64), np.floor((FV @ B) / g).astype(np.int64); inner = blk.copy()
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            k2 = (xg + dx) * 100000 + (yg + dy); p2 = np.searchsorted(uk, k2); o2 = p2 < len(uk); o2[o2] = uk[p2[o2]] == k2[o2]; inner &= o2
    return int(blk.sum()), int(inner.sum())
sw5 = sweep(V); sw = sweep(V3)
info = dict(t_collar=T_COLLAR, t_bow=T_BOW, tail_end=TAIL_END, tails=[(round(float(x[4]), 2)) for x in TL], bridges=BR, ring_sectors=[int(ring_ang.min()), int(ring_ang.max())],
            overlap_mm3=float(ov), sweep_a5_vs_a16d=sw5, sweep_a17b_vs_fig_a17=sw, faces=int(len(F3)), open_edges=int((cnt != 2).sum()), staff_len=float(((V3 - m) @ d).max() - ((V3 - m) @ d).min()),
            fig_label_diff_outside_6mm=diff, fig_unmatched_outside=unmatched)
print(json.dumps(info))
json.dump(info, open("a17b_build.json", "w"), indent=1)
