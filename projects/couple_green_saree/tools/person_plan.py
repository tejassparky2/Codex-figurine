"""Per-person 4-head pause plan after segment_couple.py: turn x tilt scan for him and for her (rough labels).
His back-arm sleeve is red in Tripo's texture but white in the art -> counted as white.
usage: person_plan.py rough.npz person.npy"""
import sys; sys.path.insert(0, "scripts")
import numpy as np, pause_plan as pp
N = ["white", "green", "gold", "red", "skin", "black"]
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(int).copy()
P = np.load(sys.argv[2]); A = pp.face_area(V, F)
L[(P == 0) & (L == 3)] = 0
# her: dark crevice shadow at the contact and slivers of his kurta below her head are texture, not design -> saree green
c = V[F].mean(1)
L[(P == 1) & np.isin(L, [0, 5]) & (c[:, 2] < 160)] = 1
for p, nm in ((0, "him"), (1, "her")):
    m = P == p; Fp, Lp = F[m], L[m]
    a = np.bincount(Lp, A[m], 6)
    print(f"== {nm}: " + " ".join(f"{N[j]} {a[j]:.0f}" for j in range(6) if a[j] > 0.5) + " mm2")
    best = []
    for yaw in range(-90, 91, 15):
        cz, sz = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
        Vy = V @ np.array([[cz, sz, 0], [-sz, cz, 0], [0, 0, 1]])
        row = []
        for tilt in (0, -15, -30, -45):
            Vt = pp.tilt(Vy, tilt)
            r, _, _ = pp.slot_ranges(Vt, Fp, Lp)
            pl = pp.assign_heads_min_pauses(r, 4, 0.3, node_cap=20000)
            s = None if pl is None else pp.count_stops(pl)[0]
            row.append(f"{tilt:+d}:{'-' if s is None else s}")
            if s is not None:
                best.append((s, abs(tilt - (-45)), yaw, tilt))
        print(f"   turn {yaw:+4d}: " + "  ".join(row), flush=True)
    best.sort(); print("   best (stops, turn, tilt):", [(b[0], b[2], b[3]) for b in best[:5]])
    # what crowds the worst heights upright and at -45 (turn 0)
    for tilt in (0, -45):
        Vt = pp.tilt(V, tilt); zf = Vt[Fp][:, :, 2]; lo, hi = zf.min(1), zf.max(1)
        bad = []
        for b in np.arange(0, hi.max(), 2.0):
            k = (lo < b + 2.3) & (hi > b - 0.3); aa = np.bincount(Lp[k], A[m][k], 6)
            pres = [j for j in range(6) if aa[j] > 0.5]
            if len(pres) > 4:
                bad.append(f"{b:.0f}:" + ",".join(f"{N[j]}{aa[j]:.0f}" for j in sorted(pres, key=lambda j: aa[j])[:2]))
        print(f"   tilt {tilt}: >4 colours at {len(bad)} x 2 mm bands; smallest two there: {bad[:12]}")
