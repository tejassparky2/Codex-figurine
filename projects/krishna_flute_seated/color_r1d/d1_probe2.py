import numpy as np
from scipy import ndimage as ndi
from PIL import Image
d = np.load("work/probe.npz"); rough = d["rough"]; fid = d["fid"]
import sys
sys.path.insert(0, "../color_r1c"); import r
z, V, F, L = r.load("work/d0.npz")
ok = fid >= 0; Lim = np.where(ok, L[np.maximum(fid, 0)], -1)
bk = Lim == 1; e = bk ^ ndi.binary_erosion(bk, iterations=2)
sub = (slice(650, 1150), slice(300, 900))
tiles = []
for s in (0.04, 0.08, 0.12):
    m = rough > s
    im = np.stack([(np.clip(rough / 0.2, 0, 1) * 255).astype(np.uint8)] * 3, -1)
    im[m] = (im[m] * 0.5 + np.array([0, 90, 200]) * 0.5).astype(np.uint8)
    im[e] = (255, 0, 0)
    tiles.append(im[sub])
Image.fromarray(np.concatenate(tiles, 1)).save("check/probe_rough2.png")
