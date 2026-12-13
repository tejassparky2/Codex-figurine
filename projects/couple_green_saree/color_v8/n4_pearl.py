"""color_v8 n4: nath pearl colour (coordinator 2026-12-14: the art/photo pearl is white; make it white only if it costs
no extra stop on her plan, else keep gold; area >= 0.5 mm2, sunk >= 40 %).
Pearl faces = gold faces of her nath on the n3 sphere (least-squares sphere fit to the gold faces below the link,
then |d - r| < 0.02 mm).  The pearl|link boundary is the union's intersection crease, so the edge follows the clay.
Stops are compared gold vs white at her option A (turn -30, tilt -25) and over the turn x tilt scan (p1_plan grid).
usage: n4_pearl.py in.npz out.npz      -> work/n4.json (writes out.npz with the chosen colour)"""
import sys, json
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[2] / "scripts"))
import numpy as np, v8, pause_plan as pp

z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
per = z["person"].astype(int)
o, R, U, N, D = v8.frame("bride"); n1 = json.load(open(H / "work/n1.json")); nj = json.load(open(H / "work/nath.json"))
umid = n1["umid"]; PU, PV = nj["pearl"]; PR = nj["pearl_r"]
c = V[F].mean(1); rel = c - o; u, v = rel @ R - umid, rel @ U
gold = (L == v8.GOLD) & (per == 1)
core = gold & (np.hypot(u - PU, v - PV) < PR * 1.3) & (v < PV + 0.05)
P = c[core]
A = np.c_[2 * P, np.ones(len(P))]; b = (P ** 2).sum(1)
sol, *_ = np.linalg.lstsq(A, b, rcond=None); pc = sol[:3]; pr = float(np.sqrt(sol[3] + pc @ pc))
d = np.linalg.norm(c - pc, axis=1)
pearl = gold & (np.abs(d - pr) < 0.02 + 0.08 * pr) & (np.hypot(u - PU, v - PV) < PR * 1.6)
area = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
pa = float(area[pearl].sum())
print(f"pearl sphere fit: r {pr:.3f} mm (designed {PR}), {pearl.sum()} faces, visible area {pa:.3f} mm2")


def stops(Lp, Vp, Fp, turn, tlt):
    cc, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    Vt = pp.tilt(Vp @ np.array([[cc, s, 0], [-s, cc, 0], [0, 0, 1]]), tlt)
    rng, _, _ = pp.slot_ranges(Vt, Fp, Lp)
    p = pp.assign_heads_min_pauses(rng, 4, 0.3, 1.0)
    return None if p is None else pp.count_stops(p)[0]


m = per == 1
Fp = F[m]; used = np.unique(Fp); rm = -np.ones(len(V), np.int64); rm[used] = np.arange(len(used))
Vp = V[used]; Fp = rm[Fp]
Lg = L[m]; Lw = L.copy(); Lw[pearl] = v8.WHITE; Lw = Lw[m]
rows = []
for t in range(-90, 91, 15):
    for tl in (0, -15, -25, -30, -45):
        rows.append((t, tl, stops(Lg, Vp, Fp, t, tl), stops(Lw, Vp, Fp, t, tl)))
optA = [r for r in rows if r[0] == -30 and r[1] == -25][0]
fin = lambda x: x if x is not None else 99
bestg = min(fin(r[2]) for r in rows); bestw = min(fin(r[3]) for r in rows)
same_everywhere = all(fin(r[2]) == fin(r[3]) for r in rows)
# r2: also the best TILTED plan (owner: tilt face-up only with 0-2 stops): white must not cost a stop there either
tilt_g = min([fin(r[2]) for r in rows if r[1] != 0] or [99]); tilt_w = min([fin(r[3]) for r in rows if r[1] != 0] or [99])
print(f"best tilted plan: gold {tilt_g} stops, white {tilt_w} stops")
white = (fin(optA[3]) <= fin(optA[2])) and bestw <= bestg and tilt_w <= tilt_g and pa >= 0.5
print(f"option A (-30/-25): gold {optA[2]} stops, white {optA[3]} stops | best gold {bestg}, best white {bestw} | "
      f"identical at every turn x tilt: {same_everywhere}")
worse = [(r[0], r[1], r[2], r[3]) for r in rows if fin(r[3]) > fin(r[2])]
print(f"orientations where white costs a stop: {worse}")
if white:
    L[pearl] = v8.WHITE
print("pearl ->", "WHITE" if white else "GOLD")
z["l"] = L.astype(np.uint8)
np.savez(sys.argv[2], **z)
json.dump({"pearl_r_fit": round(pr, 3), "faces": int(pearl.sum()), "area_mm2": round(pa, 3), "sunk_pct": nj["stats"]["pearl_sunk_pct"],
           "optionA_stops_gold": optA[2], "optionA_stops_white": optA[3], "best_gold": bestg, "best_white": bestw,
           "identical_everywhere": same_everywhere, "best_tilted_gold": tilt_g, "best_tilted_white": tilt_w, "white_costs_stop_at": worse, "colour": "white" if white else "gold",
           "scan": rows}, open(H / "work/n4.json", "w"), indent=1)
