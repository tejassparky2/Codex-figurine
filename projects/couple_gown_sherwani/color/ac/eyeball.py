"""sphere fit to an eye's iris + white faces; skin faces on that sphere = eyeball showing skin.  usage: eyeball.py mesh.npz x0 x1 z0 z1 out.png"""
import sys; import numpy as np
from PIL import Image
sys.path.insert(0, r"C:\Users\tejas\Documents\figurines\scripts"); import meshops
sys.path.insert(0, "."); import eyes_pixar as E
z = np.load(sys.argv[1]); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), np.asarray(z["l"]).astype(int)
x0, x1, z0, z1 = map(float, sys.argv[2:6])
c = V[F].mean(1); nrm, area = meshops.face_normals_areas(V, F)
win = (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1) & (nrm[:, 1] < -0.1) & (c[:, 1] < -5)
# front-most only: y within 3 mm of the window's min y
win &= c[:, 1] < np.percentile(c[win, 1], 2) + 4
eye = win & np.isin(L, [1, 2])
P_ = c[eye]; keep = np.ones(len(P_), bool)
for it in range(4):
    A = np.c_[2 * P_[keep], np.ones(keep.sum())]; b = (P_[keep] ** 2).sum(1)
    s, *_ = np.linalg.lstsq(A, b, rcond=None)
    ctr, R = s[:3], np.sqrt(s[3] + s[:3] @ s[:3])
    r = np.abs(np.linalg.norm(P_ - ctr, axis=1) - R)
    keep = r < max(np.percentile(r, 70), 0.05)
d = np.linalg.norm(c - ctr, axis=1) - R
print("sphere", np.round(ctr, 2), "R", round(R, 2))
for t in (0.05, 0.1, 0.15, 0.25):
    print(f"|d|<{t}: iris/white {area[eye & (np.abs(d) < t)].sum():.2f} of {area[eye].sum():.2f} mm2;  skin {area[win & (L == 0) & (np.abs(d) < t)].sum():.2f} mm2")
on = win & (np.abs(d) < 0.12)
E.X0, E.X1, E.Z0, E.Z1, E.PPM = x0, x1, z0, z1, 70.0
E.W, E.HH = int((x1 - x0) * 70), int((z1 - z0) * 70)
J = E.id_map(V, F, (c[:, 0] > x0 - 1) & (c[:, 0] < x1 + 1) & (c[:, 2] > z0 - 1) & (c[:, 2] < z1 + 1), E.context())
PAL = np.array([[222, 164, 133], [24, 24, 28], [250, 250, 250], [239, 193, 58], [133, 76, 131]], float)
f = np.maximum(J, 0); img = PAL[np.minimum(L[f], 4)]
img[(J >= 0) & on[f] & (L[f] == 0)] = [0, 200, 0]     # skin ON the eyeball sphere
img[(J >= 0) & on[f] & (L[f] != 0)] *= 0.8
img[J < 0] = 245
Image.fromarray(img.astype(np.uint8)).save(sys.argv[6]); print(sys.argv[6])
np.save(sys.argv[6].replace(".png", "_d.npy"), np.r_[ctr, R])
