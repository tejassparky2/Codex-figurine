"""A17e (copy of a17d_build): Blender parts (a17e_parts/*.stl, tools/a17d_wand.py) -> one watertight staff, labels by part (gold 3 / red 5),
key notch at the back (0 deg, matches the figure_a17 tab), fit checks vs figure_a17 -> staff_a17e.npz + a17e_build.json"""
import json, numpy as np, manifold3d as mf
G = json.load(open("a2c_frame.json")); m, d, U, B = (np.array(G[k]) for k in ("m", "d", "U", "B")); T_SEAT = G["t_seat"]; NT = G["notch"]
P = json.load(open("a17e_parts/parts.json"))
def read_stl(p):
    b = open(p, "rb").read(); n = np.frombuffer(b, "<u4", 1, 80)[0]
    rec = np.frombuffer(b, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), n, 84)
    T = rec["v"].reshape(-1, 3).astype(np.float64); key = np.round(T / 1e-5).astype(np.int64)
    u, inv = np.unique(key, axis=0, return_inverse=True); V = np.zeros((len(u), 3)); V[inv.ravel()] = T
    F = inv.reshape(-1, 3); F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    return mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32)))
TAG = {}; gold, red = [], []
for name, col in P.items():
    s = read_stl(f"a17e_parts/{name}.stl").as_original()
    if s.status() != mf.Error.NoError or s.volume() <= 0: print("BAD part", name, s.status(), s.volume())
    TAG[s.original_id()] = (name, col); (gold if col == "gold" else red).append(s)
g = mf.Manifold.batch_boolean(gold, mf.OpType.Add); r = mf.Manifold.batch_boolean(red, mf.OpType.Add) - g      # pocket = plug
uk = np.cos(0.0) * U + np.sin(0.0) * B; bk = np.cross(d, uk)
notch = mf.Manifold.cube((NT["r1"] - NT["r0"] + 0.01, 2 * NT["half_w"], NT["h"] + 0.5)).translate((NT["r0"] - 0.01, -NT["half_w"], 0)).transform(np.c_[uk, bk, d, m + (T_SEAT - 0.5) * d]).as_original()
TAG[notch.original_id()] = ("notch", "red")
staff = (g + r) - notch
bod = sorted(staff.decompose(), key=lambda q: -q.volume()); print("bodies %d (extra vol %.5f)" % (len(bod), sum(b.volume() for b in bod[1:]))); staff = bod[0]
mg = staff.to_mesh(); V = np.asarray(mg.vert_properties)[:, :3].astype(np.float64); F = np.asarray(mg.tri_verts).astype(np.int64)
ri, ro = np.asarray(mg.run_index), np.asarray(mg.run_original_id); oid = ro[np.searchsorted(ri[1:], np.arange(len(F)) * 3, side="right")]
names = np.array([TAG.get(o, ("?", "red"))[0] for o in oid]); cols = np.array([TAG.get(o, ("?", "red"))[1] for o in oid])
l = np.where(cols == "gold", 3, 5).astype(np.int16); kind = np.zeros(len(F), np.int8)
KIND = {"moon": 16, "orb": 17, "knot": 15, "loop_L": 15, "loop_R": 15, "tail0": 10, "tail1": 10, "ring": 11, "notch": 11}
for k_, v_ in KIND.items(): kind[names == k_] = v_
rgb = np.where((l == 3)[:, None], np.array([230, 175, 40], np.uint8), np.array([187, 29, 17], np.uint8)).astype(np.uint8)
E = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, cnt = np.unique(E, axis=0, return_counts=True)
np.savez("staff_a17e.npz", v=V.astype(np.float32), f=F.astype(np.int32), l=l, rgb=rgb, parent=np.full(len(F), -1, np.int32), kind=kind)
t = (V - m) @ d
print("staff_a17d: faces %d, open edges %d, status %s, vol %.1f, genus %d, length %.2f (t %.2f..%.2f)" % (len(F), (cnt != 2).sum(), staff.status(), staff.volume(), staff.genus(), t.max() - t.min(), t.min(), t.max()))
fa = np.load("figure_a17.npz"); FV = fa["v"].astype(np.float64); fig = mf.Manifold(mf.Mesh(vert_properties=fa["v"].astype(np.float32), tri_verts=fa["f"].astype(np.uint32)))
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
            notch=dict(angle_deg=0.0, **NT), length=float(t.max() - t.min()))
print(json.dumps(info)); json.dump(info, open("a17e_build.json", "w"), indent=1)
