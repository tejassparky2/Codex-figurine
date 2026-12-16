"""tseg2 4: cut the parts.   t4_parts.py zero  -> z_{saint,cobra,pot}.npz, coincident joints (pin_holes.py chooses pins on these)
                            t4_parts.py final -> f_{saint,cobra,pot}.npz, clearance CL inside the joints fading to RIM within
0.8-1.6 mm of the visible outline (the gap sits inside the joint, the outline stays tight), pin holes from pins.json.
Clearance = the saint's / the pot's glue face moved back along its normal; the cobra keeps its face.
Colours: each part only its own filaments (saint skin orange red white + eye black; cobra black brown orange white with
orange below z 78 = coil backs -> black; pot gold); changed faces are listed."""
import sys; sys.path.insert(0,"../tseg2")
from jlib import *
import json
from pin_holes import hole_solid, place
MODE = sys.argv[1]; CL = float(sys.argv[2]) if len(sys.argv) > 2 else 0.12; RIM = float(sys.argv[3]) if len(sys.argv) > 3 else 0.03
F0, F1 = (float(x) for x in (sys.argv[4] if len(sys.argv) > 4 else "0.3,0.9").split(","))
def relief(xs, zs, N, c):
    """true normal offset of the height field: lower envelope of balls of radius c(node) on the sheet (offset_nodes is limited to 0.095 mm sideways, steep walls stayed tight)"""
    Q = offset_nodes(xs, zs, N, np.minimum(c, 0.12)); k = 4; a, b, d, e = N[:-1, :-1], N[1:, :-1], N[1:, 1:], N[:-1, 1:]; ca, cb, cd, ce = c[:-1, :-1], c[1:, :-1], c[1:, 1:], c[:-1, 1:]; S = []; R = []
    for i in range(k):
        for j in range(k):
            u, w = (i + .5) / k, (j + .5) / k; W = ((1 - u) * (1 - w), u * (1 - w), u * w, (1 - u) * w)
            S.append((W[0] * a + W[1] * b + W[2] * d + W[3] * e).reshape(-1, 3)); R.append((W[0] * ca + W[1] * cb + W[2] * cd + W[3] * ce).ravel())
    S = np.concatenate(S); R = np.concatenate(R); G = xs[1] - xs[0]; y = Q[..., 1].copy(); NX, NZ = y.shape; ix = np.rint((S[:, 0] - xs[0]) / G).astype(int); iz = np.rint((S[:, 2] - zs[0]) / G).astype(int); n = int(np.ceil(c.max() / G)) + 1
    for p in range(-n, n + 1):
        for q in range(-n, n + 1):
            x, z = ix + p, iz + q; m = (x >= 0) & (x < NX) & (z >= 0) & (z < NZ); x, z = x[m], z[m]; r2 = (Q[x, z, 0] - S[m, 0]) ** 2 + (Q[x, z, 2] - S[m, 2]) ** 2; t = R[m] ** 2 - r2; g = t > 0; np.minimum.at(y, (x[g], z[g]), S[m, 1][g] - np.sqrt(t[g]))
    # the rim nodes keep the small offset: nothing seen from outside may move
    Q[..., 1] = np.where(c <= 0.12 + 1e-6, np.maximum(y, Q[..., 1]), y); return Q
t0 = time.time(); st = np.load("../tseg2/st.npz"); V = st["V"]; F = st["F"].astype(np.int64); L = st["L"].astype(np.int64); OWN = st["own"].astype(np.int64); A0 = meshops.face_areas(V, F)
U = mk(V, F, np.arange(len(F))); uid = oid(U); half = m3.Manifold.cube([300, 300, 300]).translate([-150, -150, 0]); rep = {"mode": MODE, "CL": CL, "RIM": RIM}
def fade(P, rim, k=1, back=(0, 1.0, 0), TH=(1.0, 1.6)):
    """old gap (RIM -> 0.12 at 0.8-1.6 mm from the visible outline) + the extra (CL - 0.12) only where part k has > F0..F1 mm of its own material before its outer surface"""
    Q = P.reshape(-1, 3); d = cKDTree(rim).query(Q, workers=-1)[0]; t = np.clip((d - 0.8) / 0.8, 0, 1)
    f = F[OWN == k]; T = V[f]; n = np.maximum(1, np.ceil(np.linalg.norm(T - T[:, [1, 2, 0]], axis=2).max(1) / .25).astype(int)).clip(max=12); C = []; FN = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); FN /= np.maximum(np.linalg.norm(FN, axis=1, keepdims=True), 1e-12); CN = []
    for m in np.unique(n):
        u, w = np.meshgrid((np.arange(m) + .33) / m, (np.arange(m) + .33) / m); g = u + w < 1; C.append((T[n == m][:, None, 0] * (1 - u - w)[g][None, :, None] + T[n == m][:, None, 1] * u[g][None, :, None] + T[n == m][:, None, 2] * w[g][None, :, None]).reshape(-1, 3)); CN.append(np.repeat(FN[n == m], int(g.sum()), 0))
    C = np.concatenate(C); CN = np.concatenate(CN); D = cKDTree(C).query(Q, workers=-1)[0]; e = np.clip((D - F0) / (F1 - F0), 0, 1)
    # thickness behind the glue face = nearest outer surface on the OTHER side (its normal looks against the sheet normal): thin hems keep the old 0.12 mm gap
    a, b = P[1:-1, :], P[:, 1:-1]; du = np.gradient(P, axis=0); dw = np.gradient(P, axis=1); ns = np.cross(dw, du); ns /= np.maximum(np.linalg.norm(ns, axis=-1, keepdims=True), 1e-12); ns = ns.reshape(-1, 3); ns *= np.where(ns @ np.array(back) < 0, -1, 1)[:, None]
    th = np.full(len(Q), 9.0); dd, ii = cKDTree(C).query(Q, k=60, distance_upper_bound=TH[1] + .1, workers=-1); ok = np.isfinite(dd); opp = ok & ((CN[np.where(ok, ii, 0)] * ns[:, None]).sum(-1) < -0.2); th = np.where(opp.any(1), np.where(opp, dd, 9).min(1), 9.0)
    for q in np.flatnonzero(~opp.any(1) & ok.all(1)): th[q] = TH[0]          # 60 neighbours all on this side: treat as thin
    e2 = np.clip((th - TH[0]) / (TH[1] - TH[0]), 0, 1); box = np.maximum.reduce([Q[:, 2] - 23.0, 15.0 - Q[:, 0], Q[:, 0] - 37.0]) if k == 1 else np.full(len(Q), 9.0); e = e * np.clip(box / 2.0, 0, 1); return (RIM + (0.12 - RIM) * t * t * (3 - 2 * t) + (CL - 0.12) * e * e * (3 - 2 * e)).reshape(P.shape[:-1])
vs = np.zeros((3, len(V)), bool)
for k in range(3): vs[k][F[OWN == k].ravel()] = True
# pot
pj = np.load("../tseg2/pot_joint.npz"); Rm, px, pz, ph = pj["R"], pj["xs"], pj["zs"], pj["h"]; yb = float(ph.min()) - 80
rimp = rim_points(V, F, OWN, [0], [1, 2]); PN, sn = snap(px, pz, ph, rimp @ Rm.T); v_, f_, n_ = sheet(px, pz, ph, yb, PN, sn); rep["pot_nodes_on_outline"] = int(sn.sum()); Rp = solid(v_ @ Rm, f_)
big = lambda M: max(M.decompose(), key=lambda m: m.volume())
POT0 = big(U ^ Rp); rest = (U - POT0) ^ half; rest = big(rest)
if MODE == "final":
    v2 = v_.copy(); v2[:n_] = relief(px, pz, PN, fade(PN @ Rm, rimp, 0, tuple(Rm.T @ np.array([0, 1.0, 0])))).reshape(-1, 3); POT = big(U ^ solid(v2 @ Rm, f_))
else: POT = POT0
# saint | cobra
j = np.load("../tseg2/joint.npz"); xs, zs, h = j["xs"], j["zs"], j["h"]; rz = np.load("../tseg2/rest.npz"); rim = rim_points(rz["v"], rz["f"].astype(np.int64), rz["own"].astype(np.int64), [1], [2]); SN, sn = snap(xs, zs, h, rim); v_, f_, n_ = sheet(xs, zs, h, -90.0, SN, sn); rep["saint_nodes_on_outline"] = int(sn.sum()); Rs = solid(v_, f_)
S0 = sorted((rest ^ Rs).decompose(), key=lambda m: -m.volume()); C0 = sorted((rest - Rs).decompose(), key=lambda m: -m.volume()); isl = lambda q: [m for m in q[1:] if m.volume() > 0.02]
rep["islands_mm3"] = {"saint>cobra": [round(m.volume(), 2) for m in isl(S0)], "cobra>saint": [round(m.volume(), 2) for m in isl(C0)]}
COB = C0[0]
for m in isl(S0): COB = COB + m
if MODE == "final":
    v2 = v_.copy(); v2[:n_] = relief(xs, zs, SN, fade(SN, rim)).reshape(-1, 3)
    SAI = big(rest ^ solid(v2, f_)); SAI = SAI - COB if (SAI ^ COB).volume() > 1e-3 else SAI
else: SAI = S0[0]
for m in isl(C0): SAI = SAI + m if MODE != "final" else SAI
rep["cobra_islands_dropped_mm3"] = round(sum(m.volume() for m in isl(C0)), 2) if MODE == "final" else 0
M = {"saint": SAI, "cobra": COB, "pot": POT}
if MODE == "final":
    for p in json.load(open("../tseg2/pins.json")):
        H = place(hole_solid(p["hole_d"] / 2, p["depth"], p["chamfer"]), np.array(p["axis"]), np.array(p["at"]))
        for k in p["parts"]: M[k] = M[k] - H
for nm in M:
    q = M[nm].decompose(); M[nm] = max(q, key=lambda m: m.volume()); rep.setdefault("crumbs", {})[nm] = [round(m.volume(), 3) for m in q if m.volume() < M[nm].volume()][:5]
KEEP = {"saint": [pal.SKIN, pal.ORANGE, pal.RED, pal.WHITE], "cobra": [pal.BLACK, pal.BROWN, pal.ORANGE, pal.WHITE], "pot": [pal.GOLD]}
OUT = sys.argv[5]
for nm, X in M.items():
    if os.environ.get('ONLY', nm) != nm: continue
    v, f, s, fid = to_np(X, [uid]); o = s == 0; l = np.where(o, L[np.clip(fid, 0, len(L) - 1)], -1); c = v[f].mean(1); a = meshops.face_areas(v, f); cap = ~o; bot = cap & (np.abs(c[:, 2]) < 1e-3) & (nm == "cobra")
    was = l.copy(); ok = np.isin(l, KEEP[nm])
    if nm == "saint": ok |= (l == pal.BLACK) & (c[:, 2] > 105)
    if nm == "cobra":
        co = o & (l == pal.ORANGE) & (c[:, 2] < 78); sr = o & np.isin(l, [pal.BLACK, pal.BROWN]); nl = l[sr][cKDTree(c[sr]).query(c[co], workers=-1)[1]]; l[co] = np.where(nl == pal.BLACK, pal.BLACK, pal.ORANGE)      # coil backs -> black; the hem's orange edge on the brown seat stays orange (nothing else changes colour)
        l[bot] = pal.BROWN; ok |= bot
    bad = o & ~ok; src = o & ok & ((l != pal.BLACK) if nm == "saint" else ~((l == pal.ORANGE) & (c[:, 2] < 78))); T = cKDTree(c[src])      # the thin orange hem edge never colours the hidden glue face
    for m in (bad, cap & ~bot):
        if m.any(): l[m] = l[src][T.query(c[m], workers=-1)[1]]
    ch = o & (l != was); rep[nm] = {"volume": round(X.volume(), 1), "faces": len(f), "topology": meshops.topology(f, len(v)), "outer_mm2": round(float(a[o].sum()), 1), "glue_mm2": round(float(a[cap & ~bot].sum()), 1),
        "outer_colours_mm2": {pal.NAMES[k]: round(float(a[o & (l == k)].sum()), 1) for k in np.unique(l[o])}, "recoloured_mm2": {f"{pal.NAMES[x]}>{pal.NAMES[y]}": round(float(a[ch & (was == x) & (l == y)].sum()), 1) for x in range(7) for y in range(7) if (ch & (was == x) & (l == y)).any()}}
    if MODE == "final": v, f, src, col = micro_clean(v, f); l, cap, bot = l[src], cap[src], bot[src]; rep[nm]["micro_edges_collapsed"] = col      # print_gate: no degenerate / non-manifold edges after the slicer's 0.1 um weld
    np.savez(f"{OUT}_{nm}.npz", v=v, f=f.astype(np.int32), l=l.astype(np.int8), cap=cap & ~bot, newcap=cap & ~bot, base=bot)
K = list(M); rep["overlap_mm3"] = {f"{a}|{b}": round((M[a] ^ M[b]).volume(), 4) for a, b in ((K[0], K[1]), (K[0], K[2]), (K[1], K[2]))}
rep["sec"] = round(time.time() - t0); print(json.dumps(rep)); json.dump(rep, open(f"t4_{OUT}.json", "w"), indent=1)
