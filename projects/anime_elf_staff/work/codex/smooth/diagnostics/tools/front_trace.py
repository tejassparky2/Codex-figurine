"""Supersampled visible clay contours used to stabilize the front cuts."""
import math

import numpy as np
from scipy import ndimage as ndi


class FrontTrace:
    SCALE = 3
    BOX = {"eye_L": (115, 188, 447, 480), "eye_R": (622, 221, 949, 505)}

    def __init__(self, eye, vertices, faces, labels, ids):
        x0, y0, x1, y1 = self.BOX[eye.name]
        self.x0, self.y0 = x0, y0
        scale = self.SCALE
        ids = ids[y0*scale:y1*scale, x0*scale:x1*scale]
        y, x = np.indices(ids.shape, dtype=float)
        W, H = 1100 * scale, 900 * scale
        cam = eye.front_cam
        eye_pos, f, s, u = (np.asarray(v) for v in (cam.eye, cam.f, cam.s, cam.u))
        t = math.tan(cam.fov / 2)
        nx = 2 * (x + scale*x0 + 0.5) / W - 1
        ny = 1 - 2 * (y + scale*y0 + 0.5) / H
        r = f + (nx * t * W / H)[..., None] * s + (ny * t)[..., None] * u
        is_face = ids >= 0
        src = faces[ids[is_face]]
        p0, p1, p2 = vertices[src[:, 0]], vertices[src[:, 1]], vertices[src[:, 2]]
        n = np.cross(p1 - p0, p2 - p0)
        d = (np.einsum("ij,ij->i", n, p0 - eye_pos)
             / np.einsum("ij,ij->i", n, r[is_face]))
        self.depth = np.full(ids.shape, 1500.0)
        self.depth[is_face] = d
        P = eye_pos + d[:, None] * r[is_face]
        rad, _ = eye.radial(P)
        r3 = np.full(ids.shape, 1000.0)
        r3[is_face] = rad
        raw = np.where(is_face, labels[np.maximum(ids, 0)], -1)
        ppx = x0 + (x + 0.5) / scale - 0.5
        ppy = y0 + (y + 0.5) / scale - 0.5
        if eye.name == "eye_L":
            whites = (raw == 2) & (ppx > 160) & (ppy > 265) & (ppy < 468)
        else:
            whites = (raw == 2) & (ppx < 865) & (ppy > 293) & (ppy < 490)
        opening = whites | ((raw == 1) & (r3 < 0.022))
        cc, ncc = ndi.label(opening)
        chosen = int(np.argmax(np.bincount(cc.ravel())[1:]) + 1)
        assert ncc > 0
        opening = ndi.binary_fill_holes(cc == chosen)
        # Close threadlike gaps at the black-to-white junction without
        # rounding away the region of white sclera beside each iris.
        opening = self.close_tiny(opening, radius_px=1.15)
        rim = opening | (raw == 1)
        rim = self.close_tiny(rim, radius_px=0.92)
        rim = ndi.binary_fill_holes(rim)
        self.rim = self.sdf(rim, ppx, ppy, eye.name)
        self.opening = self.sdf(opening, ppx, ppy, eye.name, aperture=True)
        # Keep the upper iris contact from forming a thin white seam during
        # smoothing. Fade into the broad white area away from the contact.
        if eye.name == "eye_L":
            cap = np.clip((ppx - 323.0) / 32.0, 0, 1) * np.clip((394.0 - ppy) / 31.0, 0, 1)
        else:
            cap = np.clip((ppx - 715.0) / 31.0, 0, 1) * np.clip((333.0 - ppy) / 20.0, 0, 1)
        near_disc = 1 - np.clip((np.abs(r3) - 0.025) / 0.145, 0, 1)
        close = ndi.gaussian_filter(cap * near_disc, 0.9 * self.SCALE)
        self.opening += 0.095 * close

    def close_tiny(self, mask, radius_px):
        n = int(np.ceil(radius_px * self.SCALE))
        p = np.arange(-n, n + 1)
        disks = p[:, None]**2 + p[None, :]**2 <= (radius_px * self.SCALE)**2
        return ndi.binary_closing(mask, structure=disks)

    def sdf(self, mask, x, y, name, aperture=False):
        D = (ndi.distance_transform_edt(~mask) - ndi.distance_transform_edt(mask)) * (0.031 / self.SCALE)
        fil = ndi.gaussian_filter(D, 2.75 * self.SCALE)
        if aperture:
            return fil
        # Taper the smoothing at the actual outer spike tips. The unbroken
        # lid arcs get the broad smoothing radius.
        if name == "eye_L":
            main = np.clip((x - 245) / 75, 0.0, 1.0)
        else:
            main = np.clip((868 - x) / 60, 0.0, 1.0)
        k = np.clip((y - 240) / 38, 0.0, 1.0)
        main = main * (0.42 + 0.58 * k)
        return (1 - main) * ndi.gaussian_filter(D, 0.92 * self.SCALE) + main * fil

    def values(self, eye, points):
        px = eye.front_cam.project(points)
        X = (px[:, 0] + 0.5 - self.x0) * self.SCALE - 0.5
        Y = (px[:, 1] + 0.5 - self.y0) * self.SCALE - 0.5
        def get(field, fill):
            return ndi.map_coordinates(field, (Y, X), order=1, mode="constant", cval=fill)
        depth = get(self.depth, 1500.0)
        gap = np.abs(px[:, 2] - depth)
        trust = 1.0 - np.clip((gap - 0.032) / 0.21, 0.0, 1.0)
        trust = trust**2 * (3.0 - 2.0 * trust)
        # At the hair edge use the oblique clay trace. Its eyelash surfaces
        # are visible even where the front view looks at the hair instead.
        if eye.name == "eye_L":
            trust *= np.clip((px[:, 0] - 145.0) / 21.0, 0.0, 1.0)
        else:
            trust *= np.clip((930.0 - px[:, 0]) / 13.0, 0.0, 1.0)
        trust *= np.clip((1.06 - np.abs((X - self.rim.shape[1]*0.5) / (self.rim.shape[1]*0.5))) * 10, 0, 1)
        return get(self.rim, 10.0), get(self.opening, 10.0), trust


