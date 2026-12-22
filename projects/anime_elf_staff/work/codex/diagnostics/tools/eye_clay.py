import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parents[2]
WORK = HERE.parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(WORK / "tools"), str(ROOT), str(ROOT / "scripts")]
import rv
from pipeline.camera import Camera
from pipeline import conforming_cut

DIAG = HERE / "diagnostics"
DIAG.mkdir(exist_ok=True)
FACE = json.loads((WORK / "a3_color.json").read_text())["face_frame"]
O, U, B, N = (np.array(FACE[k], float) for k in ("o", "right", "up", "normal"))
EYES = json.loads((WORK / "a3b_eyes.json").read_text())["eyes"]
SPHERES = json.loads((WORK / "a9_spheres.json").read_text())
FONT = ImageFont.truetype("arial.ttf", 15)
W = 640
HALF = 7.5


def eye_camera(name, yaw, size=W):
    iris = EYES[name]["iris_c_ab"]
    p = O + iris[0] * U + iris[1] * B
    # Center slightly toward the outer wing and upper lashes.
    p += (-1 if name == "eye_L" else 1) * 1.05 * U + 0.85 * B
    t = math.radians(yaw)
    normal = N * math.cos(t) + U * math.sin(t)
    normal /= np.linalg.norm(normal)
    right = np.cross(-normal, B)
    right /= np.linalg.norm(right)
    up = np.cross(right, -normal)
    dst = HALF / math.tan(math.radians(0.5))
    return Camera((p + normal * dst).tolist(), (-normal).tolist(), right.tolist(),
                  up.tolist(), math.radians(1), size, size, near=dst * 0.95, far=dst * 1.05)


def visible_geometry(camera, ids, V, F):
    y, x = np.indices(ids.shape, dtype=float)
    tangent = math.tan(camera.fov / 2)
    eye, forward, right, up = (np.array(k) for k in (camera.eye, camera.f, camera.s, camera.u))
    rays = (forward + ((x + 0.5) * 2 / camera.W - 1)[..., None] * tangent * right
            + (1 - (y + 0.5) * 2 / camera.H)[..., None] * tangent * up)
    ok = ids >= 0
    q = V[F[ids[ok]]].astype(float)
    norm = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    d = np.einsum("ij,ij->i", norm, q[:, 0] - eye) / np.einsum("ij,ij->i", norm, rays[ok])
    P = np.full((*ids.shape, 3), np.nan)
    P[ok] = eye + d[:, None] * rays[ok]
    depth = np.full(ids.shape, np.nan)
    depth[ok] = d
    return P, depth


def render_at(look, cam, mode="lit"):
    with look.R.ctx:
        look.R.tex.use(0)
        if mode == "grey":
            keep = look.L.copy()
            look.set_labels(np.full(len(keep), rv.GREY, np.int16))
            im = look.R.colour(cam, lit=True, ss=2)
            look.set_labels(keep)
        else:
            im = look.R.colour(cam, lit=(mode == "lit"), ss=2)
        ids = look.R.ids(cam)
    return Image.fromarray(im), ids


def grid(im, step=40):
    im = im.convert("RGB")
    overlay = Image.new("RGBA", im.size)
    d = ImageDraw.Draw(overlay)
    for j in range(0, im.width, step):
        d.line((j, 0, j, im.height), fill=(70, 245, 255, 85))
        for y in (0, 236, 476):
            d.text((j + 1, y), str(j), font=FONT, fill=(250, 255, 255, 240), stroke_width=1, stroke_fill=(0, 0, 0, 200))
    for i in range(0, im.height, step):
        d.line((0, i, im.width, i), fill=(70, 245, 255, 85))
        for x in (0, 310, 600):
            d.text((x + 1, i + 16), str(i), font=FONT, fill=(250, 255, 255, 240), stroke_width=1, stroke_fill=(0, 0, 0, 200))
    return Image.alpha_composite(im.convert("RGBA"), overlay).convert("RGB")


def probe():
    z = np.load(WORK / "figure_a10.npz")
    V, F, L = (z[k] for k in ("v", "f", "l"))
    print([(k, z[k].shape, str(z[k].dtype)) for k in z.files], flush=True)
    look = rv.Look(V, F, L)
    for name in EYES:
        for yaw in (0, -25 if name == "eye_L" else 25, 15 if name == "eye_L" else -15):
            cam = eye_camera(name, yaw)
            grey, ids = render_at(look, cam, "grey")
            lit, _ = render_at(look, cam)
            grey.save(DIAG / f"{name}_{yaw}_clay.png")
            grid(grey).save(DIAG / f"{name}_{yaw}_grid.png")
            lit.save(DIAG / f"{name}_{yaw}_a10.png")
            P, depth = visible_geometry(cam, ids, V, F)
            depth = (P - O) @ N
            # C2b relief and fitted-sphere residual, for choosing the clay seam.
            hit = np.isfinite(depth)
            depth = np.where(hit, depth, np.nanmin(depth))
            down = depth[::2, ::2]
            j, i = np.ogrid[-15:16, -15:16]
            top = depth - ndi.zoom(ndi.grey_opening(down, footprint=i*i+j*j <= 225), 2, order=1)
            pos = np.nan_to_num(P)
            sph = SPHERES[name]
            res = np.linalg.norm(pos - sph["c"], axis=-1) - sph["r"]
            height = np.uint8(np.clip(110 + top * 440, 0, 255))
            rimg = np.uint8(np.clip(134 + res * 230, 0, 255))
            rv.grid([grey, grid(Image.fromarray(height)), grid(Image.fromarray(rimg))], 3).save(DIAG / f"{name}_{yaw}_relief.png")
            print(name, yaw, flush=True)


if __name__ == "__main__":
    probe()


