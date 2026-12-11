"""Wand print-pose scan WITHOUT supports (owner 2026-12-11 "Why tilt for want? It should print flat without support").
Per pose: voxel layers (0.1 mm xy, 0.16 mm z) by z-ray intervals; per layer k, material not resting on layer k-1
(dilated by 0.16*tan(50deg) for the printable overhang) = unsupported; island starts = layer components with
no overlap at all with the layer below (and not on the bed).  usage: a21_flat_scan.py staff.npz"""
import sys, numpy as np, trimesh
from scipy import ndimage
from trimesh.ray.ray_pyembree import RayMeshIntersector
XY, LH = 0.1, 0.16

def occupancy(V, F):
    V = V - V.min(0)
    me = trimesh.Trimesh(V, F, process=False)
    nx, ny = int(np.ceil(V[:, 0].max() / XY)) + 1, int(np.ceil(V[:, 1].max() / XY)) + 1
    nz = int(np.ceil(V[:, 2].max() / LH)) + 1
    gx, gy = np.meshgrid((np.arange(nx) + 0.5) * XY, (np.arange(ny) + 0.5) * XY, indexing="ij")
    O = np.c_[gx.ravel(), gy.ravel(), np.full(gx.size, -1.0)]
    loc, ir, _ = RayMeshIntersector(me).intersects_location(O, np.tile([0, 0, 1.0], (len(O), 1)), multiple_hits=True)
    occ = np.zeros((nx * ny, nz), bool)
    o = np.lexsort((loc[:, 2], ir)); ir, zz = ir[o], loc[o, 2]
    starts = np.r_[0, np.flatnonzero(np.diff(ir)) + 1]; ends = np.r_[starts[1:], len(ir)]
    zc = (np.arange(nz) + 0.5) * LH
    for s, e in zip(starts, ends):
        z = zz[s:e]
        for a, b in zip(z[0::2], z[1::2]):
            occ[ir[s], (zc >= a) & (zc < b)] = True
    return occ.reshape(nx, ny, nz)

def score(occ):
    r = int(round(LH * np.tan(np.radians(50)) / XY))
    st = ndimage.generate_binary_structure(2, 1)
    unsup, islands, isl_pts = 0.0, 0, []
    for k in range(1, occ.shape[2]):
        cur, below = occ[:, :, k], occ[:, :, k - 1]
        if not cur.any():
            continue
        ok = ndimage.binary_dilation(below, st, iterations=max(r, 1))
        unsup += (cur & ~ok).sum() * XY * XY
        lab, n = ndimage.label(cur)
        if n:
            hit = np.bincount(lab[below & cur], minlength=n + 1)
            for i in range(1, n + 1):
                if hit[i] == 0:
                    islands += 1; isl_pts.append((k * LH, (lab == i).sum() * XY * XY))
    return unsup, islands, isl_pts

def rot_to(z):
    z = z / np.linalg.norm(z); a = np.array([1.0, 0, 0]) if abs(z[0]) < 0.9 else np.array([0, 1.0, 0])
    x = np.cross(a, z); x /= np.linalg.norm(x); y = np.cross(z, x)
    return np.stack([x, y, z])          # rows: new axes; p' = R @ p

if __name__ == "__main__":
    s = np.load(sys.argv[1]); AX = np.array([-0.09700185, -0.13020093, 0.98673115]); AX /= np.linalg.norm(AX)
    for P in "AB":
        V, F = s[P + "_v"].astype(float), s[P + "_f"]
        me = trimesh.Trimesh(V, F, process=False)
        poses = [("vertical, top up", AX), ("vertical, top down", -AX)]
        tf, prob = trimesh.poses.compute_stable_poses(me, n_samples=1, threshold=0.0)
        for i, (T, pr) in enumerate(zip(tf[:8], prob[:8])):
            zdir = np.linalg.inv(T[:3, :3]) @ np.array([0, 0, 1.0])   # world-up in mesh frame
            poses.append((f"lying stable pose {i} (p {pr:.2f}), axis tilt {np.degrees(np.arcsin(abs(zdir @ AX))):.1f} deg", zdir))
        print(f"== piece {P}")
        for name, z in poses:
            R = rot_to(z); W = V @ R.T
            occ = occupancy(W, F); u, n, pts = score(occ)
            print(f"  {name}: height {np.ptp(W[:, 2]):.1f} mm, unsupported {u:.1f} mm2, floating island starts {n}"
                  + (f" (first at z {pts[0][0]:.2f}, {sum(p[1] for p in pts):.1f} mm2)" if n else ""))
