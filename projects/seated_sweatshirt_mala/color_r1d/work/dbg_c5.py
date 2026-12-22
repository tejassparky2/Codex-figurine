import sys, json
from pathlib import Path
sys.path.insert(0, str(Path("../color_r1").resolve()))
import numpy as np, job
sys.path.insert(0, str(job.H / "tools"))
import hmap, cv2
from scipy import ndimage as ndi
z = np.load("final_r1d_v4.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
h = job.head(); o = h["origin"]
enW = np.array([0., -1., 0.]); evW = np.array([0., 0., 1.]); euW = np.cross(evW, enW); euW = euW if euW @ h["right"] > 0 else -euW
p = np.array([20.99, -31.614, 71.013]) + np.array(sys.argv[1:4], float) if len(sys.argv) > 3 else np.array([20.99, -31.614, 71.013])
q = p - o; PPM = 50
g = hmap.grid(V, F, np.ones(len(F), bool), o, euW, evW, enW, ab=(q @ euW, q @ evW), half=2.0, ppm=PPM)
ok = g["fid"] >= 0; fc = np.maximum(g["fid"], 0)
Hf = np.where(ok, g["h"], np.nanmedian(g["h"][ok]))
r = 10; yy, xx = np.mgrid[-r:r+1, -r:r+1]; dk = xx**2 + yy**2 <= 100
th = Hf - ndi.grey_opening(Hf, footprint=dk); E = ndi.gaussian_filter(np.where(ok, th, 0), 10)
gy, gx = np.gradient(Hf, 1/PPM); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
lab = np.zeros(ok.shape + (3,), np.uint8); cols = np.array([[132,160,193],[20,20,20],[240,240,240],[0,0,200]], np.uint8)
lab[ok] = cols[L[fc][ok]]
def v(x, lo, hi): return cv2.cvtColor((np.clip((x-lo)/(hi-lo), 0, 1)*255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
im = np.concatenate([v(Hf, np.percentile(Hf, 2), np.percentile(Hf, 99.5)), v(E, 0, 0.012), v(slope, 0, 90), lab], 1)
cv2.imwrite("work/dbg_c5.png", im)
sk = ok & (L[fc] == 0)
print("E on skin p50/p90/p99", np.percentile(E[sk], [50, 90, 99]).round(4), "slope>60 frac on skin", round(float((slope[sk] > 60).mean()), 3))
