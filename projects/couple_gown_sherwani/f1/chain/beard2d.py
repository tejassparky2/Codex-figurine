"""Groom's beard + moustache as a 2-D design on the eye camera (front ortho, eyes_pixar box), painted by decal_refine.
Texture lightness (Lab L, gaussian 0.15 mm) < LTH = beard; the lips (Lab a, gaussian 0.2 mm, > ATH; holes filled,
grown 0.15 mm) stay SKIN, so the mouth line is never black (RULES 4.3).  Pieces < 0.8 mm2 dropped, holes < 0.8 mm2
filled, edge smoothed 0.25 mm.  Only skin/black faces of the groom are redrawn (collar, ears untouched).
Measured route: sculpt roughness (beard.py) failed, beard 0.076 vs skin 0.063 -> patchy beard, black mouth line.
in: views/eye_cls.npy, views/eye_ids_printable.npy, views/eye_args.txt, labels.npy
out: views/face_cls.npy, views/face_args.txt, ../renders/beard_design.png
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[3] / "scripts"))
import eyes_pixar as E  # noqa: E402
from colorspace import srgb_to_lab  # noqa: E402

LTH, ATH = float(sys.argv[1]) if len(sys.argv) > 1 else 45.0, float(sys.argv[2]) if len(sys.argv) > 2 else 24.0
WIN = (17.0, 51.0, 98.5, 114.0)
z = np.load(H / "printable.npz")
lab = np.load(H / (sys.argv[3] if len(sys.argv) > 3 else "labels.npy")).astype(int)
P = np.load(H / "person.npy").astype(int)
t = np.asarray(srgb_to_lab(z["rgb"] / 255.0))
cls = np.load(H / "views" / "eye_cls.npy")
J = np.load(H / "views" / "eye_ids_printable.npy")
x0, x1, z0, z1 = WIN
r0, r1 = int((E.Z1 - z1) * E.PPM), int((E.Z1 - z0) * E.PPM)
c0, c1 = int((x0 - E.X0) * E.PPM), int((x1 - E.X0) * E.PPM)
Jw = J[r0:r1, c0:c1]; ok = Jw >= 0; f = np.maximum(Jw, 0)
edit = ok & (P[f] == 1) & np.isin(lab[f], [0, 1])
L = ndi.gaussian_filter(np.where(ok, t[f, 0], 80.0), 0.15 * E.PPM)
A = ndi.gaussian_filter(np.where(ok, t[f, 1], 0.0), 0.2 * E.PPM)
lips = ndi.binary_fill_holes(A > ATH)
cc, k = ndi.label(lips)
if k:
    big = np.argmax(ndi.sum(lips, cc, range(1, k + 1))) + 1
    lips = ndi.binary_dilation(cc == big, iterations=int(0.15 * E.PPM))
beard = edit & (L < LTH) & ~lips
mm2 = E.PPM ** 2
beard = ndi.binary_opening(beard, iterations=int(0.1 * E.PPM))
cc, k = ndi.label(beard)
sz = ndi.sum(beard, cc, range(1, k + 1))
beard = np.isin(cc, 1 + np.flatnonzero(sz >= 0.8 * mm2))
hole = ndi.binary_fill_holes(beard) & ~beard
cc, k = ndi.label(hole)
sz = ndi.sum(hole, cc, range(1, k + 1))
beard |= np.isin(cc, 1 + np.flatnonzero(sz < 0.8 * mm2))
beard = (ndi.gaussian_filter(beard.astype(float), 0.25 * E.PPM) > 0.5) & edit & ~lips
w = np.where(edit, np.where(beard, 1, 0), -1)
blk = cls[r0:r1, c0:c1]
blk[w >= 0] = w[w >= 0]
np.save(H / "views" / "face_cls.npy", cls)
args = (H / "views" / "eye_args.txt").read_text().strip() + " --win %.2f %.2f %.2f %.2f" % WIN
(H / "views" / "face_args.txt").write_text(args)
print(f"beard {beard.sum() / mm2:.1f} mm2 (front), lips kept skin {lips.sum() / mm2:.1f} mm2")
img = z["rgb"][f].astype(np.uint8).copy(); img[~ok] = 230
des = img.copy(); des[w == 1] = [24, 24, 28]; des[w == 0] = [222, 164, 133]; des[lips & edit] = [240, 150, 150]
Image.fromarray(np.vstack([img, des])).save(H.parent / "renders" / "beard_design.png")
print(args)
