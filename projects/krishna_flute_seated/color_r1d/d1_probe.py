"""r1d probe: clay roughness round the mouth on the face grid (r1c c2 frame: centre (0,-3), half 15, 40 px/mm)."""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r
from scipy import ndimage as ndi
from PIL import Image
PPM = 40
z, V, F, L = r.load(sys.argv[1])
c = V[F].mean(1); a, b, hh = r.abh(c)
keep = (np.abs(a) < 20) & (b > -22) & (b < 20) & (hh > -8)
rr = r.RL.relief(V, F, (0.0, -3.0), 15.0, PPM, rad=1.5, ball=8.0, keep=keep)
g = rr["g"]; fid = g["fid"]; ok = fid >= 0
rel = np.nan_to_num(rr["rel"], nan=0)
hp = rel - ndi.gaussian_filter(rel, 0.3 * PPM)
rough = np.sqrt(ndi.gaussian_filter(hp ** 2, 0.35 * PPM))
np.savez_compressed("work/probe.npz", rough=rough, rel=rel, fid=fid, A=g["a"], B=g["b"])
Lim = np.where(ok, L[np.maximum(fid, 0)], -1)
pal = np.array([[230, 186, 168], [20, 20, 22], [244, 244, 244], [212, 175, 55], [255, 204, 51], [0, 181, 27]], np.uint8)
im = np.full(rel.shape + (3,), 255, np.uint8); im[ok] = pal[np.clip(Lim[ok], 0, 5)]
rg = (np.clip(rough / 0.06, 0, 1) * 255).astype(np.uint8)
print("rough pct skin", np.percentile(rough[ok & (Lim == 0)], [10, 50, 75, 90]), "black", np.percentile(rough[ok & (Lim == 1)], [10, 25, 50, 90]))
sub = (slice(600, 1200), slice(200, 1000))
Image.fromarray(np.concatenate([im[sub], np.stack([rg[sub]] * 3, -1)], 1)).save("check/probe_rough.png")
