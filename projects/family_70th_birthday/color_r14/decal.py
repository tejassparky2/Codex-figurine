"""Apply a 2-D design drawn in a local frame to the mesh: cut the triangles along the outline (signed distance = 0)
and label the faces. Only the visible skin surface of the frame is touched (height gate against the frame's
height map), never faces in `keep` (glasses frames, hair mass)."""
import numpy as np
from scipy import ndimage as ndi
import cut


def samp(img, a, b, half, ppm):
    x = (a + half) * ppm - 0.5; y = (half - b) * ppm - 0.5
    return ndi.map_coordinates(img, [y, x], order=1, mode="nearest")


def sdf(mask, ppm, smooth_px=1.5):
    sd = ndi.distance_transform_edt(~mask) - ndi.distance_transform_edt(mask)
    return ndi.gaussian_filter(sd.astype(np.float32), smooth_px) / ppm


class Frame:
    def __init__(self, c, r, u, n, half, ppm, Hm, gate=(-1.5, 0.6)):
        self.c, self.r, self.u, self.n = map(np.asarray, (c, r, u, n)); self.half = half; self.ppm = ppm; self.Hm = Hm; self.gate = gate

    def coords(self, P):
        d = P - self.c; return d @ self.r, d @ self.u, d @ self.n

    def on_surface(self, P):
        a, b, h = self.coords(P); inb = (np.abs(a) < self.half - 0.2) & (np.abs(b) < self.half - 0.2)
        top = np.full(len(a), -99.0); top[inb] = samp(self.Hm, a[inb], b[inb], self.half, self.ppm)
        return inb & (h - top > self.gate[0]) & (h - top < self.gate[1]), a, b

    def s(self, img, a, b):
        return samp(img, a, b, self.half, self.ppm)


def apply(V, F, arrays, fr, vmask_fn, fields_fn, radius):
    """arrays: list of per-face arrays (carried through cuts). vmask_fn(F, arrays) -> bool per vertex allowed.
    fields_fn(a, b) -> list of scalar fields to cut along. returns V, F, arrays"""
    nf = len(fields_fn(np.zeros(1), np.zeros(1)))
    for k in range(nf):
        vm = np.flatnonzero((np.linalg.norm(V - fr.c, axis=1) < radius) & vmask_fn(V, F, arrays))
        ok, a, b = fr.on_surface(V[vm])
        s = np.full(len(V), np.nan); s[vm[ok]] = fields_fn(a[ok], b[ok])[k]
        V, F, arrays, n = cut.split(V, F, s, arrays)
    return V, F, arrays
