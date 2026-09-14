#!/usr/bin/env python3
"""Stage 5 -- THE colour verification tool.  Never skip it.

    python3 scripts/render_3mf.py projects/$NAME/models/<n>_colored.3mf \\
        -o projects/$NAME/models/<n>_views.png

Parses the SHIPPED file's own per-triangle p1 indices against its own
<m:colorgroup> (or Bambu paint_color codes against the project's filament
palette) and renders it from 5 angles with a real depth test.  This is what the
slicer will show.  Look at it, and compare against the approved render.

Why this exists as a separate tool: colorize_3mf.py --preview uses a point-splat
renderer with a weak occlusion test.  Occluded back geometry punches through
onto FRONT-facing surfaces and fakes heavy salt-and-pepper speckle that is not
in the model.  Tell-tale: front view speckled, side view clean in the same PNG,
and the speckle does not move no matter what you change.  Several tuning runs
have been burned on that.  The rasteriser here samples every triangle at no
less than one sample per pixel, so a front surface can never have gaps for back
geometry to show through.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import mesh3mf
import meshutil
from _common import ensure_dir, parse_hex

BG = (247, 247, 247)
MAX_POINTS = 60_000_000


def _font(size: int):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
              "C:/Windows/Fonts/segoeui.ttf",
              "/System/Library/Fonts/Supplemental/Arial.ttf"):
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:  # noqa: BLE001
                pass
    return ImageFont.load_default()


# --------------------------------------------------------------------------
# colour extraction
# --------------------------------------------------------------------------
def face_colors(tm: mesh3mf.ThreeMF):
    """(M,3) uint8 face colours + the palette actually referenced."""
    m = tm.mesh
    n = len(m.triangles)

    if tm.colorgroup and m.face_color_index is not None:
        pal = [c[:7] for c in tm.colorgroup]
        idx = np.clip(m.face_color_index, 0, len(pal) - 1)
        rgb = np.array([parse_hex(c) for c in pal], dtype=np.uint8)
        return rgb[idx], pal, idx

    if m.paint_codes is not None:
        pal_hex = tm.filament_colour or ["#808080"] * len(mesh3mf.PAINT_CODES)
        code_to_slot = {c: i for i, c in enumerate(mesh3mf.PAINT_CODES)}
        idx = np.zeros(n, dtype=np.int64)
        for i, code in enumerate(m.paint_codes):
            idx[i] = code_to_slot.get(code.upper(), 0) if code else 0
        idx = np.clip(idx, 0, len(pal_hex) - 1)
        rgb = np.array([parse_hex(c) for c in pal_hex], dtype=np.uint8)
        return rgb[idx], list(pal_hex), idx

    if tm.basematerials:
        pal = [c[:7] for c in tm.basematerials]
        idx = (m.face_color_index if m.face_color_index is not None
               else np.zeros(n, dtype=np.int64))
        idx = np.clip(idx, 0, len(pal) - 1)
        rgb = np.array([parse_hex(c) for c in pal], dtype=np.uint8)
        print("  !! this file uses basematerials, which shows NO colour in "
              "Bambu Studio")
        return rgb[idx], pal, idx

    print("  !! no colour data in this file -- rendering flat grey")
    return (np.tile(np.array([160, 160, 160], np.uint8), (n, 1)),
            ["#A0A0A0"], np.zeros(n, dtype=np.int64))


# --------------------------------------------------------------------------
# rasteriser
# --------------------------------------------------------------------------
def _sample_points(pts2: np.ndarray, depth: np.ndarray, cols: np.ndarray,
                   faces: np.ndarray):
    """Barycentric samples at >=1 per pixel for every triangle.

    Returns (xy int32 (P,2), depth (P,), colour index (P,)).
    """
    tri = pts2[faces]                      # (M,3,2)
    e = np.stack([
        np.linalg.norm(tri[:, 1] - tri[:, 0], axis=1),
        np.linalg.norm(tri[:, 2] - tri[:, 1], axis=1),
        np.linalg.norm(tri[:, 0] - tri[:, 2], axis=1),
    ], axis=1)
    n_sub = np.clip(np.ceil(e.max(axis=1)).astype(np.int64), 1, 128)

    td = depth[faces]                      # (M,3)
    out_xy, out_d, out_f = [], [], []
    total = 0

    for n in np.unique(n_sub):
        sel = np.flatnonzero(n_sub == n)
        if sel.size == 0:
            continue
        # barycentric grid of order n (includes the 3 vertices)
        ii, jj = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing="ij")
        keep = (ii + jj) <= n
        b0 = (ii[keep] / n).astype(np.float32)
        b1 = (jj[keep] / n).astype(np.float32)
        b2 = 1.0 - b0 - b1
        bary = np.stack([b0, b1, b2], axis=1)          # (S,3)
        if n == 1:  # add the centroid so a sub-pixel triangle still lands
            bary = np.vstack([bary, np.full((1, 3), 1 / 3, np.float32)])

        t = tri[sel]                                    # (K,3,2)
        d = td[sel]                                     # (K,3)
        xy = np.einsum("sb,kbc->ksc", bary, t)          # (K,S,2)
        dd = np.einsum("sb,kb->ks", bary, d)            # (K,S)
        k, s = dd.shape
        total += k * s
        if total > MAX_POINTS:
            raise MemoryError(
                f"rasteriser would need {total:,} samples; lower --width/--height")
        out_xy.append(xy.reshape(-1, 2))
        out_d.append(dd.reshape(-1))
        out_f.append(np.repeat(sel, s))

    return (np.vstack(out_xy), np.concatenate(out_d), np.concatenate(out_f))


def render_view(verts: np.ndarray, faces: np.ndarray, fcol: np.ndarray,
                angle_deg: float, width: int, height: int,
                radius: float, center: np.ndarray, shade: float,
                ss: int) -> Image.Image:
    """One orthographic view, camera on +Y looking toward -Y, model Z-up."""
    W, H = width * ss, height * ss
    th = np.radians(angle_deg)
    c, s = np.cos(th), np.sin(th)
    R = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
    v = (verts - center) @ R.T

    scale = min(W, H) * 0.44 / max(radius, 1e-6)
    px = v[:, 0] * scale + W / 2.0
    py = H / 2.0 - v[:, 2] * scale
    pts2 = np.stack([px, py], axis=1).astype(np.float32)
    depth = v[:, 1].astype(np.float32)          # larger = nearer the camera

    xy, dd, fi = _sample_points(pts2, depth, fcol, faces)

    xi = np.rint(xy[:, 0]).astype(np.int64)
    yi = np.rint(xy[:, 1]).astype(np.int64)
    ok = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
    xi, yi, dd, fi = xi[ok], yi[ok], dd[ok], fi[ok]

    col = fcol[fi].astype(np.float32)
    if shade > 0:
        nrm = meshutil.face_normals(verts, faces) @ R.T
        light = np.array([0.35, 0.80, 0.45])
        light = light / np.linalg.norm(light)
        lam = np.clip(nrm @ light, 0.0, 1.0)
        f = ((1.0 - shade) + shade * lam).astype(np.float32)
        col = col * f[fi][:, None]

    # painter's algorithm: sort far -> near, nearest written last wins.
    order = np.argsort(dd, kind="stable")
    buf = np.empty((H, W, 3), dtype=np.uint8)
    buf[:] = BG
    buf[yi[order], xi[order]] = np.clip(col[order], 0, 255).astype(np.uint8)

    img = Image.fromarray(buf, "RGB")
    return img.resize((width, height), Image.LANCZOS) if ss > 1 else img


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", help="the 3MF you are about to ship")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--angles", default="0,45,135,180,270")
    ap.add_argument("--width", type=int, default=460)
    ap.add_argument("--height", type=int, default=600)
    ap.add_argument("--shade", type=float, default=0.25,
                    help="0 = flat filament colour, 1 = full diffuse "
                         "(default 0.25: enough to read form, little enough "
                         "to judge colour)")
    ap.add_argument("--supersample", type=int, default=2, choices=[1, 2, 3])
    a = ap.parse_args(argv)

    src = Path(a.model)
    if not src.exists():
        sys.exit(f"no such file: {src}")

    tm = mesh3mf.read_3mf(src)
    m = tm.mesh
    fcol, pal, idx = face_colors(tm)
    verts, faces = m.vertices, m.triangles
    print(f"render_3mf: {src.name}")
    print(f"  {len(verts):,} vertices, {len(faces):,} faces, "
          f"{len(pal)} colour(s)")

    pct = meshutil.face_distribution(idx, len(pal),
                                     meshutil.face_areas(verts, faces))
    cnt = meshutil.face_distribution(idx, len(pal))
    print("  face distribution (count / area):")
    for i, hx in enumerate(pal):
        print(f"    {hx}   {cnt[i]:6.2f}%  /  {pct[i]:6.2f}%")

    center = (verts.max(axis=0) + verts.min(axis=0)) / 2.0
    radius = float(np.linalg.norm(verts - center, axis=1).max())

    angles = [float(x) for x in a.angles.split(",") if x.strip()]
    tiles = []
    for ang in angles:
        print(f"  rendering {ang:g} deg")
        tiles.append(render_view(verts, faces, fcol, ang, a.width, a.height,
                                 radius, center, a.shade, a.supersample))

    pad, label_h = 8, 26
    sheet = Image.new("RGB",
                      (len(tiles) * a.width + (len(tiles) + 1) * pad,
                       a.height + label_h + 2 * pad), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    f = _font(16)
    for i, (img, ang) in enumerate(zip(tiles, angles)):
        x = pad + i * (a.width + pad)
        sheet.paste(img, (x, pad + label_h))
        d.text((x + a.width // 2, pad + 4), f"{ang:g} deg", font=f,
               fill=(80, 80, 80), anchor="ma")

    out = Path(a.output)
    ensure_dir(out.parent)
    sheet.save(out)
    print(f"  -> {out}")
    print("\n  Open it. Compare against the approved render before shipping.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
