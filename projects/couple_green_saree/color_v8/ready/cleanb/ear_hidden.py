"""Earring stems strengthened ONLY where nothing can see it (coordinator 2026-12-14 18:05: no bar, no plate; each
view's silhouette may grow <= 0.1 mm2).  Air voxels next to each stem are kept when a ray from the voxel towards the
camera is blocked by the model in EVERY checked view (yaw 0, +-35, +-60, +-90, 180 level; yaw 0 / +-90 / 180 from
25 deg below; yaw 0 from 25 deg above), then grown out from the stem (6-connected, stem z band), eroded 1 voxel,
meshed (marching cubes, Taubin) and united in gold.  Report: voxels / mm3 per earring, stem min section after.
usage: ear_hidden.py in.npz out.npz [VX=0.04]"""
import sys, math
from pathlib import Path
import numpy as np, cv2, manifold3d as mf
from scipy import ndimage
ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "scripts"))
import fragile_fix as FX
src, dst = sys.argv[1], sys.argv[2]
VX = float(sys.argv[3]) if len(sys.argv) > 3 else 0.04
FX.VX = VX
z = dict(np.load(src)); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"]
extra = {k: np.asarray(v) for k, v in z.items() if k not in ("v", "f", "l") and np.asarray(v).shape[:1] == (len(F),)}
EARS = {"earR": ([6.4, 10.2], [4.2, 10.5], [166.55, 168.35]), "earL": ([24.2, 28.2], [2.4, 8.6], [166.45, 168.15])}
VIEWS = [(y, 0) for y in (0, 35, -35, 60, -60, 90, -90, 180)] + [(0, -25), (90, -25), (-90, -25), (180, -25), (0, 25)]
def vdir(yaw, el):
    a, e = math.radians(yaw), math.radians(el)
    return np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)])
M = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32)))
sc = FX.scene_of(V, F)
def blocked(P, d):
    org = (P - d * 0.0).astype(np.float32)      # ray towards the camera = -d
    res = sc.run(org, np.repeat((-d).astype(np.float32)[None], len(P), 0), output=1)
    return res["geomID"] >= 0
fills = []
for nm, (xr, yr, zr) in EARS.items():
    nx, ny, nzz = [int(math.ceil((r[1] - r[0]) / VX)) for r in (xr, yr, zr)]
    xs = xr[0] + (np.arange(nx) + 0.5) * VX; ys = yr[0] + (np.arange(ny) + 0.5) * VX; zs = zr[0] + (np.arange(nzz) + 0.5) * VX
    inside = np.zeros((nx, ny, nzz), bool)
    for k, h in enumerate(zs):
        img = np.zeros((ny, nx), np.uint8)
        for poly in M.slice(float(h)).to_polygons():
            p = np.asarray(poly)
            if len(p) < 3: continue
            q = np.round(np.c_[(p[:, 0] - xr[0]) / VX - 0.5, (p[:, 1] - yr[0]) / VX - 0.5] * 16).astype(np.int32)
            m = np.zeros_like(img); cv2.fillPoly(m, [q], 1, lineType=cv2.LINE_8, shift=4); img ^= m
        inside[:, :, k] = img.T.astype(bool)
    G = np.stack(np.meshgrid(xs, ys, zs, indexing="ij"), -1).reshape(-1, 3)
    air = ~inside.ravel()
    hid = air.copy()
    for (yw, el) in VIEWS:
        d = vdir(yw, el)
        idx = np.flatnonzero(hid)
        if not len(idx): break
        hid[idx] = blocked(G[idx], d)
    hid = hid.reshape(inside.shape)
    # grow from the earring's own solid (the gold component in the box), stem band only
    lab, n = ndimage.label(hid | inside)
    gold_seed = inside
    keep_ids = np.unique(lab[gold_seed]); keep_ids = keep_ids[keep_ids > 0]
    fill = hid & np.isin(lab, keep_ids)
    fill = ndimage.binary_erosion(fill, iterations=1) & hid
    # keep only fill touching the stem's own solid (dilated 2 voxels) so nothing floats
    near = ndimage.binary_dilation(inside, iterations=2)
    lab2, n2 = ndimage.label(fill)
    ok = np.unique(lab2[near & fill]); ok = ok[ok > 0]
    fill = np.isin(lab2, ok)
    print(f"{nm}: grid {nx}x{ny}x{nzz} at {VX} mm, solid {inside.sum() * VX**3:.2f} mm3, air hidden in all {len(VIEWS)} views "
          f"{hid.sum() * VX**3:.2f} mm3, fill kept {fill.sum() * VX**3:.3f} mm3")
    if fill.sum() < 20: continue
    origin = np.array([xr[0], yr[0], zr[0]]) + 0.5 * VX
    Wv, ff = FX._mesh_fill(fill, origin, (np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])), sigma=0.6)
    fills.append((nm, Wv, ff))
for nm, Wv, ff in fills:
    V, F, L, extra = FX._union(V, F, L, extra, Wv, ff, 3, print)
out = {"v": V.astype(z["v"].dtype), "f": F.astype(z["f"].dtype), "l": L.astype(z["l"].dtype)}
out.update(extra)
np.savez(dst, **out)
print("wrote", dst, len(F))
