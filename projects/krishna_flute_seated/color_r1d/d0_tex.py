"""r1d d0: r1c + per-face texture (rgb = color_r1/work/base.npz rgb[parent]) so face_features / face_gate find the face
with MediaPipe on the texture.  in color_r1c/work/krishna_r1c.npz -> work/d0.npz"""
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
z = dict(np.load(H.parent / "color_r1c/work/krishna_r1c.npz"))
b = np.load(H.parent / "color_r1/work/base.npz")
z["rgb"] = b["rgb"][z["parent"]]
np.savez(H / "work/d0.npz", **z)
print(len(z["f"]), z["rgb"].dtype, z["rgb"][:2])
