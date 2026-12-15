"""s1: per-face first labels on raw.npz = nearest texture prototype (Lab) + geometric rules (gold only in the pot box,
brown only below the plinth top). Used as seeds for the split and as the unary term of the per-part graph cut.
out: work/lab_seed.npy (int8), work/face_lab.npy (float32 Lab)"""
import sys, numpy as np
from skimage.color import rgb2lab
import pal
z = np.load("raw.npz"); V, F, rgb = z["v"], z["f"].astype(np.int64), z["rgb"]
c = V[F].mean(1)
lab = rgb2lab(rgb[None].astype(float) / 255.0)[0].astype(np.float32)
np.save("face_lab.npy", lab)
H = lambda h: rgb2lab(np.array([[int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)]], float)[None] / 255.0)[0, 0]
PROTO = {pal.SKIN: ["#9F4323", "#8A3A1E", "#B04A26", "#7A3018"], pal.ORANGE: ["#F58D02", "#ED8104", "#DC6D0A", "#DF9A1C", "#F4BA60", "#C86A08"],
         pal.RED: ["#AB160F", "#8E120C", "#C0201A"], pal.WHITE: ["#F9FAF8", "#E1D2BD", "#C8C0B8"],
         pal.BLACK: ["#100F0E", "#302215", "#1E1A18"], pal.GOLD: ["#E0B040", "#C89A30", "#F0D070", "#B08020"],
         pal.BROWN: ["#5F2A17", "#4A2010", "#6E341E"]}
U = np.full((len(F), 7), 1e9, np.float32)
for k, hs in PROTO.items():
    P = np.array([H(h) for h in hs]); P[:, 0] *= 0.6
    f = lab.copy(); f[:, 0] *= 0.6
    U[:, k] = np.min(np.linalg.norm(f[:, None] - P[None], axis=2), 1)
potbox = (c[:, 0] < -24) & (c[:, 2] > 34) & (c[:, 2] < 75) & (c[:, 1] > -9) & (c[:, 1] < 22)
U[~potbox, pal.GOLD] = 1e9
U[c[:, 2] > float(sys.argv[1]) if len(sys.argv) > 1 else c[:, 2] > 30, pal.BROWN] = 1e9
L = U.argmin(1).astype(np.int8)
np.save("lab_seed.npy", L)
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
for k in range(7):
    s = L == k
    if s.any(): print(f"{pal.NAMES[k]:<7}{A[s].sum():9.0f} mm2  z {c[s,2].min():6.1f}..{c[s,2].max():6.1f}  x {c[s,0].min():6.1f}..{c[s,0].max():6.1f}")
