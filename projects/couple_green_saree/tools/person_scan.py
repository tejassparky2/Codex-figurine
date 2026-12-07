"""Rough per-person feasibility: split faces at the x where the couple's footprint is thinnest (below the arms),
then max colours at one height and min stops for each person, upright and tilted. usage: person_scan.py rough.npz"""
import sys; sys.path.insert(0, "scripts")
import numpy as np, pause_plan as pp
N = ["white", "green", "gold", "red", "skin", "black"]
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(int)
c = V[F].mean(1); A = pp.face_area(V, F)
low = c[:, 2] < 60                                     # legs/feet: clear gap between the two people
h, e = np.histogram(c[low, 0], 120, weights=A[low]); mid = (e[:-1] + e[1:]) / 2
inner = (mid > np.percentile(c[:, 0], 25)) & (mid < np.percentile(c[:, 0], 75))
x0 = mid[inner][np.argmin(h[inner])]; print(f"split x0 = {x0:.1f} mm (rough: arms crossing the line go to the wrong person)")
for name, m in (("left person", c[:, 0] < x0), ("right person", c[:, 0] >= x0)):
    Fp, Lp = F[m], L[m]
    ar = np.bincount(Lp, A[m], 6)
    print(f"== {name}: " + " ".join(f"{N[j]} {100*ar[j]/ar.sum():.0f}%" for j in range(6) if ar[j] > 1))
    for t in (0, -45):
        Vt = pp.tilt(V, t); zf = Vt[Fp][:, :, 2]; lo, hi = zf.min(1), zf.max(1); Ap = A[m]
        worst = 0; over = 0
        for b in np.arange(0, hi.max(), 1.0):
            k = (lo < b + 1.3) & (hi > b - 0.3); a = np.bincount(Lp[k], Ap[k], 6); n = int((a > 0.5).sum())
            worst = max(worst, n); over += n > 4
        r, _, _ = pp.slot_ranges(Vt, Fp, Lp)
        pl = pp.assign_heads_min_pauses(r, 4, 0.3, node_cap=20000)
        s = "no plan" if pl is None else f"{pp.count_stops(pl)[0]} stops"
        print(f"   tilt {t:4d}: max {worst} colours at one height, {over} mm over 4 -> {s}")
