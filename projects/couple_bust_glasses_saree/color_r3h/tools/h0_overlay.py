"""r3h: label boundaries drawn on the lit clay of a probe raster (h0_probe), crop + zoom.  usage: h0_overlay.py PREFIX x0 y0 x1 y1 zoom OUT"""
import sys, numpy as np
from scipy import ndimage as ndi
from PIL import Image
p = sys.argv[1]; x0, y0, x1, y1 = (int(t) for t in sys.argv[2:6]); zm = int(sys.argv[6])
r = np.load(p + "_ras.npz"); lab = r["lab"]; im = np.array(Image.open(p + "_lab_clay.png")); W = lab.shape[1]
clay = im[:, W:].copy(); vis = im[:, :W]
col = {1: (255, 40, 40), 2: (0, 160, 255)}
for k, c in col.items():
    m = lab == k; e = m & ~ndi.binary_erosion(m); clay[e] = c
out = np.concatenate([vis[y0:y1, x0:x1], clay[y0:y1, x0:x1]], 1)
Image.fromarray(out).resize((out.shape[1] * zm, out.shape[0] * zm), Image.NEAREST).save(sys.argv[7])
