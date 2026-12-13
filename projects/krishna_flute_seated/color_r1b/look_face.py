"""r1b T0: relief + clay + r1 labels of the whole face in the head frame -> check/face_relief.png"""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r
from PIL import Image
z, V, F, L = r.load(r.R1 / "work/krishna_r1.npz")
c = V[F].mean(1); a, b, hh = r.abh(c)
keep = (np.abs(a) < 20) & (b > -22) & (b < 20) & (hh > -8)
PPM = 40
rr = r.RL.relief(V, F, (0.0, -3.0), 15.0, PPM, rad=1.5, ball=8.0, keep=keep)
g = rr["g"]; rel = np.nan_to_num(rr["rel"], nan=0); fid = g["fid"]; ok = fid >= 0
im = (np.clip(rel / 0.6, 0, 1) * 255).astype(np.uint8)
pal = np.array([[230, 186, 168], [20, 20, 22], [244, 244, 244], [212, 175, 55], [255, 204, 51], [0, 181, 27]], np.uint8)
lab = np.full(fid.shape + (3,), 255, np.uint8); lab[ok] = pal[L[fid[ok]]]
np.savez_compressed(r.WB / "face_relief.npz", rel=rr["rel"], h=rr["h"], fid=fid, a=g["a"], b=g["b"])
Image.fromarray(np.concatenate([np.stack([im] * 3, -1), lab], 1)).save(r.CK / "face_relief.png")
print("rel p50/90/99", np.nanpercentile(rr["rel"][ok], [50, 90, 99]))
