"""crowd.py labels.npz turn tilt : 1 mm bands where > 4 colours are present (margin 0.3), with each colour's area
and x-range there (who carries it)."""
import sys
sys.path.insert(0, "scripts")
import numpy as np, pause_plan as pp
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(int)
turn, tilt = float(sys.argv[2]), float(sys.argv[3])
N = ["skin", "black", "white", "blue", "orange"]
cz, sz = np.cos(np.radians(turn)), np.sin(np.radians(turn))
Vt = pp.tilt(V @ np.array([[cz, sz, 0], [-sz, cz, 0], [0, 0, 1]]), tilt)
A = pp.face_area(Vt, F); zf = Vt[F][:, :, 2]; lo, hi = zf.min(1), zf.max(1); c0 = V[F].mean(1)
for b in np.arange(0, hi.max(), 1.0):
    k = (lo < b + 1.3) & (hi > b - 0.3); aa = np.bincount(L[k], A[k], 5)
    pres = [j for j in range(5) if aa[j] > 0]
    if len(pres) > 4:
        mn = int(np.argmin(aa))
        kk = k & (L == mn)
        print(f"z {b:5.0f}: " + " ".join(f"{N[j]} {aa[j]:.1f}" for j in pres) +
              f"  | smallest {N[mn]} at x {c0[kk,0].min():.0f}..{c0[kk,0].max():.0f} y {c0[kk,1].min():.0f}..{c0[kk,1].max():.0f} z {c0[kk,2].min():.0f}..{c0[kk,2].max():.0f}")
