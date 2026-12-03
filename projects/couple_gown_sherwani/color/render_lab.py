"""Clean ortho render of labels (face-ID raster, no splat holes).
usage: render_lab.py mesh.npz labels.npy|- out.png --box X0 X1 Z0 Z1 [--ppm 20] [--back]
  mesh.npz with `l` and labels '-' uses its own labels.  Camera looks along +y (front) or -y (--back)."""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eyes_pixar as E  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("mesh"); ap.add_argument("labels"); ap.add_argument("out")
ap.add_argument("--box", type=float, nargs=4, default=[-58, 58, 0, 152])
ap.add_argument("--ppm", type=float, default=6.0)
ap.add_argument("--back", action="store_true")
a = ap.parse_args()
z = np.load(a.mesh)
V, F = z["v"].astype(np.float64).copy(), z["f"].astype(np.int64)
lab = np.asarray(z["l"]).astype(int) if a.labels == "-" else np.load(a.labels).astype(int)
if a.back:
    V[:, 0] *= -1; V[:, 1] *= -1
E.X0, E.X1, E.Z0, E.Z1, E.PPM = a.box[0], a.box[1], a.box[2], a.box[3], a.ppm
E.W, E.HH = int((E.X1 - E.X0) * E.PPM), int((E.Z1 - E.Z0) * E.PPM)
c = V[F].mean(1)
sel = (c[:, 0] > E.X0 - 1) & (c[:, 0] < E.X1 + 1) & (c[:, 2] > E.Z0 - 1) & (c[:, 2] < E.Z1 + 1)
J = E.id_map(V, F, sel, E.context())
n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
PAL = np.array([[222, 164, 133], [24, 24, 28], [250, 250, 250], [239, 193, 58], [133, 76, 131], [255, 0, 255]], float)
light = np.array([0.35, -0.8, 0.45]); light /= np.linalg.norm(light)
sh = 0.62 + 0.38 * np.clip(n @ light, 0, 1)
f = np.maximum(J, 0)
img = PAL[np.minimum(lab[f], len(PAL) - 1)] * sh[f][..., None]
img[J < 0] = 245
Image.fromarray(img.clip(0, 255).astype(np.uint8)).save(a.out)
print(a.out, img.shape[1], "x", img.shape[0])
