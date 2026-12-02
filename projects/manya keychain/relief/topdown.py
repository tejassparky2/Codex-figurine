"""Top-down orthographic view of a flat relief 3MF.

render_3mf.py orbits the Z axis horizontally, so on a part that lies flat it
only ever shows edge-on profiles -- and from the far side the art reads
mirrored, which looks like a modelling fault but is not. This renders the view
the slicer shows on the build plate: camera on +Z, screen X = world X.
"""
import sys, numpy as np
sys.path.insert(0, "scripts")
from mesh3mf import read_3mf
from PIL import Image

src, out = sys.argv[1], sys.argv[2]
S = float(sys.argv[3]) if len(sys.argv) > 3 else 12.0
d = read_3mf(src)
v = np.asarray(d.mesh.vertices, float); f = np.asarray(d.mesh.triangles, int)
ci = np.asarray(d.mesh.face_color_index).astype(np.int32)
pal = np.array([[int(h[1+2*k:3+2*k], 16) for k in range(3)] for h in d.colorgroup], float)

lo, hi = v.min(0), v.max(0)
W = int((hi[0]-lo[0])*S)+1; H = int((hi[1]-lo[1])*S)+1
img = np.ones((H, W, 3)) * 0.97
p = v[f]
n = np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0])
ln = np.linalg.norm(n, axis=1); ln[ln == 0] = 1; n /= ln[:, None]
vis = n[:, 2] > 0
p, nn, cc = p[vis], n[vis], ci[vis]
lam = np.clip(0.30 + 0.70*nn[:, 2], 0, 1)
for t in np.argsort(p[:, :, 2].mean(1)):
    tri = p[t]
    sx = np.clip(((tri[:, 0]-lo[0])*S).astype(int), 0, W-1)
    sy = np.clip((H-1-(tri[:, 1]-lo[1])*S).astype(int), 0, H-1)
    img[sy.min():sy.max()+1, sx.min():sx.max()+1] = pal[cc[t]]/255.0*lam[t]
Image.fromarray((img*255).astype(np.uint8)).save(out)
print("-> %s  (%d x %d px)" % (out, W, H))
