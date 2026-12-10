"""A17f: INVERTED KEY (owner: no skin nub above the upper fist): the figure tab is removed and a slot is cut into the landing
(figure_a17f.npz, only inside a 6 mm sphere); the staff carries a red key tab under the shaft shoulder that drops into it.
Otherwise as A17e (copy of a17d_build): Blender parts (a17q_parts/*.stl, tools/a17d_wand.py) -> one watertight staff, labels by part (gold 3 / red 5),
key notch at the back (0 deg, matches the figure_a17 tab), fit checks vs figure_a17 -> staff_a17q.npz + a17q_build.json"""
import json, numpy as np, manifold3d as mf
G = json.load(open("a2c_frame.json")); m, d, U, B = (np.array(G[k]) for k in ("m", "d", "U", "B")); T_SEAT = G["t_seat"]; NT = G["notch"]
P = json.load(open("a17q_parts/parts.json"))
def read_stl(p):
    b = open(p, "rb").read(); n = np.frombuffer(b, "<u4", 1, 80)[0]
    rec = np.frombuffer(b, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), n, 84)
    T = rec["v"].reshape(-1, 3).astype(np.float64); key = np.round(T / 1e-5).astype(np.int64)
    u, inv = np.unique(key, axis=0, return_inverse=True); V = np.zeros((len(u), 3)); V[inv.ravel()] = T
    F = inv.reshape(-1, 3); F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    return mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32)))
TAG = {}; gold, red = [], []
for name, col in P.items():
    s = read_stl(f"a17q_parts/{name}.stl").as_original()
    if s.status() != mf.Error.NoError or s.volume() <= 0: print("BAD part", name, s.status(), s.volume())
    TAG[s.original_id()] = (name, col); (gold if col == "gold" else red).append(s)
tails = mf.Manifold.batch_boolean([s_ for s_ in red if TAG[s_.original_id()][0].startswith("tail")], mf.OpType.Add)
g = mf.Manifold.batch_boolean(gold, mf.OpType.Add)    # A17i: plain union, no pocket (pocket walls coincide with the gold surface -> zero-thickness slivers at every red/gold joint); face labels are the same
r = mf.Manifold.batch_boolean(red, mf.OpType.Add)
uk = np.cos(0.0) * U + np.sin(0.0) * B; bk = np.cross(d, uk)
def kbox(r0, r1, hw, t0, t1): return mf.Manifold.cube((r1 - r0, 2 * hw, t1 - t0)).translate((r0, -hw, 0)).transform(np.c_[uk, bk, d, m + t0 * d])
KT = dict(r0=1.9, r1=3.05, half_w=0.5, t0=T_SEAT - 1.0, t1=T_SEAT + 0.02)       # staff key tab (top flush with the landing: nothing red pokes up) (engages 1.0 mm below the landing)
SLOT = dict(r0=2.0, r1=3.25, half_w=0.65, t0=T_SEAT - 1.15, t1=T_SEAT + 2.5)   # figure slot (0.15 sides/bottom, 0.2 end); also removes the old tab
keytab = kbox(KT["r0"], KT["r1"], KT["half_w"], KT["t0"], KT["t1"]).as_original(); TAG[keytab.original_id()] = ("keytab", "red")
# A17q: the cup HOLDS the moon arc: a cylinder r cup_r rising from the cup lip, kept only within CUP_WRAP of the moon's
# outer arc (outside the circle R_O - CUP_WRAP), so the cup wall climbs in front of and behind the moon and its top
# follows the arc (trimmed by an offset of the moon surface). Gold, unioned with the rest (no pocket: rule 2b).
PRF = json.load(open("a17q_prof.json")); FR = json.load(open("a17d_frame.json")); CUP_WRAP = PRF.get("cup_wrap", 1.2)
O_ = np.array(FR["O"]) + d * PRF["moon_up"]; EL_, UP_, NC_ = (np.array(FR[k]) for k in ("e_lat", "up_c", "n_c"))
cyl_c = mf.CrossSection([[(0.0, PRF["cup_t1"] - 2.0), (PRF["cup_r"] + 0.05, PRF["cup_t1"] - 2.0), (PRF["cup_r"] + 0.05, PRF["cup_t1"] + 4.0), (0.0, PRF["cup_t1"] + 4.0)]])
uk0 = U; bk0 = np.cross(d, uk0)
tall = mf.Manifold.revolve(cyl_c, 160).transform(np.c_[uk0, bk0, d, m])
cc = O_ + UP_ * FR["LIFT"]; HZ = 20.0
inner = mf.Manifold.cylinder(2 * HZ, FR["R_O"] - CUP_WRAP, FR["R_O"] - CUP_WRAP, 360).translate((0, 0, -HZ)).transform(np.c_[EL_, UP_, NC_, cc])
cupw = (tall - inner).as_original(); TAG[cupw.original_id()] = ("cupwall", "gold")
print("cup wall vol %.2f" % cupw.volume())
staff = (g + cupw + r) + keytab
bod = sorted(staff.decompose(), key=lambda q: -q.volume()); print("bodies %d (extra vol %.5f)" % (len(bod), sum(b.volume() for b in bod[1:]))); staff = bod[0]
mg = staff.to_mesh(); V = np.asarray(mg.vert_properties)[:, :3].astype(np.float64); F = np.asarray(mg.tri_verts).astype(np.int64)
ri, ro = np.asarray(mg.run_index), np.asarray(mg.run_original_id); oid = ro[np.searchsorted(ri[1:], np.arange(len(F)) * 3, side="right")]
names = np.array([TAG.get(o, ("?", "red"))[0] for o in oid]); cols = np.array([TAG.get(o, ("?", "red"))[1] for o in oid])
l = np.where(cols == "gold", 3, 5).astype(np.int16); kind = np.zeros(len(F), np.int8)
KIND = {"moon": 16, "cupwall": 18, "boss": 16, "orb": 17, "knot": 15, "loop_L": 15, "loop_R": 15, "tail0": 10, "tail1": 10, "tailroot": 10, "ring": 11, "keytab": 11, "wrap": 15, "strap": 15, "neck": 18, "band0": 18, "band1": 18}
for k_, v_ in KIND.items(): kind[names == k_] = v_
rgb = np.where((l == 3)[:, None], np.array([230, 175, 40], np.uint8), np.array([187, 29, 17], np.uint8)).astype(np.uint8)
E = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, cnt = np.unique(E, axis=0, return_counts=True)
np.savez("staff_a17q.npz", v=V.astype(np.float32), f=F.astype(np.int32), l=l, rgb=rgb, parent=np.full(len(F), -1, np.int32), kind=kind)
t = (V - m) @ d
print("staff_a17q: faces %d, open edges %d, status %s, vol %.1f, genus %d, length %.2f (t %.2f..%.2f)" % (len(F), (cnt != 2).sum(), staff.status(), staff.volume(), staff.genus(), t.max() - t.min(), t.min(), t.max()))
fz = np.load("figure_a17.npz")
fman = mf.Manifold(mf.Mesh(vert_properties=fz["v"].astype(np.float32), tri_verts=fz["f"].astype(np.uint32), face_id=np.arange(len(fz["f"]), dtype=np.uint32)))
slot = kbox(SLOT["r0"], SLOT["r1"], SLOT["half_w"], SLOT["t0"], SLOT["t1"]).as_original()
fig = fman - slot; fb = sorted(fig.decompose(), key=lambda q_: -q_.volume()); print("figure bodies %d, dropped %.4f mm3" % (len(fb), sum(b.volume() for b in fb[1:]))); fig = fb[0]
mg2 = fig.to_mesh(); FV = np.asarray(mg2.vert_properties)[:, :3].astype(np.float64); FF2 = np.asarray(mg2.tri_verts).astype(np.int64)
ri2, ro2, ffid = np.asarray(mg2.run_index), np.asarray(mg2.run_original_id), np.asarray(mg2.face_id)
foid = ro2[np.searchsorted(ri2[1:], np.arange(len(FF2)) * 3, side="right")]; ffm = foid != slot.original_id()
fl = np.zeros(len(FF2), np.int16); fk = np.full(len(FF2), 8, np.int8); fr_ = np.tile(np.array([205, 140, 95], np.uint8), (len(FF2), 1)); fp = np.full(len(FF2), -1, np.int32)
fl[ffm] = fz["l"][ffid[ffm]]; fk[ffm] = fz["kind"][ffid[ffm]]; fr_[ffm] = fz["rgb"][ffid[ffm]]; fp[ffm] = fz["parent"][ffid[ffm]]
fsl = ~ffm; fl[fsl] = 0                              # slot walls: skin (they sit in the skin landing)
# figure: identical to figure_a17f.npz (same slot), not re-saved
E2 = np.sort(np.r_[FF2[:, [0, 1]], FF2[:, [1, 2]], FF2[:, [2, 0]]], 1); _, cnt2 = np.unique(E2, axis=0, return_counts=True)
PS = m + T_SEAT * d
def lab_area(Vv, Ff, Ll):
    c = Vv[Ff].mean(1); far = np.linalg.norm(c - PS, axis=1) > 6.0
    ar = np.linalg.norm(np.cross(Vv[Ff[:, 1]] - Vv[Ff[:, 0]], Vv[Ff[:, 2]] - Vv[Ff[:, 0]]), axis=1) / 2
    return {int(k): round(float(ar[far & (Ll == k)].sum()), 3) for k in np.unique(Ll)}
from scipy.spatial import cKDTree
V0 = fz["v"].astype(float); c0 = V0[fz["f"]].mean(1); c1 = FV[FF2].mean(1); f0 = np.linalg.norm(c0 - PS, axis=1) > 6; f1 = np.linalg.norm(c1 - PS, axis=1) > 6
dd_, ii_ = cKDTree(c0[f0]).query(c1[f1]); mt = dd_ < 1e-4
figchk = dict(faces=int(len(FF2)), open_edges=int((cnt2 != 2).sum()), far_faces=[int(f1.sum()), int(f0.sum())], far_label_diff=int((fz["l"][f0][ii_][mt] != fl[f1][mt]).sum()), far_unmatched=int((~mt).sum()),
              far_label_areas_equal=lab_area(V0, fz["f"], fz["l"]) == lab_area(FV, FF2, fl), slot_max_dist_from_seat=float(np.linalg.norm(c1[fsl] - PS, axis=1).max()) if fsl.any() else 0.0,
              figure_above_seat_r_lt_3_4=int((((c1 - m) @ d > T_SEAT + 0.05) & (np.hypot((c1 - m) @ U, (c1 - m) @ B) < 3.4)).sum()))
print("figure_a17f", figchk)
ov = mf.Manifold.batch_boolean([staff, fig], mf.OpType.Intersect).volume()
FVl = FV - m
def sweep(VS):
    pS = VS - m; tS = pS @ d; xS = pS @ U; yS = pS @ B; g_ = 0.25; sel = tS > T_SEAT - 0.01
    key = lambda x, y: (np.floor(x / g_).astype(np.int64) * 100000 + np.floor(y / g_).astype(np.int64))
    ks = key(xS[sel], yS[sel]); o = np.argsort(ks); ks, tmin = ks[o], tS[sel][o]; u_, st = np.unique(ks, return_index=True); tlow = np.minimum.reduceat(tmin, st)
    kf = key(FVl @ U, FVl @ B); tF = FVl @ d; pos = np.searchsorted(u_, kf); ok = pos < len(u_); ok[ok] = u_[pos[ok]] == kf[ok]
    blk = np.zeros(len(FVl), bool); blk[ok] = tF[ok] > tlow[pos[ok]] + 0.05
    xg, yg = np.floor((FVl @ U) / g_).astype(np.int64), np.floor((FVl @ B) / g_).astype(np.int64); inner = blk.copy()
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            k2 = (xg + dx) * 100000 + (yg + dy); p2 = np.searchsorted(u_, k2); o2 = p2 < len(u_); o2[o2] = u_[p2[o2]] == k2[o2]; inner &= o2
    return int(blk.sum()), int(inner.sum())
sw = sweep(V)
# rod radius in both sockets (lower fist -10.3..-0.3, upper 13.7..26.2)
rr = np.hypot((V - m) @ U, (V - m) @ B)
Mf = np.c_[U, B, d, m]; Minv = np.linalg.inv(np.r_[Mf, [[0, 0, 0, 1]]])[:3]
SL = staff.transform(Minv)
def sec(tq):
    cs = SL.slice(float(tq)); pts = np.vstack([np.asarray(p_) for p_ in cs.to_polygons()]); return float(np.hypot(pts[:, 0], pts[:, 1]).max()), float(cs.area())
fit = {nm: [sec(q) for q in qs] for nm, qs in (("lower_fist", (-9.0, -5.0, -1.0)), ("upper_fist", (15.0, 20.0, 25.5)))}
info = dict(faces=int(len(F)), open_edges=int((cnt != 2).sum()), bodies=1, overlap_mm3=float(ov), sweep_raw_inner=sw, rod_section_r_max_and_area_in_sockets=fit, socket_r=G["socket_r"],
            key=dict(angle_deg=0.0, staff_tab=KT, figure_slot=SLOT, engaged_mm=1.0), figure=figchk, length=float(t.max() - t.min()))
print(json.dumps(info)); json.dump(info, open("a17q_build.json", "w"), indent=1)
