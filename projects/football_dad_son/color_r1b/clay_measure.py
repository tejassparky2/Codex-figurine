"""color_r1b: measure the dad's beard clay in his face frame (intake): front height map H (40 px/mm), fitted skin
base B (gaussian 1.0 mm), relief R = H - B, roughness Q = local RMS of R (0.35 mm).  Saves work/claymap.npz + a PNG.
usage: clay_measure.py turned.npz out_prefix"""
import sys
sys.path.insert(0, "projects/football_dad_son/color_r1"); sys.path.insert(0, "projects/football_dad_son/color_r1/face")
import numpy as np, hmap, ffcam
from scipy import ndimage as ndi
from PIL import Image
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]; P = z["person"]
t = np.radians(-15.0); c_, s_ = np.cos(t), np.sin(t)
Vi = V @ np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]]).T + np.array([0, 0, 1.0])
o, eu, ev, en, _ = ffcam.frame("person1")
c = Vi[F].mean(1); q = c - o; ca, cb = q @ eu, q @ ev
keep = (P == 0) & (np.linalg.norm(q, axis=1) < 34) & (cb < -9) & (cb > -32) & (np.abs(ca) < 15)
g = hmap.grid(Vi, F, keep, o, eu, ev, en, ab=(0.0, -20.0), half=13.0, ppm=40)
H = g["h"]; ok = np.isfinite(H)
idx = ndi.distance_transform_edt(~ok, return_distances=False, return_indices=True)
Hf = H[tuple(idx)]
B = ndi.gaussian_filter(Hf, 1.0 * 40)
R = np.where(ok, Hf - B, 0)
Q = np.sqrt(ndi.gaussian_filter(R ** 2, 0.35 * 40))
fl = L[np.clip(g["fid"], 0, None)]; fl = np.where(g["fid"] >= 0, fl, 255)
np.savez(sys.argv[2] + ".npz", H=H, B=B, R=R, Q=Q, A=g["a"], Bc=g["b"], fl=fl, fid=g["fid"])
blk = fl == 1; skn = fl == 0
print("Q black p10/50/90", np.percentile(Q[blk], [10, 50, 90]).round(3), " Q skin p50/90/99", np.percentile(Q[skn], [50, 90, 99]).round(3))
print("R black mean", R[blk].mean().round(3), "R skin mean", R[skn].mean().round(3))
# goatee block height: H minus a wide base (3 mm) inside vs. ring outside
Bw = ndi.gaussian_filter(Hf, 3.0 * 40)
print("block: (H-Bw) black mean", (Hf - Bw)[blk].mean().round(3), "skin near (<1.5 mm) mean",
      (Hf - Bw)[skn & (ndi.distance_transform_edt(~blk) < 60)].mean().round(3))
qi = np.clip(Q / 0.12, 0, 1); ri = np.clip(R / 0.3 * 0.5 + 0.5, 0, 1)
img = np.concatenate([(qi * 255).astype(np.uint8), (ri * 255).astype(np.uint8), (blk * 255).astype(np.uint8)], 1)
Image.fromarray(img).save(sys.argv[2] + ".png")
