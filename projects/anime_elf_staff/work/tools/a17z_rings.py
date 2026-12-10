"""A17z: rounded moon cross-section without a Bevel modifier (unclamped bevel tore the horn tips: genus 6; clamped it stayed
a flat slab). Inset rings of the smoothed outline from a 2D distance field (0.02 mm grid): ring k = outline inset by
R(1 - cos th_k) at half-height h0 + R sin th_k, R = MOON_BEV, h0 = MOON_T/2 - R -> near half-round edge. Each ring is split at
the points nearest the two horn tips and resampled to fixed counts so the loft never twists. -> a17z_moon_rings.json"""
import json, numpy as np
from scipy import ndimage
from skimage import measure
from matplotlib.path import Path
F = json.load(open("a17z_frame.json")); poly = np.array(F["moon_poly"]); tips = np.array(F["tips"])
MOON_T, R, NSEG = 3.6, 1.7, 10; h0 = MOON_T / 2 - R; g = 0.02
lo = poly.min(0) - 1; hi = poly.max(0) + 1; xs = np.arange(lo[0], hi[0], g); ys = np.arange(lo[1], hi[1], g)
X, Y = np.meshgrid(xs, ys); inside = Path(poly).contains_points(np.c_[X.ravel(), Y.ravel()]).reshape(X.shape)
dist = ndimage.distance_transform_edt(inside) * g - ndimage.distance_transform_edt(~inside) * g
RHO = 0.8   # A17z: round horn tips (art tips are blunt, ~1.6 mm wide): morphological opening of the outline by a 0.8 mm disc
er = dist > RHO; opened = ndimage.distance_transform_edt(~er) * g <= RHO
dist = ndimage.distance_transform_edt(opened) * g - ndimage.distance_transform_edt(~opened) * g
N1, N2 = 260, 220
def ring(delta):
    cs = measure.find_contours(dist, delta); c = max(cs, key=len); C = np.c_[xs[0] + c[:, 1] * g, ys[0] + c[:, 0] * g]
    if np.sum(C[:, 0] * np.roll(C[:, 1], -1) - np.roll(C[:, 0], -1) * C[:, 1]) < 0: C = C[::-1]
    a = int(np.argmin(np.linalg.norm(C - tips[0], axis=1))); C = np.roll(C, -a, axis=0)
    b = int(np.argmin(np.linalg.norm(C - tips[1], axis=1)))
    def rs(S, n):
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))]; q = np.linspace(0, s[-1], n, endpoint=False)
        return np.c_[np.interp(q, s, S[:, 0]), np.interp(q, s, S[:, 1])]
    return np.r_[rs(C[:b + 1], N1), rs(np.r_[C[b:], C[:1]], N2)], len(cs)
rings = []
for k in range(NSEG + 1):
    th = np.pi / 2 * k / NSEG; dl = max(R * (1 - np.cos(th)), 0.005) if k else 0.005; zz = h0 + R * np.sin(th)
    if k == NSEG: dl = R * (1 - np.cos(th)) - 0.0
    C, nc = ring(dl if k < NSEG else R * 0.999); rings.append(dict(z=float(zz), pts=C.tolist(), ncont=nc))
    print("ring %d inset %.3f z %.3f contours %d" % (k, dl, zz, nc))
json.dump(dict(note=__doc__, h0=h0, R=R, rings=rings), open("a17z_moon_rings.json", "w"))
