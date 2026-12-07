"""Which colours crowd each height band (rough labels from rough_scan.py). usage: band_report.py rough.npz tilt [band_mm]"""
import sys; sys.path.insert(0, "scripts")
import numpy as np, pause_plan as pp
N = ["white", "green", "gold", "red", "skin", "black"]
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(int)
t = float(sys.argv[2]); B = float(sys.argv[3]) if len(sys.argv) > 3 else 5.0
Vt = pp.tilt(V, t); zf = Vt[F][:, :, 2]; lo, hi = zf.min(1), zf.max(1); A = pp.face_area(V, F); c = Vt[F].mean(1)
print(f"tilt {t}: band  colours (mm2 per colour; * = over 4)")
for b in np.arange(0, hi.max(), B):
    m = (lo < b + B) & (hi > b)
    a = np.bincount(L[m], A[m], 6)
    pres = [j for j in range(6) if a[j] > 0.5]
    if len(pres) > 4:
        s = "  ".join(f"{N[j]}:{a[j]:.0f}" for j in sorted(pres, key=lambda j: a[j]))
        print(f"{b:5.0f}-{b+B:3.0f} * {s}")
