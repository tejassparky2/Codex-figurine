"""Owner options: with gold printed in a loaded colour and brushed by hand (gold -> purple / orange), which heights
still hold > 4 colours, at upright and tilted orientations?  usage: p1d_bands.py IN.npz"""
import sys; sys.path.insert(0, "scripts"); sys.path.insert(0, sys.argv[0].rsplit("/", 1)[0])
import numpy as np, pause_plan as pp
z = np.load(sys.argv[1]); F = z["f"].astype(np.int64); V0 = np.asarray(z["v"], float); L0 = z["l"].astype(np.int64).copy()
c = V0[F].mean(1); near = np.linalg.norm(c - np.array([16.0, -25.0, 95.5]), axis=1); L0[near < near.min() + 0.6] = 7
N = ["skin", "black", "white", "brown", "purple", "orange", "gold", "red"]
A = None
for merge in ([("gold", "purple")], [("gold", "orange")], [("gold", "purple"), ("red", "black")]):
    L = L0.copy()
    for a, b in merge: L[L == N.index(a)] = N.index(b)
    for yaw in (-90, -60, -30, 0, 30, 60, 90):
        cy, sy = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
        Vy = V0 @ np.array([[cy, sy, 0], [-sy, cy, 0], [0, 0, 1]])
        for tilt in (0, -45):
            V = pp.tilt(Vy, tilt) if tilt else Vy
            zf = V[F][:, :, 2]; lo, hi = zf.min(1) - 0.3, zf.max(1) + 0.3; a = pp.face_area(V, F)
            z0 = lo.min(); nb = int(np.ceil((hi.max() - z0) / 0.2)) + 2; P = np.zeros((8, nb))
            for k in np.unique(L):
                m = L == k; d = np.zeros(nb + 1)
                np.add.at(d, ((lo[m] - z0) / 0.2).astype(int), a[m]); np.add.at(d, ((hi[m] - z0) / 0.2).astype(int) + 1, -a[m])
                P[k] = np.cumsum(d)[:nb]
            pres = P > 0.05; n = pres.sum(0); bad = np.flatnonzero(n > 4)
            r, _, _ = pp.slot_ranges(V, F, L + 1); pl = pp.assign_heads_min_pauses(r, 4, 0.3, node_cap=20000)
            s = "-" if pl is None else pp.count_stops(pl)[0]
            if len(bad):
                j = bad[np.argmax(n[bad])]
                txt = f"{len(bad) * 0.2:.1f} mm over 4, Z {z0 + bad.min() * 0.2:.1f}-{z0 + bad.max() * 0.2:.1f}, worst {n.max()} at {z0 + j * 0.2:.1f}: {[N[k] for k in range(8) if pres[k, j]]}"
            else:
                txt = "never > 4"
            print(f"{merge} turn {yaw:4d} tilt {tilt:4d}: stops {s}; {txt}", flush=True)
