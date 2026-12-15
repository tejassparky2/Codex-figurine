"""Why no pause plan: per orientation, the most colours present at one print height (face z-spans, 0.2 mm bins,
0.3 mm margin, specks < 0.05 mm2 per bin ignored) and which colours collide there; then the same with candidate
merges (for the OWNER to choose; nothing is merged here).  usage: p1b_collide.py IN.npz"""
import sys, json, itertools; sys.path.insert(0, "scripts")
import numpy as np, pause_plan as pp
z = np.load(sys.argv[1]); F = z["f"].astype(np.int64); V0 = np.asarray(z["v"], float); L = z["l"].astype(np.int64).copy()
B = np.array([16.0, -25.0, 95.5]); c = V0[F].mean(1); near = np.linalg.norm(c - B, axis=1); L[near < near.min() + 0.6] = 7
N = ["skin", "black", "white", "brown", "purple", "orange", "gold", "red"]
def counts(V, L, merge=None):
    LL = L.copy()
    if merge:
        for a, b in merge: LL[LL == N.index(a)] = N.index(b)
    zf = V[F][:, :, 2]; lo, hi = zf.min(1) - 0.3, zf.max(1) + 0.3; a = pp.face_area(V, F)
    nb = int(np.ceil((hi.max() - lo.min()) / 0.2)) + 2; z0 = lo.min()
    P = np.zeros((8, nb))
    for k in np.unique(LL):
        m = LL == k; i0 = ((lo[m] - z0) / 0.2).astype(int); i1 = ((hi[m] - z0) / 0.2).astype(int) + 1
        d = np.zeros(nb + 1); np.add.at(d, i0, a[m]); np.add.at(d, i1, -a[m]); P[k] = np.cumsum(d)[:nb]
    pres = P > 0.05
    n = pres.sum(0); j = int(n.argmax())
    over = n > 4
    return int(n.max()), [N[k] for k in range(8) if pres[k, j]], round(z0 + j * 0.2, 1), round(float(over.sum() * 0.2), 1)
out = {}
ORI = [(0, 0), (0, -45), (-30, -45), (30, -45), (0, -25), (90, 0), (-90, 0)]
for yaw, tilt in ORI:
    cy, sy = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    V = V0 @ np.array([[cy, sy, 0], [-sy, cy, 0], [0, 0, 1]]); V = pp.tilt(V, tilt) if tilt else V
    mx, cols, zz, mm = counts(V, L)
    print(f"turn {yaw:4d} tilt {tilt:4d}: max {mx} colours at Z {zz} ({', '.join(cols)}); {mm} mm of height with > 4")
    out[f"{yaw},{tilt}"] = {"max": mx, "at_z": zz, "colours": cols, "mm_over4": mm}
MERGES = {"bindi red->black, gold->orange, white->skin? (NO: eyes)": None}
CANDS = [[("red", "black")], [("gold", "orange")], [("gold", "brown")], [("orange", "gold")], [("orange", "skin")],
         [("red", "black"), ("gold", "orange")], [("red", "black"), ("orange", "gold")], [("red", "black"), ("gold", "brown")]]
for yaw, tilt in [(0, 0), (0, -45)]:
    V = pp.tilt(V0, tilt) if tilt else V0
    for cm in CANDS:
        LL = L.copy()
        for a, b in cm: LL[LL == N.index(a)] = N.index(b)
        r, _, _ = pp.slot_ranges(V, F, LL + 1); pl = pp.assign_heads_min_pauses(r, 4, 0.3, node_cap=20000)
        mx, cols, zz, mm = counts(V, L, cm)
        s = "-" if pl is None else pp.count_stops(pl)[0]
        print(f"  tilt {tilt:4d} merge {cm}: max {mx} at Z {zz} ({', '.join(cols)}), stops {s}")
        out[f"{tilt} {cm}"] = {"max": mx, "stops": s, "colours": cols}
json.dump(out, open(sys.argv[1].replace(".npz", "_collide.json"), "w"), indent=1)
