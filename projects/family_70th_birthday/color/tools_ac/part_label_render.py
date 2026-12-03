"""Ortho label render of a part npz.  usage: gp_render.py part.npz out.png X0 X1 Z0 Z1 PPM [front|back|left|right]"""
import sys
import json
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, r"C:\Users\tejas\Documents\figurines\projects\couple_gown_sherwani\color")
import eyes_pixar as E  # noqa: E402

p, out = sys.argv[1], sys.argv[2]
X0, X1, Z0, Z1, PPM = map(float, sys.argv[3:8])
view = sys.argv[8] if len(sys.argv) > 8 else "front"
z = np.load(p)
V, F = z["v"].astype(np.float64).copy(), z["f"].astype(np.int64)
lab = np.asarray(z["l"]).astype(int)
cx = (V[:, 0].min() + V[:, 0].max()) / 2
if view == "back":
    V[:, 0] = 2 * cx - V[:, 0]; V[:, 1] *= -1
elif view in ("left", "right"):
    x, y = V[:, 0].copy() - cx, V[:, 1].copy()
    if view == "right":   # camera from +x side looking -x: screen x = -y... keep simple
        V[:, 0], V[:, 1] = y + cx, -x
    else:
        V[:, 0], V[:, 1] = -y + cx, x
E.X0, E.X1, E.Z0, E.Z1, E.PPM = X0, X1, Z0, Z1, PPM
E.W, E.HH = int((X1 - X0) * PPM), int((Z1 - Z0) * PPM)
c = V[F].mean(1)
sel = (c[:, 0] > X0 - 1) & (c[:, 0] < X1 + 1) & (c[:, 2] > Z0 - 1) & (c[:, 2] < Z1 + 1)
J = E.id_map(V, F, sel, E.context())
n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
pal = json.load(open(r"C:\Users\tejas\Documents\figurines\projects\family_70th_birthday\color\palette.json"))["palette"]
PAL = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in pal] + [[255, 0, 255]], float)
light = np.array([0.35, -0.8, 0.45]); light /= np.linalg.norm(light)
sh = 0.55 + 0.45 * np.clip(n @ light, 0, 1)
f = np.maximum(J, 0)
img = PAL[np.minimum(lab[f], len(PAL) - 1)] * sh[f][..., None]
img[J < 0] = 245
Image.fromarray(img.clip(0, 255).astype(np.uint8)).save(out)
print(out, img.shape[1], "x", img.shape[0])
