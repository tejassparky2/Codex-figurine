"""Label render from any angle (yaw about z, then pitch about x), ortho, face-ID raster (no splat holes).
usage: rview.py mesh.npz out.png --centre X Y Z --half MM [--yaw DEG] [--pitch DEG] [--ppm 30] [--person p.npy P]
yaw +40 turns the model so its left side (+x) comes toward the camera; pitch +30 looks from below.
Several views side by side: --views "0,0 40,0 -40,0 0,35"."""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eyes_pixar as E  # noqa: E402

PAL = np.array([[222, 164, 133], [24, 24, 28], [250, 250, 250], [239, 193, 58], [133, 76, 131], [255, 0, 255]], float)


def rot(yaw, pitch):
    a, b = np.radians(yaw), np.radians(pitch)
    Rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])
    return Rx @ Rz


def render(V, F, L, centre, half, yaw, pitch, ppm, ctx, keep=None):
    R = rot(yaw, pitch)
    Vr = (V - centre) @ R.T
    E.X0, E.X1, E.Z0, E.Z1, E.PPM = -half, half, -half, half, ppm
    E.W = E.HH = int(2 * half * ppm)
    c = Vr[F].mean(1)
    sel = (np.abs(c[:, 0]) < half + 1) & (np.abs(c[:, 2]) < half + 1)
    if keep is not None:
        sel &= keep
    J = E.id_map(Vr, F, sel, ctx)
    n = np.cross(Vr[F[:, 1]] - Vr[F[:, 0]], Vr[F[:, 2]] - Vr[F[:, 0]])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    light = np.array([0.35, -0.8, 0.45]); light /= np.linalg.norm(light)
    sh = 0.62 + 0.38 * np.clip(n @ light, 0, 1)
    f = np.maximum(J, 0)
    img = PAL[np.minimum(L[f], len(PAL) - 1)] * sh[f][..., None]
    img[J < 0] = 245
    return img.clip(0, 255).astype(np.uint8)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mesh"); ap.add_argument("out")
    ap.add_argument("--centre", type=float, nargs=3, required=True)
    ap.add_argument("--half", type=float, default=12)
    ap.add_argument("--views", default="0,0")
    ap.add_argument("--ppm", type=float, default=30)
    ap.add_argument("--person", nargs=2, help="person.npy (indexed through parent) and the person to keep")
    a = ap.parse_args()
    z = np.load(a.mesh)
    V, F, L = z["v"].astype(float), z["f"].astype(np.int64), np.asarray(z["l"]).astype(int)
    keep = None
    if a.person:
        P = np.load(a.person[0]).astype(int)
        par = np.asarray(z["parent"]).astype(np.int64) if "parent" in z else np.arange(len(F))
        keep = P[par] == int(a.person[1])
    ctx = E.context()
    ims = [render(V, F, L, np.asarray(a.centre), a.half, *map(float, v.split(",")), a.ppm, ctx, keep)
           for v in a.views.split()]
    Image.fromarray(np.hstack(ims)).save(a.out)
    print(a.out)
