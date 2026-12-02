"""Front-on orthographic view of one figure's face, alone, with a depth buffer.

Each pixel keeps the vertex nearest the camera, so the image doubles as a map
from pixel to 3D point: pick a feature in 2D, read its position in 3D. The
partner is left out, so nothing occludes the face being measured.

python facecam.py <who> <view_dir_x,y,z> <centre_x,y,z> <out_prefix>
"""
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw
J = Path(__file__).resolve().parent
who = sys.argv[1]
vd = np.array([float(t) for t in sys.argv[2].split(',')]); vd /= np.linalg.norm(vd)   # camera looks along vd
ctr = np.array([float(t) for t in sys.argv[3].split(',')])
OUT = sys.argv[4]
SPAN, S = 34.0, 16                       # mm across, px per mm (vertices ~0.15 mm apart -> ~2.5 px)
d = np.load(J/('%s_r.npz' % who)); v, c = d['v'], d['c']
up = np.array([0,0,1.0]); right = np.cross(vd, up); right /= np.linalg.norm(right); up = np.cross(right, vd)
rel = v - ctr
x = rel @ right; y = rel @ up; depth = -(rel @ vd)          # larger = nearer the camera
m = (np.abs(x) < SPAN/2) & (np.abs(y) < SPAN/2)
N = int(SPAN*S)
px = ((x[m] + SPAN/2)*S).astype(int); py = ((SPAN/2 - y[m])*S).astype(int)
idx = np.where(m)[0]
zbuf = np.full((N, N), -np.inf); vid = -np.ones((N, N), np.int64)
order = np.argsort(depth[idx])                                  # far first, near overwrites
for dx in (-1, 0, 1, 2):
    for dy in (-1, 0, 1, 2):
        X = np.clip(px[order]+dx, 0, N-1); Y = np.clip(py[order]+dy, 0, N-1)
        zbuf[Y, X] = depth[idx[order]]; vid[Y, X] = idx[order]
img = np.full((N, N, 3), 245, np.uint8)
ok = vid >= 0
img[ok] = np.clip(c[vid[ok]], 0, 255).astype(np.uint8)
im = Image.fromarray(img); dr = ImageDraw.Draw(im)
for k in range(-16, 17, 2):
    p = int((k + SPAN/2)*S)
    dr.line([(p,0),(p,6)], fill=(0,0,0)); dr.line([(0,p),(6,p)], fill=(0,0,0))
im.save(OUT + '.png')
np.savez_compressed(OUT + '_map.npz', vid=vid, right=right, up=up, vd=vd, ctr=ctr, S=S, SPAN=SPAN)
print('wrote', OUT + '.png', im.size)
