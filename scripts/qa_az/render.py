"""qa_az renders on the CPU (embree ray casting; no GPU context, so it runs next to other jobs).

EmbreeIds has the same .ctx / .ids(cam) interface as pipeline.render.Renderer, so scripts/view_sawtooth.check_view
runs on it unchanged.  ortho() renders a label image + face ids + shading for crops and contact sheets.
"""
from __future__ import annotations

import contextlib
import math

import numpy as np

from pipeline.camera import Camera


class EmbreeIds:
    def __init__(self, V, F):
        import embreex.rtcore_scene as rtcs
        from embreex.mesh_construction import TriangleMesh
        self.scene = rtcs.EmbreeScene()
        TriangleMesh(self.scene, np.ascontiguousarray(np.asarray(V, np.float32)[np.asarray(F)]))
        self.ctx = contextlib.nullcontext()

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
    prim, dist = E.cast(org, dirs)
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
