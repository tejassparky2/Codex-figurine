"""A1 step 1: intake mesh (150 mm overall, Z up) -> front to -Y (intake turned the model 90 deg the wrong way:
the face looked along -X), per-face rgb + parent id, rough colour class.  Writes work/raw150.npz (v f l rgb parent)."""
import sys, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import lab
d = np.load(sys.argv[1]); v = d["v"].astype(np.float64); f = d["f"].astype(np.int64)
R = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]])         # +90 about Z: -X -> -Y
v = v @ R.T
v[:, :2] -= (v[:, :2].min(0) + v[:, :2].max(0)) / 2; v[:, 2] -= v[:, 2].min()
frgb = lab.face_rgb(f, d["rgb"]).astype(np.uint8)
L = lab.classes(frgb.astype(np.float32))
np.savez(sys.argv[2], v=v.astype(np.float32), f=f.astype(np.int32), l=L, rgb=frgb, parent=np.arange(len(f), dtype=np.int32),
         kind=np.zeros(len(f), np.int8))
print("bbox", v.min(0).round(2), v.max(0).round(2), "classes", np.bincount(L, minlength=6))
