"""Pick: pixel in a quick_view spot render -> the exact mesh face (person, colour, 3D point), so an owner-circled
defect becomes a precise correction instead of a guessed box.
usage: python pick.py <model.npz> <angle> <x0> <x1> <z0> <z1> <px> <py> [<px> <py> ...]   (view 1600 x 1000, as spots.sh)
"""
import math
import sys
from pathlib import Path

import numpy as np
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh

H = Path(__file__).resolve().parent
NAMES = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
COL = ["skin", "black", "white", "lblue", "silver", "brown", "red", "gold", "tan", "pink"]


def camera(V, ang, box, W=1600, Hh=1000, fov_deg=18.0):
    a = math.radians(ang)
    d = np.array([math.sin(a), math.cos(a), 0.0])
    lo, hi = V.min(0), V.max(0); cen = (lo + hi) / 2
    x0, x1, z0, z1 = box
    tgt = np.array([(x0 + x1) / 2, cen[1], (z0 + z1) / 2])
    if ang:
        near_ = V[(V[:, 0] > x0) & (V[:, 0] < x1) & (V[:, 2] > z0) & (V[:, 2] < z1)]
        if len(near_):
            tgt[1] = np.percentile(near_[:, 1], 5)
    fov = math.radians(fov_deg); asp = W / Hh
    dist = max((z1 - z0) * 1.08, (x1 - x0) * 1.08 / asp) / 2 / math.tan(fov / 2)
    eye = tgt - d * (dist + (hi[1] - lo[1]) / 2)
    f = tgt - eye; f /= np.linalg.norm(f)
    s = np.cross(f, [0, 0, 1.0]); s /= np.linalg.norm(s); u = np.cross(s, f)
    return eye, f, s, u, fov, asp


def rays(eye, f, s, u, fov, asp, pix, W=1600, Hh=1000):
    t = math.tan(fov / 2)
    out = []
    for px, py in pix:
        nx = (px + 0.5) / W * 2 - 1; ny = 1 - (py + 0.5) / Hh * 2
        dv = f + nx * t * asp * s + ny * t * u
        out.append(dv / np.linalg.norm(dv))
    return np.array(out)


if __name__ == "__main__":
    a = sys.argv[1:]
    z = np.load(a[0]); V = np.asarray(z["v"], float); F = np.asarray(z["f"], np.int64)
    L = np.asarray(z["l"]).astype(int); par = np.asarray(z["parent"])
    person = np.load(H / "person.npy").astype(int)[par]
    ang = float(a[1]); box = tuple(map(float, a[2:6]))
    pix = [(float(a[i]), float(a[i + 1])) for i in range(6, len(a), 2)]
    eye, f, s, u, fov, asp = camera(V, ang, box)
    c = V[F].mean(1)
    x0, x1, z0, z1 = box
    sel = np.flatnonzero((c[:, 0] > x0 - 30) & (c[:, 0] < x1 + 30) & (c[:, 2] > z0 - 30) & (c[:, 2] < z1 + 30))
    sc = rtcs.EmbreeScene(); TriangleMesh(sc, V[F[sel]].astype(np.float32))
    D = rays(eye, f, s, u, fov, asp, pix)
    r = sc.run(np.repeat(eye[None], len(D), 0).astype(np.float32), D.astype(np.float32), output=1)
    for k, (px, py) in enumerate(pix):
        if r["primID"][k] < 0:
            print(f"({px:.0f},{py:.0f}) miss"); continue
        fi = sel[r["primID"][k]]; P = eye + D[k] * r["tfar"][k]
        print(f"({px:.0f},{py:.0f}) face {fi} {NAMES[person[fi]]} {COL[L[fi]]} at [{P[0]:.2f}, {P[1]:.2f}, {P[2]:.2f}]")
