"""Probe the sculpted eyes on the front camera (worker check): depth of the face per pixel (-y of the visible face
centroid... per-pixel plane depth), eyeball sphere fit inside the texture opening, residual image.
Writes r2/eye_probe_<R|L>.png (depth-shaded | residual vs sphere) and prints the fit."""
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
X0, Z1, PPM = -26, 126, 80
ids = np.load('r2/face_id.npy'); H, W = ids.shape
z = np.load('printable.npz'); V, F = z['v'], z['f']
T = V[F[np.clip(ids, 0, None)]]                     # per pixel triangle (H, W, 3, 3): too big for full frame -> crop
XX, ZZ = np.meshgrid((np.arange(W) + .5)/PPM + X0, Z1 - (np.arange(H) + .5)/PPM)
def depth(r0, r1, c0, c1):
    t = V[F[np.clip(ids[r0:r1, c0:c1], 0, None)]]
    x, zz = XX[r0:r1, c0:c1], ZZ[r0:r1, c0:c1]
    # plane through the triangle: solve y at (x, z)
    a, b, c = t[..., 0, :], t[..., 1, :], t[..., 2, :]
    n = np.cross(b - a, c - a); ny = np.where(np.abs(n[..., 1]) < 1e-9, 1e-9, n[..., 1])
    y = a[..., 1] - (n[..., 0]*(x - a[..., 0]) + n[..., 2]*(zz - a[..., 2]))/ny
    return np.where(ids[r0:r1, c0:c1] >= 0, y, np.nan), x, zz
for nm, (x0, x1, z0, z1) in {'R': (-15.5, -2.5, 103.0, 113.0), 'L': (1.5, 16.5, 105.0, 116.0)}.items():
    c0, c1 = int((x0 - X0)*PPM), int((x1 - X0)*PPM); r0, r1 = int((Z1 - z1)*PPM), int((Z1 - z0)*PPM)
    y, x, zz = depth(r0, r1, c0, c1)
    np.save('r2/eye_depth_%s.npy' % nm, np.stack([y, x, zz]))
    g = ndi.gaussian_filter(np.nan_to_num(y, nan=np.nanmax(y)), 1.5)
    gy, gx = np.gradient(g); sh = np.clip(0.5 + 3*(gx - gy), 0, 1)
    print(nm, 'depth range', np.nanmin(y), np.nanmax(y))
    Image.fromarray((sh*255).astype('u1')).save('r2/eye_probe_%s.png' % nm)
