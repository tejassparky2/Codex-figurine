"""clay crease map (laplacian of the height map at ~0.12 mm) with label edges and a mm grid. usage: IN OUT CAM win ppm [sigma_mm]"""
import sys, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import j1_probe as j
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
V, F, L = j.load(sys.argv[1]); win = [float(t) for t in sys.argv[4].split(",")]; ppm = int(sys.argv[5]); s = float(sys.argv[6]) if len(sys.argv) > 6 else 0.12
hm, fid, lab, vis, clay = j.probe(V, F, L, j.cam_of(sys.argv[3]), win, ppm)
ok = np.isfinite(hm); _, ind = ndi.distance_transform_edt(~ok, return_indices=True); h = hm[ind[0], ind[1]]
lp = ndi.gaussian_laplace(h, s * ppm) * ppm * ppm; g = np.clip(128 - lp * float(__import__("os").environ.get("GAIN", 40)), 0, 255).astype(np.uint8)
im = np.stack([g] * 3, -1)
for k, col in ((0, (230, 120, 90)), (4, (200, 0, 255)), (5, (255, 140, 0)), (6, (200, 180, 0))):
    m = lab == k; im[m & ~ndi.binary_erosion(m)] = col
im = Image.fromarray(im); d = ImageDraw.Draw(im)
for t in np.arange(np.ceil(win[0]), win[1]):
    x = (t - win[0]) * ppm; d.line([(x, 0), (x, im.height if t % 5 == 0 else 8)], fill=(90, 90, 255)); d.text((x + 2, 8), f"{t:g}", fill=(0, 0, 255))
for t in np.arange(np.ceil(win[2]), win[3]):
    y = (win[3] - t) * ppm; d.line([(0, y), (im.width if t % 5 == 0 else 8, y)], fill=(90, 90, 255)); d.text((10, y - 5), f"{t:g}", fill=(0, 0, 255))
im.save(sys.argv[2]); print(im.size)
