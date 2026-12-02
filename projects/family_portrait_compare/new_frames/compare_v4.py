"""Glasses v3 (printed, broke) vs v4 (strong): numbers and pictures.
Numbers, from the solid voxels of each build (vox_<n>.npz = v3 one-piece, vox4_<n>.npz = v4):
  rim section along the frame ring (face-on width x depth, at every point of the ring's centre line): min and 5 %;
  rim depth: min and median; face contact (pad) area; volume.
Pictures: each person's head alone (neighbours removed), front / 3-4 / side / from below, v3 row then v4 row.
usage: python compare_v4.py out.jpg
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from skimage.morphology import skeletonize

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import raycam  # noqa: E402

out = Path(sys.argv[1])
HEX = ["#E6BAA8", "#0E0E10", "#F1ECE1", "#17254F", "#3C3C46"]       # 4 = new frame (dark grey so it reads on hair)
z = np.load(H / "src.npz")
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
cen_all = V[F].mean(1)
try:
    font = ImageFont.truetype("arial.ttf", 20)
except OSError:
    font = ImageFont.load_default()


def section_stats(vox):
    q = np.load(vox)
    keep = q["keep"]
    VX = float(q["gx"][1] - q["gx"][0])
    th = keep.sum(2) * VX
    ring = (th > 0) & (th < 8.0)                       # the frame seen face-on; arms run back (long columns) -> out
    lab, n = ndimage.label(ring)
    sz = ndimage.sum(ring, lab, range(1, n + 1))
    ring = lab == 1 + int(np.argmax(sz))
    sk = skeletonize(ring)
    edt = ndimage.distance_transform_edt(ring) * VX
    # mean depth across the rim at each centre-line point (window = the local width)
    mean_th = ndimage.uniform_filter(np.where(ring, th, 0), 9) / np.maximum(ndimage.uniform_filter(ring.astype(float), 9), 1e-6)
    w = 2 * edt[sk]
    dep = mean_th[sk]
    sec = w * dep
    return dict(sec_min=float(sec.min()), sec_p5=float(np.percentile(sec, 5)), w_p5=float(np.percentile(w, 5)),
                dep_min=float(th[sk].min()), dep_med=float(np.median(th[sk])))


def heads_only(c, rad=34.0):
    sel = np.linalg.norm(cen_all - c, axis=1) < rad
    Fi = F[sel]
    used, inv = np.unique(Fi, return_inverse=True)
    return V[used], inv.reshape(-1, 3), L[sel]


def rotate(v, axis, ang):
    axis = axis / np.linalg.norm(axis)
    return v * np.cos(ang) + np.cross(axis, v) * np.sin(ang) + axis * (axis @ v) * (1 - np.cos(ang))


rows, lines = [], []
for name in ("dad", "mom"):
    for tag, npz, vox in (("v3 (printed, broke)", f"new3one_{name}.npz", f"vox_{name}.npz"),
                          ("v4 (strong)", f"new4one_{name}.npz", f"vox4_{name}.npz")):
        q = np.load(H / npz)
        GV, GF = q["pair_v"].astype(float), q["pair_f"].astype(np.int64)
        a, b, cc = GV[GF[:, 0]], GV[GF[:, 1]], GV[GF[:, 2]]
        vol = np.einsum("ij,ij->i", a, np.cross(b, cc)).sum() / 6
        st = section_stats(H / vox)
        line = (f"{name} {tag}: rim section min {st['sec_min']:.1f} mm2 (5 % {st['sec_p5']:.1f}); rim depth min "
                f"{st['dep_min']:.1f}, median {st['dep_med']:.1f} mm; face-on width 5 % {st['w_p5']:.2f} mm; volume {vol:.0f} mm3")
        print(line, flush=True)
        lines.append(line)
        d, r, u = q["d"].astype(float), q["r"].astype(float), q["u"].astype(float)
        c = GV.mean(0)
        hv, hf, hl = heads_only(c + d * 8)
        VA = np.vstack([hv, GV]); FA = np.vstack([hf, GF + len(hv)]); LA = np.r_[hl, np.full(len(GF), 4)]
        sc = raycam.scene_of(VA, FA)
        tiles = []
        for vn, view, hw in (("front", d, 22), ("3/4", rotate(d, u, np.radians(-38)), 24),
                             ("side", rotate(d, u, np.radians(-90)), 22), ("from below", rotate(d, r, np.radians(-50)), 22)):
            img, _, _ = raycam.render(VA, FA, LA, HEX, view, c + d * 6, hw, hw * 0.62, px=hw / 330, scene=sc)
            im = Image.fromarray(img)
            ImageDraw.Draw(im).text((8, 6), f"{name} {tag}: {vn}", fill=(10, 10, 10), font=font)
            tiles.append(im)
        rows.append(tiles)
w, h = rows[0][0].size
sheet = Image.new("RGB", (w * 4, h * len(rows) + 30 * len(lines)), "white")
for i, tl in enumerate(rows):
    for j, t in enumerate(tl):
        sheet.paste(t.resize((w, h)), (j * w, i * h))
dr = ImageDraw.Draw(sheet)
for k, ln in enumerate(lines):
    dr.text((10, h * len(rows) + 4 + 30 * k), ln, fill=(0, 0, 0), font=font)
sheet.save(out, quality=90)
print("wrote", out, sheet.size)
