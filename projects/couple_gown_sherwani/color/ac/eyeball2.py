"""sphere fit to the eyeball (iris + white faces near the iris centre); report + mark skin faces on that sphere.
usage: eyeball2.py mesh.npz cx cz r_fit out.png yaw   (cx, cz: iris centre in the front view)"""
import sys; import numpy as np
from PIL import Image
sys.path.insert(0, r"C:\Users\tejas\Documents\figurines\scripts"); import meshops
sys.path.insert(0, "."); import rview
z = np.load(sys.argv[1]); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), np.asarray(z["l"]).astype(int)
cx, cz, rf = map(float, sys.argv[2:5])
c = V[F].mean(1); nrm, area = meshops.face_normals_areas(V, F)
near = (np.hypot(c[:, 0] - cx, c[:, 2] - cz) < rf) & (nrm[:, 1] < 0)
yfront = np.percentile(c[near, 1], 1)
near &= c[:, 1] < yfront + 3
eye = near & np.isin(L, [int(k) for k in (sys.argv[7] if len(sys.argv) > 7 else "1,2").split(",")])
P_ = c[eye]; keep = np.ones(len(P_), bool)
for it in range(5):
    A = np.c_[2 * P_[keep], np.ones(keep.sum())]; b = (P_[keep] ** 2).sum(1)
    s, *_ = np.linalg.lstsq(A, b, rcond=None)
    ctr, R = s[:3], np.sqrt(s[3] + s[:3] @ s[:3])
    r = np.abs(np.linalg.norm(P_ - ctr, axis=1) - R)
    keep = r < max(np.percentile(r, 75), 0.03)
print("sphere", np.round(ctr, 2), "R", round(R, 2), "fit faces", keep.sum(), "residual p75", round(np.percentile(r, 75), 3))
d = np.linalg.norm(c - ctr, axis=1) - R
zone = (np.linalg.norm(c - ctr, axis=1) < R + 1.5) & (c[:, 1] < ctr[1])
for t in (0.05, 0.1, 0.2):
    print(f"|d|<{t}: eye faces {area[zone & np.isin(L,[1,2]) & (np.abs(d) < t)].sum():.2f} mm2, skin {area[zone & (L == 0) & (np.abs(d) < t)].sum():.2f} mm2")
np.save(sys.argv[5].replace(".png", "_sphere.npy"), np.r_[ctr, R])
Lm = L.copy(); Lm[zone & (L == 0) & (np.abs(d) < 0.12)] = 5    # magenta = skin on the eyeball
ctx = rview.E.context()
ims = [rview.render(V, F, Lm, np.array([cx + 0.8, ctr[1] - R, cz]), 4.5, float(yw), 0, 60, ctx) for yw in sys.argv[6].split(",")]
Image.fromarray(np.hstack(ims)).save(sys.argv[5]); print(sys.argv[5])
