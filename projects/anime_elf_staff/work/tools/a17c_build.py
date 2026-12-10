"""A17c (from the A17b build): U crescent cradling the orb, flat bow, free wide tails, no bridges. A17b: slim spreading tails + hidden back bridges, revolved neck, per-angle ring, key tab moved to the back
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
# ================= A17c: new crescent (U cradle), flat bow, free-hanging wide tails (no bridges)
o_ = json.load(open("a5_orb.json")); O = np.array(o_["centre"]); R_ORB = float(o_["R"])
T_NTOP = 62.8                                         # neck top (rings end ~62.5)
N_TOP = m + T_NTOP * d
up_c = O - N_TOP; up_c /= np.linalg.norm(up_c)
lat0 = np.array([-1.0, 0, 0]); e_lat = lat0 - (lat0 @ up_c) * up_c; e_lat /= np.linalg.norm(e_lat)   # viewer's left
n_c = np.cross(e_lat, up_c); n_c /= np.linalg.norm(n_c)                                               # crescent plane normal
print("orb t %.2f, crescent axis tilt from the staff axis %.1f deg, plane normal %s (front = -y)" % ((O - m) @ d, np.degrees(np.arccos(up_c @ d)), n_c.round(3)))
# remove the old crescent + stem above the neck top, keep the orb (sphere R + 0.06)
cutC = reg(xf(mf.Manifold.cylinder(60, 30, 30, 96), T_NTOP) - mf.Manifold.sphere(R_ORB + 0.06, 128).translate(tuple(O)), "cut")
# crescent: tapered round tube along an arc centred above the orb centre, horns up (left higher)
RC, LIFT = 9.9, 1.4
CC_ = O + up_c * LIFT
TH_L, TH_R = 156.0, 118.0                              # horn sweep from the bottom (deg); left horn higher
def arc_pt(phi): return CC_ + RC * (-np.cos(phi) * up_c + np.sin(phi) * e_lat)
def horn(theta_deg):
    th = np.radians(theta_deg); L_ = RC * abs(th); n_ = 60
    ph = np.linspace(0, th, n_ + 1); s_ = np.abs(ph) * RC
    rad = np.where(s_ < L_ - 3.0, 1.75 - (1.75 - 1.28) * s_ / (L_ - 3.0), 1.28 - (1.28 - 0.5) * (s_ - (L_ - 3.0)) / 3.0)
    sph = [mf.Manifold.sphere(float(r_), 32).translate(tuple(arc_pt(p_))) for p_, r_ in zip(ph, rad)]
    return mf.Manifold.batch_boolean([mf.Manifold.hull(sph[i] + sph[i + 1]) for i in range(n_)], mf.OpType.Add), L_, rad
hL, LL, radL = horn(TH_L); hR, LR, radR = horn(-TH_R)
bot = arc_pt(0.0)
stem = mf.Manifold.hull(mf.Manifold.sphere(2.0, 48).translate(tuple(N_TOP - up_c * 1.0)) + mf.Manifold.sphere(1.9, 48).translate(tuple(bot)))
ostem = mf.Manifold.hull(mf.Manifold.sphere(1.4, 32).translate(tuple(O - up_c * (R_ORB - 0.8))) + mf.Manifold.sphere(1.4, 32).translate(tuple(bot)))
cres = reg(mf.Manifold.batch_boolean([hL, hR, stem, ostem], mf.OpType.Add), "crescent")
ext = [arc_pt(np.radians(a_)) for a_ in np.linspace(-TH_R, TH_L, 200)]
w_c = max(((p_ - O) @ e_lat) for p_ in ext) + 1.75 - min(((p_ - O) @ e_lat) for p_ in ext) + 1.75
print("crescent: arc R %.1f, horns L %.1f mm / R %.1f mm, tube dia 3.5 -> 2.56 at 3 mm from the tip -> tip r 0.5; width ~%.1f mm = %.2f x orb dia; tips t %.1f / %.1f" % (
    RC, LL, LR, w_c, w_c / (2 * R_ORB), (arc_pt(np.radians(TH_L)) - m) @ d, (arc_pt(np.radians(-TH_R)) - m) @ d))
# bow: round knot + two flat chamfered loops spreading sideways, in the crescent plane (prints flat with it)
T_BOW = tf_(0.17)
Pk = m + T_BOW * d; Pk = Pk + up_c * 0 
rk = 2.2                                                # knot radius; the stem / neck is ~r 2 here
K0p = Pk - n_c * (2.0 + 0.9)                            # in front of the neck (n_c sign checked below)
if (K0p - m) @ np.array([0, 1.0, 0]) - (Pk - m) @ np.array([0, 1.0, 0]) > 0: K0p = Pk + n_c * 2.9; n_f = n_c
else: n_f = -n_c                                        # n_f = toward the viewer
knot = mf.Manifold.sphere(rk, 64).translate(tuple(K0p))
def loop(sg):
    ang = np.radians(10); ax = sg * e_lat * np.cos(ang) + up_c * np.sin(ang); ax /= np.linalg.norm(ax); up_ = np.cross(n_f, ax)
    a_, b_ = 4.8, 2.4
    e1 = mf.CrossSection.circle(1.0, 64).scale((a_, b_)); e2 = mf.CrossSection.circle(1.0, 64).scale((a_ - 0.35, b_ - 0.35))
    sl = mf.Manifold.hull(mf.Manifold.extrude(e1, 1.6).translate((0, 0, -0.8)) + mf.Manifold.extrude(e2, 2.2).translate((0, 0, -1.1)))
    c_ = K0p + ax * (a_ + 0.3)
    return sl.transform(np.c_[ax, up_, np.cross(ax, up_), c_])
bow = reg(mf.Manifold.batch_boolean([knot, loop(+1), loop(-1)], mf.OpType.Add), "bow")
neck_w = 7.0
bow_w = 2 * (4.8 * 2 + 0.3) * np.cos(np.radians(10))
print("bow: knot r %.1f, loops 9.6 x 4.8, 1.6-2.2 thick (chamfered), overall %.1f mm = %.1f x the ~7 mm neck" % (rk, bow_w, bow_w / neck_w))
# tails: wide flat ribbons hanging free from the knot (top 5 mm buried), S-curve + slight twist, V end, no bridges
TW, TH_, TN = 3.2, 1.5, 3.0
def tail_c(len_, drift, sgn, n_seg=90, back=0.0):
    top = K0p + e_lat * sgn + np.array([0, 0, 1.0]) * 2.0 - n_f * back
    sl, frames = [], []
    for i in range(n_seg + 1):
        u = i / n_seg; s_ = u * len_
        P = top + np.array([0, 0, -1.0]) * s_ + e_lat * (drift * u + 0.7 * np.sin(2 * np.pi * u))
        w_ = TW + (TN - TW) * u
        tw = np.radians(12 * np.sin(np.pi * u))
        wdir = np.cos(tw) * e_lat + np.sin(tw) * n_f; wdir -= wdir[2] * np.array([0, 0, 1.0]) * 0; wdir /= np.linalg.norm(wdir)
        nd = np.cross(wdir, np.array([0, 0, -1.0])); nd /= np.linalg.norm(nd)
        frames.append((P, wdir, nd, w_))
    for i in range(n_seg):
        pc = []
        for P, wdir, nd, w_ in frames[i:i + 2]:
            for a_ in (-0.5, 0.5):
                for b_ in (-0.5, 0.5): pc.append(P + wdir * a_ * w_ + nd * b_ * TH_)
        sl.append(mf.Manifold.hull_points(np.array(pc)))
    body = mf.Manifold.batch_boolean(sl, mf.OpType.Add)
    # V-notch end: a rounded swallow tail on the last frame, 3 mm long
    P, wdir, nd, w_ = frames[-1]; ld = np.array([0, 0, -1.0])
    pts = [(-w_ / 2, 0.6), (-w_ / 2, -3.0), (0, -1.6), (w_ / 2, -3.0), (w_ / 2, 0.6)]
    cs = mf.CrossSection([pts]).offset(-0.6, mf.JoinType.Round).offset(0.6, mf.JoinType.Round)
    endp = mf.Manifold.extrude(cs, TH_).translate((0, 0, -TH_ / 2)).transform(np.c_[wdir, -ld, np.cross(wdir, -ld), P])
    return body + endp, frames
t1, fr1 = tail_c(25.0, 3.0, -0.6); t2, fr2 = tail_c(28.0, 8.5, 1.2, back=0.7)
tailsM = reg(t1 + t2, "tails")
for k_, fr in enumerate((fr1, fr2)):
    ang_bed = np.degrees(np.arccos(abs(np.mean([f_[2] for f_ in fr], 0) @ n_c / np.linalg.norm(np.mean([f_[2] for f_ in fr], 0)))))
    print("tail %d: length %.1f (+3 notch), buried ~4.2 (2.0 above the knot centre + knot r 2.2) -> free ~%.1f mm, section min %.2f mm2 above the notch, mean angle of the ribbon face to the crescent (bed) plane %.1f deg, bottom t %.1f" % (
        k_, (25.0, 28.0)[k_], (25.0, 28.0)[k_] + 3 - 4.2, TN * TH_, ang_bed, (fr[-1][0] - m) @ d - 3))
bridges = None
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
new = mf.Manifold.batch_boolean([base - cutT2 - cutC, shaft2, ring, collar, cres, bow, tailsM, fer], mf.OpType.Add) - notch
bod = sorted(new.decompose(), key=lambda q_: -q_.volume()); print("bodies %d, dropped vol %.5f" % (len(bod), sum(b.volume() for b in bod[1:])))
new = bod[0]; print("A17c status", new.status(), "vol %.1f genus %d" % (new.volume(), new.genus()))
mg = new.to_mesh(); V2 = np.asarray(mg.vert_properties)[:, :3].astype(np.float64); F2 = np.asarray(mg.tri_verts).astype(np.int64)
ri, ro, fid = np.asarray(mg.run_index), np.asarray(mg.run_original_id), np.asarray(mg.face_id)
run = np.searchsorted(ri[1:], np.arange(len(F2)) * 3, side="right"); oid = ro[run]
fm = ~np.isin(oid, list(TAGS)); tag = np.array([TAGS.get(o, "orig") for o in oid])
KIND = {"cut": 13, "shaft": 13, "ring": 11, "notch": 11, "bow": 15, "tails": 10, "crescent": 16, "collar": 12, "ferrule": 12}
kind = np.zeros(len(F2), np.int8); l = np.full(len(F2), 5, np.int16); par = np.full(len(F2), -1, np.int32)
kind[fm] = K0[fid[fm]]; l[fm] = L0[fid[fm]]; par[fm] = PAR0[fid[fm]]
for k_, v_ in KIND.items(): kind[tag == k_] = v_
cf = V2[F2].mean(1) - m; tf = cf @ d
l[fm & (tf > T_COLLAR) & (tf < 66) & (kind != 0)] = l[fm & (tf > T_COLLAR) & (tf < 66) & (kind != 0)]
gold = (tag == "collar") | (tag == "crescent") | ((tag == "cut") & (tf > T_COLLAR) & (tf < T_NTOP - 0.05)) | ((tag == "shaft") & (tf > T_COLLAR)) | (fm & (tf > T_COLLAR) & (tf < 60) & (L0[np.where(fm, fid, 0)] == 5) & (kind == 1))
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
np.savez("staff_a17c.npz", v=V3.astype(np.float32), f=F3.astype(np.int32), l=l3.astype(np.int16), rgb=rgb3, parent=par3, kind=kind3.astype(np.int8))
# ================= figure_a17 (A17b, unchanged)
fa = np.load("figure_a17.npz"); FV2 = fa["v"].astype(np.float64); FF2 = fa["f"].astype(np.int64)
fig = mf.Manifold(mf.Mesh(vert_properties=FV2.astype(np.float32), tri_verts=FF2.astype(np.uint32)))
diff = unmatched = None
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
info = dict(t_collar=T_COLLAR, t_bow=T_BOW, tail_end=TAIL_END, ring_sectors=[int(ring_ang.min()), int(ring_ang.max())],
            overlap_mm3=float(ov), sweep_a5_vs_a16d=sw5, sweep_a17b_vs_fig_a17=sw, faces=int(len(F3)), open_edges=int((cnt != 2).sum()), staff_len=float(((V3 - m) @ d).max() - ((V3 - m) @ d).min()),
            fig_unchanged='figure_a17.npz (A17b)')
print(json.dumps(info))
json.dump(info, open("a17c_build.json", "w"), indent=1)
