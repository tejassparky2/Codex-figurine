"""A17 wand closer to the art (owner: "Match wand close to photo"). staff_a5.npz -> staff_a17.npz (+ a17_build.json).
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
RIB_TOP = 54.6         # ribbons start inside the neck flare (r 3.1 at t 54.5-56)
SHAFT_R = 2.25
mf.set_circular_segments(96)
FR = np.c_[U, B, d]
def xf(man, t=0.0): return man.transform(np.c_[U, B, d, m + t * d])
z = dict(np.load("staff_a5.npz")); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64)
L0, K0, RGB0, PAR0 = z["l"].astype(np.int16), z["kind"].astype(np.int8), z["rgb"], z["parent"]
staff = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32), face_id=np.arange(len(F), dtype=np.uint32)))
print("staff_a5 status", staff.status(), "bodies", len(staff.decompose()), "vol %.1f" % staff.volume())
ORIG = None
TAGS = {}
def reg(man, tag):
    man = man.as_original(); TAGS[man.original_id()] = tag; return man
# ---------- cuts: collar + notch + rib + old ribbon (full ring below the neck), old ribbon in the wedge above
def annulus(r_in, r_out, t0, t1):
    return xf(mf.Manifold.cylinder(t1 - t0, r_out, r_out, 96) - mf.Manifold.cylinder(t1 - t0 + 0.2, r_in, r_in, 96).translate((0, 0, -0.1)), t0)
cutA = annulus(2.03, 20, T_SEAT - 0.6, T_NECK)
wedge_pts = [(0, 0)] + [(25 * np.cos(np.radians(a)), 25 * np.sin(np.radians(a))) for a in np.linspace(60, 200, 15)]
cutW = xf(mf.Manifold.extrude(mf.CrossSection([wedge_pts]), 57.2 - (T_NECK - 0.1)), T_NECK - 0.1) - xf(mf.Manifold.cylinder(8, 3.12, 3.12, 96), T_NECK - 1)
# bottom: everything below T_GOLD goes (rebuilt as the ferrule)
cutT = xf(mf.Manifold.cylinder(20, 6, 6, 96), T_GOLD - 20)
cut = reg(mf.Manifold.batch_boolean([cutA, cutW, cutT], mf.OpType.Add), "cut")
base = staff - cut
# ---------- new shaft section T_SEAT-0.3 .. neck (r 2.25), clean and round
shaft = reg(xf(mf.Manifold.cylinder(RIB_TOP + 0.3 - (T_SEAT - 0.3), SHAFT_R, SHAFT_R, 96), T_SEAT - 0.3), "shaft")
# ---------- ring + key housing (depth stop + key), notch as A2c
prof = np.array(G["collar_profile"]); AG, allowed = prof[:, 0], prof[:, 1]
aa = np.arange(-180, 180, 2.5); ra = np.interp(aa, np.r_[AG - 360, AG, AG + 360], np.r_[allowed, allowed, allowed])
ring = reg(xf(mf.Manifold.extrude(mf.CrossSection([[(q * np.cos(np.radians(g)), q * np.sin(np.radians(g))) for g, q in zip(aa, ra)]]), RING_H), T_SEAT), "ring")
UK = np.cos(KEY) * U + np.sin(KEY) * B; BK = np.cross(d, UK)
def kbox(r0, r1, hw, t0, t1):
    return mf.Manifold.cube((r1 - r0, 2 * hw, t1 - t0)).translate((r0, -hw, 0)).transform(np.c_[UK, BK, d, m + t0 * d])
KH_TOP = T_SEAT + NT["h"] + 0.5
house = mf.Manifold.hull(kbox(1.9, 3.85, 1.25, T_SEAT, T_SEAT + NT["h"]) + kbox(1.9, 3.7, 1.05, KH_TOP - 0.01, KH_TOP))
house = reg(house, "house")
notch = reg(kbox(NT["r0"] - 0.01, NT["r1"], NT["half_w"], T_SEAT - 0.5, T_SEAT + NT["h"]), "notch")
# ---------- ribbons: 2D profile in (s = radial along e_out, t), extruded along the fin normal
a = np.radians(RIB_A); e_out = np.cos(a) * U + np.sin(a) * B; n_fr = np.cross(d, e_out)     # n_fr = front (-y)
H = 1.3                                   # tail thickness
def tail(s_in_top, w_top, s_in_bot, w_bot, t_top, t_bot, notch_h=1.6):
    sb0, sb1 = s_in_bot, s_in_bot + w_bot; mid = (sb0 + sb1) / 2
    pts = [(s_in_top, t_top), (sb0, t_bot), (mid, t_bot + notch_h), (sb1, t_bot), (s_in_top + w_top, t_top)]
    cs = mf.CrossSection([pts])
    return cs.offset(-0.6, mf.JoinType.Round).offset(0.6, mf.JoinType.Round)
def sheet(cs, n0, n1):    # cs in (s, t) -> solid between n0 and n1 along n_fr
    ex = mf.Manifold.extrude(cs, n1 - n0).translate((0, 0, n0))
    # local x = s -> e_out, local y = t -> d, local z = n -> -n_fr would be right handed: (e_out, d, -n_fr)
    M = np.c_[e_out, d, -n_fr, m]
    return ex.transform(M)
# figure clearance: the ribbons hang beside the upper fist only where no hand is there (probe: no hand at 60-150 deg)
fz = np.load("figure_a16d.npz"); FV = fz["v"].astype(np.float64) - m
fs, ft, fn = FV @ e_out, FV @ d, FV @ n_fr
near = (np.abs(fn) < 2.0) & (fs > 1.0) & (fs < 9.5) & (ft < RIB_TOP) & (ft > 0)
T_BOT = float(ft[near].max() + 0.8) if near.any() else 22.0
T_BOT = max(T_BOT, 22.0)
print("figure top under the ribbon footprint: %.2f -> ribbon ends at t %.2f" % (T_BOT - 0.8, T_BOT))
# inner tail B: fused to the shaft (root inside r 2.25), outer edge 4.0 -> 4.5; outer tail A: 4.6..6.6 at the top -> 5.3..7.7 at the bottom
csB = tail(1.4, 2.6, 1.4, 3.1, RIB_TOP, T_BOT + 0.6, 2.4)
csA = tail(4.3, 2.1, 5.1, 2.5, RIB_TOP, T_BOT, 2.4)
WEB_END = T_BOT + 3.2
web_pts = [(3.6, RIB_TOP), (3.6, WEB_END), (5.5, WEB_END), (4.6, RIB_TOP)]
csW = mf.CrossSection([web_pts])
tB = reg(sheet(csB, -H / 2, H / 2), "ribB"); tA = reg(sheet(csA, -H / 2, H / 2), "ribA")
web = reg(sheet(csW, -H / 2, -H / 2 + 0.8), "web")              # back side; front face recessed 0.5 mm
# small gold tie band under the flare: the ribbons tuck into it
tie = reg(xf(mf.Manifold.cylinder(1.1, 3.15, 3.15, 96), RIB_TOP - 0.35), "tie")
# ---------- ferrule: revolve profile (r, t-T_TIP)
L_F = T_GOLD - T_TIP
tt = np.linspace(0, L_F, 200)
def r_of(h):        # h = height above the tip end
    rt = 0.8
    if h <= rt: return np.sqrt(max(rt * rt - (rt - h) ** 2, 0.0))
    hb = 3.6                                              # bulb max height
    if h <= hb:                                            # point: from the tip circle up to the bulb, convex
        u = (h - rt) / (hb - rt); return rt + (2.0 - rt) * np.sin(u * np.pi / 2) ** 0.9
    hg0, hg1 = 4.3, L_F                                    # groove between bulb and rod
    if h <= hg0: return 2.0
    u = (h - hg0) / (hg1 - hg0); return 2.0 - 0.42 * np.sin(u * np.pi) ** 1.5
hs = np.r_[np.linspace(0, 0.8, 30), np.linspace(0.85, L_F, 160)]
prof_pts = [(0.0, 0.0)] + [(max(r_of(h), 1e-3), h) for h in hs[1:]] + [(1.99, L_F), (1.99, L_F + 0.6), (0.0, L_F + 0.6)]
fer = reg(xf(mf.Manifold.revolve(mf.CrossSection([prof_pts]), 96), T_TIP), "ferrule")
new = mf.Manifold.batch_boolean([base, shaft, ring, house, tB, tA, web, tie, fer], mf.OpType.Add) - notch
bod = new.decompose(); bod = sorted(bod, key=lambda q: -q.volume()); print("dropped zero-volume slivers: %d (total vol %.5f)" % (len(bod) - 1, sum(b.volume() for b in bod[1:]))); new = bod[0]; print("A17 status", new.status(), "bodies", len(bod), "vol %.1f" % new.volume(), "genus", new.genus())
# ---------- back to npz with labels
mg = new.to_mesh(); V2 = np.asarray(mg.vert_properties)[:, :3].astype(np.float64); F2 = np.asarray(mg.tri_verts).astype(np.int64)
ri, ro, fid = np.asarray(mg.run_index), np.asarray(mg.run_original_id), np.asarray(mg.face_id)
run = np.searchsorted(ri[1:], np.arange(len(F2)) * 3, side="right"); oid = ro[run]
fm = ~np.isin(oid, list(TAGS))
tag = np.array([TAGS.get(o, "?") for o in oid])
KIND = {"cut": 13, "shaft": 13, "ring": 11, "house": 11, "notch": 11, "ribB": 10, "ribA": 10, "web": 10, "tie": 12, "ferrule": 12}
kind = np.zeros(len(F2), np.int8); l = np.full(len(F2), 5, np.int16); rgb = np.tile(np.array([187, 29, 17], np.uint8), (len(F2), 1)); par = np.full(len(F2), -1, np.int32)
kind[fm] = K0[fid[fm]]; l[fm] = L0[fid[fm]]; rgb[fm] = RGB0[fid[fm]]; par[fm] = PAR0[fid[fm]]
for k_, v_ in KIND.items(): kind[tag == k_] = v_
cf = V2[F2].mean(1) - m; tf = cf @ d
gold = np.isin(tag, ["tie"]) | ((tag == "cut") & (tf > T_NECK - 0.05)) | (np.isin(tag, ["shaft"]) & (tf > RIB_TOP + 0.2))
l[gold] = 3; rgb[gold] = (230, 175, 40)
# ferrule: conforming cut at T_GOLD (gold below, red above, on the ferrule + cut faces only)
sv = (V2 - m) @ d - T_GOLD
vsel = np.zeros(len(V2), bool); vsel[F2[np.isin(tag, ["ferrule", "cut"]) & (tf < T_GOLD + 2)].ravel()] = True
sv[~vsel] = np.nan
pid = np.arange(len(F2))
V3, F3, arrs, ncut = CC.split(V2, F2, sv, [l, kind, pid]); l3, kind3, pid3 = arrs
tf3 = (V3[F3].mean(1) - m) @ d; tag3 = tag[pid3]
fg = np.isin(tag3, ["ferrule", "cut"]) & (tf3 < T_GOLD); l3[fg] = 3
l3[np.isin(tag3, ["ferrule"]) & (tf3 > T_GOLD)] = 5
rgb3 = rgb[pid3].copy(); rgb3[l3 == 3] = (230, 175, 40); rgb3[l3 == 5] = (187, 29, 17)
par3 = par[pid3]
E = np.sort(np.r_[F3[:, [0, 1]], F3[:, [1, 2]], F3[:, [2, 0]]], 1); _, cnt = np.unique(E, axis=0, return_counts=True)
print("faces %d, edges not shared by 2 faces: %d, conforming cut faces %d" % (len(F3), (cnt != 2).sum(), ncut))
np.savez("staff_a17.npz", v=V3.astype(np.float32), f=F3.astype(np.int32), l=l3.astype(np.int16), rgb=rgb3, parent=par3, kind=kind3.astype(np.int8))
# ---------- checks: figure overlap, insertion sweep, lengths
fman = mf.Manifold(mf.Mesh(vert_properties=fz["v"].astype(np.float32), tri_verts=fz["f"].astype(np.uint32)))
ov = mf.Manifold.batch_boolean([new, fman], mf.OpType.Intersect).volume()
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
print("insertion sweep (raw, inside footprint): staff_a5 %s, staff_a17 %s" % (sweep(V), sweep(V3)))
pS = V3 - m; tS = pS @ d; xS = pS @ U; yS = pS @ B; g = 0.25
sel = tS > T_SEAT - 0.01
key = lambda x, y: (np.floor(x / g).astype(np.int64) * 100000 + np.floor(y / g).astype(np.int64))
ks = key(xS[sel], yS[sel]); o = np.argsort(ks); ks, tmin = ks[o], tS[sel][o]
uk, st = np.unique(ks, return_index=True); tlow = np.minimum.reduceat(tmin, st)
kf = key(FV @ U, FV @ B); tF = FV @ d
pos = np.searchsorted(uk, kf); ok = pos < len(uk); ok[ok] = uk[pos[ok]] == kf[ok]
blk = np.zeros(len(FV), bool); blk[ok] = tF[ok] > tlow[pos[ok]] + 0.05
rb = np.hypot((FV @ U)[blk], (FV @ B)[blk]); ab = np.degrees(np.arctan2((FV @ B)[blk], (FV @ U)[blk]))
info = dict(t_bot=T_BOT, rib_top=RIB_TOP, rib_len=RIB_TOP - T_BOT, web_end=WEB_END, staff_len=float(tS.max() - tS.min()), t_min=float(tS.min()), t_max=float(tS.max()),
            overlap_mm3=float(ov), sweep_hits=int(blk.sum()), sweep_hits_r_gt_4_2=int((rb > 4.2).sum()), bodies=len(bod), open_edges=int((cnt != 2).sum()), faces=int(len(F3)),
            ring_h=RING_H, house_top_above_seat=KH_TOP - T_SEAT)
print(json.dumps(info))
if blk.any(): print("sweep hits r %.2f..%.2f, angles %s" % (rb.min(), rb.max(), np.unique(np.round(ab / 10) * 10).tolist()))
json.dump(info, open("a17_build.json", "w"), indent=1)
if len(bod) > 1:
    for b in sorted(bod, key=lambda q: -q.volume())[:12]:
        bb = np.array(b.bounding_box()); cc = (bb[:3] + bb[3:]) / 2 - m; t_ = cc @ d
        print("  body vol %.4f t %.2f r %.2f ang %.0f" % (b.volume(), t_, np.hypot(cc @ U, cc @ B), np.degrees(np.arctan2(cc @ B, cc @ U))))
