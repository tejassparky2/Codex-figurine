"""l2_depth.py MESH.npz OUT.jpg [PPM=120 SIZE=0.9] : r8l, the clay OPENING of each eye as a recess: depth = grey closing of the face-frame
height map (square SIZE mm, separable) minus the height; panels per eye: clay | paint with the depth contours 0.05 / 0.10 / 0.15 mm (yellow /
orange / red) | depth map (white 0 .. black 0.4 mm).  Saves work/r8l/depth_<eye>.npz (a, b grid, depth, label, fid) for l3."""
import sys, os
import numpy as np, cv2
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
import importlib.util
sp_ = importlib.util.spec_from_file_location("f3", os.path.join(HERE, "f3_eyes.py")); f3 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(f3)
PPM = int(sys.argv[3]) if len(sys.argv) > 3 else 120; SIZE = float(sys.argv[4]) if len(sys.argv) > 4 else 0.9
WINS = {"l": (-7.8, -1.4, -1.5, 1.3), "r": (3.6, 9.9, -1.0, 1.9)}
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
o, eu, ev, en = fgrid.frame(); C = V[F].mean(1); keep = np.linalg.norm(C - o, axis=1) < 16
rows = []; PAL = np.array(f3.PAL, float)
for s, (a0, a1, b0, b1) in WINS.items():
    g = fgrid.grid(V, F, keep, o, eu, ev, en, a0, a1, b0, b1, PPM); fid = g["fid"]; ok = fid >= 0
    h = np.where(ok, g["h"], np.nanmin(g["h"])); k = int(round(SIZE * PPM)) | 1
    dep = ndi.grey_closing(h, size=(k, k)) - h
    lab = np.where(ok, L[np.clip(fid, 0, None)], -1)
    np.savez(os.path.join(os.path.dirname(sys.argv[2]), f"depth_{s}.npz"), a=g["a"], b=g["b"], depth=dep, lab=lab, fid=fid, h=h)
    clay = fgrid.shade(V, F, g); paint = fgrid.shade(V, F, g, L, PAL)
    for im in (clay, paint):
        for th, col in ((0.05, (255, 230, 0)), (0.10, (255, 140, 0)), (0.15, (230, 0, 0))):
            m = dep > th; e = np.zeros(m.shape, bool); e[:, 1:] |= m[:, 1:] != m[:, :-1]; e[1:] |= m[1:] != m[:-1]; im[e] = col
    dimg = np.repeat((255 * (1 - np.clip(dep / 0.4, 0, 1))).astype(np.uint8)[..., None], 3, 2)
    ims = [fgrid.gridlines(x, g, 0.5) for x in (clay, paint, dimg)]
    for im in ims:
        for nm in ("inner", "outer"):
            ca, cb = f3.EYES[s][nm]; cv2.circle(im, (int((ca - a0) * PPM), int((b1 - cb) * PPM)), 4, (255, 0, 255), -1)
    rows.append(np.hstack(ims))
w = max(r.shape[1] for r in rows); rows = [np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0)), constant_values=255) for r in rows]
cv2.imwrite(sys.argv[2], np.vstack(rows)[..., ::-1], [1, 92]); print(sys.argv[2])
