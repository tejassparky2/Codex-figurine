import sys, os
sys.path.insert(0, os.getcwd())
import numpy as np, r1d
z = r1d.load("work/groom_g2.npz", "groom"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"]
C = V[F].mean(1)
# front view at yaw -16: direction d (camera looks along d)
for zz in (85, 100, 115):
    a = np.radians(-16); d = np.array([np.sin(a), np.cos(a), 0]); s = np.cross(d, [0, 0, 1]); s /= np.linalg.norm(s)
    m = (np.abs(C[:, 2] - zz) < 0.25)
    u = C[m] @ s; dep = C[m] @ d; lab = L[m]
    bins = np.arange(-36, -10, 0.25)
    out = []
    for b0 in bins:
        k = (u >= b0) & (u < b0 + 0.25)
        if k.any():
            j = np.argmin(dep[k]); out.append((round(b0, 2), round(float(dep[k][j]), 2), int(lab[k][j])))
    print(zz, " ".join(f"{a}:{b}:{c}" for a, b, c in out))
