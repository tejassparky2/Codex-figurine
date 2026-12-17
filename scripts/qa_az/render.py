"""qa_az renders on the CPU (embree ray casting; no GPU context, so it runs next to other jobs).

EmbreeIds has the same .ctx / .ids(cam) interface as pipeline.render.Renderer, so scripts/view_sawtooth.check_view
runs on it unchanged.  ortho() renders a label image + face ids + shading for crops and contact sheets.
"""
from __future__ import annotations

import contextlib
import math

import numpy as np

from pipeline.camera import Camera


def _scene(tri):
    import embreex.rtcore_scene as rtcs
    from embreex.mesh_construction import TriangleMesh
    sc = rtcs.EmbreeScene()
    TriangleMesh(sc, np.ascontiguousarray(tri))
    return sc


class EmbreeIds:
    """The full scene is built on first use only.  ortho() of a small window builds a scene of just the faces that
    can be hit inside that window (2026-12-18: a 30 mm head window on a 2 M-face couple built the whole 2 M-face BVH)."""
    def __init__(self, V, F):
        self._V = np.asarray(V, np.float32); self._F = np.asarray(F)
        self._full = None
        self.ctx = contextlib.nullcontext()

    @property
    def scene(self):
        if self._full is None:
            self._full = _scene(self._V[self._F])
        return self._full

    def cast(self, org, dirs, chunk=1_000_000):
        prim = np.empty(len(org), np.int64); dist = np.empty(len(org), np.float32)
        for i in range(0, len(org), chunk):
            r = self.scene.run(np.ascontiguousarray(org[i:i + chunk], np.float32),
                               np.ascontiguousarray(dirs[i:i + chunk], np.float32), output=1)
            g = r["geomID"] >= 0
            prim[i:i + chunk] = np.where(g, r["primID"], -1)
            dist[i:i + chunk] = np.where(g, r["tfar"], np.inf)
        return prim, dist

    def ids(self, cam: Camera):
        yy, xx = np.mgrid[0:cam.H, 0:cam.W]
        pix = np.stack([xx.ravel(), yy.ravel()], 1)
        d = cam.rays(pix)
        org = np.repeat(np.asarray(cam.eye, float)[None], len(d), 0)
        prim, _ = self.cast(org, d)
        return prim.reshape(cam.H, cam.W).astype(np.int32)


def view_dir(yaw, elev):
    """yaw/elev as color_r1/rv.py: yaw 0 looks along +y (at the front of a figure facing -y), elev > 0 = from above."""
    a, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)])
    return d


def basis(d):
    d = np.asarray(d, float); d = d / np.linalg.norm(d)
    up = np.array([0, 0, 1.0]) if abs(d[2]) < 0.95 else np.array([0, 1.0, 0])
    s = np.cross(d, up); s /= np.linalg.norm(s)
    u = np.cross(s, d)
    return d, s, u


def ortho(E: EmbreeIds, part, d, centre, half_w, half_h, ppm):
    """orthographic render looking along d. Returns ids (H,W), hit points (H,W,3), and the pixel->3D frame."""
    d, s, u = basis(d)
    W = max(8, int(round(2 * half_w * ppm))); H = max(8, int(round(2 * half_h * ppm)))
    xs = (np.arange(W) + 0.5) / ppm - half_w
    ys = half_h - (np.arange(H) + 0.5) / ppm
    gx, gy = np.meshgrid(xs, ys)
    back = 1000.0
    org = np.asarray(centre, float)[None] + gx.reshape(-1, 1) * s + gy.reshape(-1, 1) * u - d * back
    dirs = np.repeat(d[None], len(org), 0)
    sel = None
    if isinstance(E, EmbreeIds) and E._full is None:     # crop: faces whose projection overlaps the window
        Vp = E._V.astype(np.float64) - np.asarray(centre, float)
        ps, pu = (Vp @ s)[E._F], (Vp @ u)[E._F]
        m = 1.0 / ppm
        sel = np.flatnonzero((ps.max(1) >= -half_w - m) & (ps.min(1) <= half_w + m) & (pu.max(1) >= -half_h - m) & (pu.min(1) <= half_h + m))
        if len(sel) > 0.6 * len(E._F):
            sel = None
    if sel is None:
        prim, dist = E.cast(org, dirs)
    else:
        sub = EmbreeIds.__new__(EmbreeIds); sub._full = _scene(E._V[E._F[sel]]) if len(sel) else None
        if len(sel):
            prim, dist = sub.cast(org, dirs); prim = np.where(prim >= 0, sel[np.clip(prim, 0, None)], -1)
        else:
            prim = np.full(len(org), -1, np.int64)
    ids = prim.reshape(H, W)
    return ids, dict(d=d, s=s, u=u, centre=np.asarray(centre, float), half_w=half_w, half_h=half_h, ppm=ppm, W=W, H=H)


def project(fr, P):
    """3D -> pixel (x, y) in an ortho frame."""
    P = np.atleast_2d(P) - fr["centre"]
    x = (P @ fr["s"] + fr["half_w"]) * fr["ppm"] - 0.5
    y = (fr["half_h"] - P @ fr["u"]) * fr["ppm"] - 0.5
    return np.stack([x, y], 1)


def shade(part, ids, fr, hexes, flat=False):
    """filament colours with a soft Lambert term (flat=True: pure label colour)."""
    pal = np.array([[int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)] for h in hexes] + [[255, 0, 255]] * 64, float)
    ok = ids >= 0
    img = np.full(ids.shape + (3,), 238.0)
    f = ids[ok]
    col = pal[np.clip(part.L[f], 0, len(pal) - 1)]
    if not flat:
        n = part.normal[f]
        c = np.abs(n @ fr["d"])
        k = 0.45 + 0.55 * c
        col = col * k[:, None]
    img[ok] = col
    return np.clip(img, 0, 255).astype(np.uint8)


def visible(E: EmbreeIds, part, P, d, tol=0.15):
    """is each 3D point the first hit along -d (seen from the camera direction d)?"""
    P = np.atleast_2d(P)
    d = np.asarray(d, float) / np.linalg.norm(d)
    org = P - d * 500
    prim, dist = E.cast(org, np.repeat(d[None], len(P), 0))
    return np.abs(dist - 500) < tol
