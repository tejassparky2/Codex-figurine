"""r1e E1 probe: face-frame height map (frame hidden) round each eye; relief + curvature images with the r1d labels
outlined, to trace the sculpted openings.  usage: e1_probe.py final_groom.npz frame.npy out.png"""
import sys, os
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1e, hmap  # noqa
z = r1e.load(sys.argv[1], "groom"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
fr = np.load(sys.argv[2]); cap = z["cap"].astype(bool)
o, eu, ev, en, _ = r1e.frame("groom")
PPM = 80
tiles = []
for ab in ((-4.0, -0.3), (4.0, -0.3)):
    g = hmap.grid(V, F, ~fr & ~cap, o, eu, ev, en, ab=ab, half=3.2, ppm=PPM)
    h = g["h"].copy(); ok = np.isfinite(h); h[~ok] = np.nanmin(h)
    rel = h - ndi.gaussian_filter(h, 0.5 * PPM)
    lab = np.where(g["fid"] >= 0, L[np.clip(g["fid"], 0, None)], -1)
    def norm(x, lo, hi):
        return np.clip((x - lo) / (hi - lo) * 255, 0, 255).astype(np.uint8)
    im = np.stack([norm(rel, -0.3, 0.3)] * 3, -1)
    edge = (ndi.morphological_gradient(lab, size=3) > 0)
    im[edge] = [255, 0, 0]
    tiles.append(Image.fromarray(im))
    # second: h itself (shaded)
    gy, gx = np.gradient(ndi.gaussian_filter(h, 1.0))
    sh = norm(-(gx + gy), -0.05, 0.05)
    im2 = np.stack([sh] * 3, -1); im2[edge] = [255, 0, 0]
    tiles.append(Image.fromarray(im2))
    np.save(os.path.join(os.path.dirname(sys.argv[3]), f"probe_h_{int(ab[0])}.npy"), np.stack([g["a"], g["b"], g["h"]]))
r1e.row(tiles).save(sys.argv[3])
