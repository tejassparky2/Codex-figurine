"""Cameras for check renders and for turning a pixel into a 3D point.

The framing is the one projects/family_70th_birthday/color/quick_view.py and pick.py use (a box seen from a yaw
angle, perspective, fov 18 deg), so views named there can be reused.  A resolved camera is plain data (eye, f, s,
u, fov, W, H) and is saved next to every render as <image>.cam.json, so a pixel in that image can always be turned
back into a ray, also after the mesh has been rebuilt.
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np


@dataclass
class Camera:
    eye: list
    f: list          # forward
    s: list          # right
    u: list          # up
    fov: float       # vertical, radians
    W: int
    H: int
    near: float = 1.0
    far: float = 2000.0
    view: dict | None = None      # how it was framed (name, angle, box), for the record

    # ---- construction ---------------------------------------------------
    @staticmethod
    def framed(V, angle=0.0, box=None, W=1600, H=1000, fov_deg=18.0, name=""):
        """A box (x0, x1, z0, z1) seen from yaw `angle` (0 = front, the camera looks along +y).
        box=None frames the whole model.  Same maths as quick_view.py."""
        V = np.asarray(V)
        a = math.radians(angle)
        d = np.array([math.sin(a), math.cos(a), 0.0])
        right = np.array([math.cos(a), -math.sin(a), 0.0])
        lo, hi = V.min(0).astype(float), V.max(0).astype(float)
        cen = (lo + hi) / 2
        if box is None:
            pts = V[:: max(1, len(V) // 200000)]
            uu = (pts - cen) @ right
            tgt = cen + right * ((uu.min() + uu.max()) / 2)
            tgt[2] = (pts[:, 2].min() + pts[:, 2].max()) / 2
            span_w, span_h = float(uu.max() - uu.min()), float(pts[:, 2].max() - pts[:, 2].min())
        else:
            x0, x1, z0, z1 = map(float, box)
            tgt = np.array([(x0 + x1) / 2, cen[1], (z0 + z1) / 2])
            span_w, span_h = x1 - x0, z1 - z0
            if angle:
                near_ = V[(V[:, 0] > x0) & (V[:, 0] < x1) & (V[:, 2] > z0) & (V[:, 2] < z1)]
                if len(near_):
                    tgt[1] = float(np.percentile(near_[:, 1], 5))
        fov = math.radians(fov_deg)
        asp = W / H
        dist = max(span_h * 1.08, span_w * 1.08 / asp) / 2 / math.tan(fov / 2)
        eye = tgt - d * (dist + (hi[1] - lo[1]) / 2)
        f = tgt - eye
        f /= np.linalg.norm(f)
        s = np.cross(f, [0, 0, 1.0])
        s /= np.linalg.norm(s)
        u = np.cross(s, f)
        depth = float(hi[1] - lo[1]) + float(hi[0] - lo[0])
        return Camera(eye.tolist(), f.tolist(), s.tolist(), u.tolist(), fov, int(W), int(H),
                      near=float(max(dist * 0.3, 1.0)), far=float(dist * 3 + depth),
                      view={"name": name, "angle": float(angle),
                            "box": None if box is None else list(map(float, box))})

    # ---- io ---------------------------------------------------------------
    def save(self, path):
        Path(path).write_text(json.dumps(asdict(self), indent=1))

    @staticmethod
    def load(path):
        return Camera(**json.loads(Path(path).read_text()))

    # ---- maths ------------------------------------------------------------
    def rays(self, pix):
        """pix (n,2) pixel centres (x right, y down) -> unit directions (n,3)."""
        pix = np.atleast_2d(np.asarray(pix, float))
        t = math.tan(self.fov / 2)
        asp = self.W / self.H
        nx = (pix[:, 0] + 0.5) / self.W * 2 - 1
        ny = 1 - (pix[:, 1] + 0.5) / self.H * 2
        d = (np.asarray(self.f)[None] + (nx * t * asp)[:, None] * np.asarray(self.s)[None]
             + (ny * t)[:, None] * np.asarray(self.u)[None])
        return d / np.linalg.norm(d, axis=1, keepdims=True)

    def project(self, P):
        """3D points -> (pixel x, pixel y, depth along f)."""
        P = np.atleast_2d(np.asarray(P, float)) - np.asarray(self.eye)[None]
        z = P @ np.asarray(self.f)
        t = math.tan(self.fov / 2)
        asp = self.W / self.H
        nx = (P @ np.asarray(self.s)) / (z * t * asp)
        ny = (P @ np.asarray(self.u)) / (z * t)
        return np.stack([(nx + 1) / 2 * self.W - 0.5, (1 - ny) / 2 * self.H - 0.5, z], 1)

    def mm_per_px(self, depth):
        return 2 * depth * math.tan(self.fov / 2) / self.H

    def mvp(self):
        f, s, u, eye = map(np.asarray, (self.f, self.s, self.u, self.eye))
        m = np.eye(4)
        m[0, :3], m[1, :3], m[2, :3] = s, u, -f
        m[:3, 3] = -m[:3, :3] @ eye
        t = 1 / math.tan(self.fov / 2)
        n, fa = self.near, self.far
        asp = self.W / self.H
        p = np.array([[t / asp, 0, 0, 0], [0, t, 0, 0], [0, 0, (fa + n) / (n - fa), 2 * fa * n / (n - fa)],
                      [0, 0, -1, 0]])
        return p @ m


def first_hit(V, F, origin, dirs):
    """Ray casting without embree: (face id or -1, distance) per ray.

    Faces are pre-filtered by the distance of one corner to the ray, so a ray on a 6 M-face mesh costs a fraction
    of a second and little memory.  Meant for a handful of picked pixels, not for images (use render.face_ids).
    """
    V = np.asarray(V)
    F = np.asarray(F)
    o = np.asarray(origin, np.float64)
    dirs = np.atleast_2d(np.asarray(dirs, np.float64))
    c = V[F[:, 0]].astype(np.float32)
    el = np.linalg.norm(V[F[:, 1]] - V[F[:, 0]], axis=1)
    rad = float(el.max()) * 1.01 + 1e-3
    del el
    fid = np.full(len(dirs), -1, np.int64)
    dist = np.full(len(dirs), np.inf)
    o32 = o.astype(np.float32)
    for k, d in enumerate(dirs):
        d32 = d.astype(np.float32)
        w = c - o32
        t = w @ d32
        w -= t[:, None] * d32[None]
        perp2 = np.einsum("ij,ij->i", w, w)
        cand = np.flatnonzero((perp2 < rad * rad) & (t > -rad))
        del w, t, perp2
        if not len(cand):
            continue
        a = V[F[cand, 0]].astype(np.float64)
        e1 = V[F[cand, 1]] - a
        e2 = V[F[cand, 2]] - a
        h = np.cross(d[None], e2)
        det = (e1 * h).sum(1)
        ok = np.abs(det) > 1e-14
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        sv = o[None] - a
        uu = (sv * h).sum(1) * inv
        q = np.cross(sv, e1)
        vv = (q @ d) * inv
        tt = (e2 * q).sum(1) * inv
        hit = ok & (uu >= -1e-9) & (vv >= -1e-9) & (uu + vv <= 1 + 1e-9) & (tt > 1e-6)
        if hit.any():
            j = np.flatnonzero(hit)[tt[hit].argmin()]
            fid[k] = cand[j]
            dist[k] = tt[j]
    return fid, dist
