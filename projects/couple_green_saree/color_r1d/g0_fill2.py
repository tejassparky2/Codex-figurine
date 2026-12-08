"""r1d G0: replace the stepped r1b glasses fuse fill by a SMOOTH one that contains it (BRIEF item 2).
The r1b fill (color_r1/parts/groom_fill.npz, parts frame) is voxelised (VX), closed (CLOSE mm ball: fills the
valleys between the row-by-row ridges), dilated DIL, Gaussian-blurred SIG -> N.  N is clipped (smoothly) to the old
fill's own footprint seen from the art front (+y) and from his face-on view (HIDE2), each closed + blurred, so it
stays behind the rims' outline in both views (the r1b rule).  Then final U N with manifold3d (face ids carried):
the old ridged surface ends inside N, every non-fill face keeps label / src / cap; new faces = frame black, src -1.
N contains the old fill (strength >= r1b) except at sharp convex corners rounded by the blur.
Taubin of the old fill alone (g0_fill.py) moved vertices <= 0.19 mm and left the ridges: not used.
usage: g0_fill2.py final.npz out.npz"""
import sys, json, time
import numpy as np
from scipy import ndimage as ndi
from skimage import measure
import trimesh
import manifold3d as mf
sys.path.insert(0, __import__("os").path.dirname(__file__))
import r1d
import os
VX, CLOSE, DIL, SIG = (float(os.environ.get(k, d)) for k, d in (("VX", 0.05), ("CLOSE", 0.3), ("DIL", 0.04), ("SIG", 0.09)))
CLIP = os.environ.get("CLIP", "0") == "1"
FOOT_CLOSE, FOOT_SIG = 0.2, 0.06
t0 = time.time()
z = dict(np.load(sys.argv[1]))
fz = np.load(r1d.JOBD / "color_r1/parts/groom_fill.npz")
Wv = fz["v"].astype(float); ff = fz["f"].astype(np.int64)
# parts frame (un-turned) -> part frame (turned): v' = v @ R(turn) (run_tail.sh)
Rt = r1d.rot(r1d.TURN["groom"])
O = trimesh.Trimesh(Wv, ff, process=False)
lo = Wv.min(0) - 0.6; hi = Wv.max(0) + 0.6
gx = np.arange(lo[0], hi[0], VX); gy = np.arange(lo[1], hi[1], VX); gz = np.arange(lo[2], hi[2], VX)
# voxelise by ray parity along +y (front axis)
X, Z = np.meshgrid(gx, gz, indexing="ij")
org = np.c_[X.ravel(), np.full(X.size, lo[1] - 1), Z.ravel()]
dirs = np.tile([0, 1.0, 0], (len(org), 1))
loc, ri, ti = O.ray.intersects_location(org, dirs, multiple_hits=True)
occ = np.zeros((len(gx), len(gy), len(gz)), bool)
order = np.lexsort((loc[:, 1], ri)); loc, ri = loc[order], ri[order]
starts = np.flatnonzero(np.r_[True, ri[1:] != ri[:-1]])
ends = np.r_[starts[1:], len(ri)]
bad = 0
for s, e in zip(starts, ends):
    ys = loc[s:e, 1]
    if len(ys) % 2:
        bad += 1; ys = ys[:-1]
    k = ri[s]; ix, iz = np.unravel_index(k, X.shape)
    for a, b in zip(ys[0::2], ys[1::2]):
        j0 = int(np.ceil((a - lo[1]) / VX)); j1 = int(np.floor((b - lo[1]) / VX))
        if j1 >= j0:
            occ[ix, j0:j1 + 1, iz] = True
print("voxels", int(occ.sum()), "vol", round(occ.sum() * VX ** 3, 1), "odd rays", bad)


def ball(r):
    k = int(np.ceil(r / VX)); a, b, c = np.mgrid[-k:k + 1, -k:k + 1, -k:k + 1]
    return (a * a + b * b + c * c) * VX * VX <= r * r + 1e-9


def disk(r):
    k = int(np.ceil(r / VX)); a, b = np.mgrid[-k:k + 1, -k:k + 1]
    return (a * a + b * b) * VX * VX <= r * r + 1e-9


pad = 12
occp = np.pad(occ, pad)
cl = ndi.binary_closing(occp, ball(CLOSE)) | occp
cl = ndi.binary_dilation(cl, ball(DIL))
fld = ndi.gaussian_filter(cl.astype(np.float32), SIG / VX)
# footprint 1: along +y (axis 1)
f1 = occp.any(1)
f1 = ndi.binary_closing(f1, disk(FOOT_CLOSE)) | f1
f1f = ndi.gaussian_filter(f1.astype(np.float32), FOOT_SIG / VX)
F1 = np.repeat(f1f[:, None, :], occp.shape[1], 1)
# footprint 2: along HIDE2 (his face-on view) = (-0.283, 0.9589, 0): plane coords (s, z), s = x*0.9589 + y*0.283
d2 = np.array([-0.283, 0.9589, 0.0]); d2 /= np.linalg.norm(d2); s2 = np.array([d2[1], -d2[0], 0.0])
GXp = np.r_[gx[0] - VX * np.arange(pad, 0, -1), gx, gx[-1] + VX * np.arange(1, pad + 1)]
GYp = np.r_[gy[0] - VX * np.arange(pad, 0, -1), gy, gy[-1] + VX * np.arange(1, pad + 1)]
S = GXp[:, None] * s2[0] + GYp[None, :] * s2[1]
s0 = S.min(); si = np.round((S - s0) / VX).astype(int); ns = si.max() + 1
f2 = np.zeros((ns, occp.shape[2]), bool)
ii, jj, kk = np.nonzero(occp)
f2[si[ii, jj], kk] = True
f2 = ndi.binary_closing(f2, disk(FOOT_CLOSE)) | f2
f2f = ndi.gaussian_filter(f2.astype(np.float32), FOOT_SIG / VX)
F2 = f2f[si]                                   # (nx, ny, nz)
N = np.minimum(np.minimum(fld, F1), F2) if CLIP else fld
vv, fN, _, _ = measure.marching_cubes(N, 0.5, spacing=(VX, VX, VX))
vv = vv + np.array([GXp[0], GYp[0], gz[0] - pad * VX])
# contains-check: old fill vertices inside N (sampled)
idxs = np.clip(np.round((Wv - [GXp[0], GYp[0], gz[0] - pad * VX]) / VX).astype(int), 0, np.array(N.shape) - 1)
inside = N[idxs[:, 0], idxs[:, 1], idxs[:, 2]] >= 0.5
print("old fill vertices inside N: %.1f %%" % (100 * inside.mean()))
# orient outward
e1 = vv[fN[:, 1]] - vv[fN[:, 0]]; e2 = vv[fN[:, 2]] - vv[fN[:, 0]]
if np.einsum("ij,ij->i", vv[fN[:, 0]] - vv.mean(0), np.cross(e1, e2)).sum() < 0:
    fN = fN[:, ::-1]
vvT = vv @ Rt
V = z["v"].astype(float); F = z["f"].astype(np.int64)
model = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32),
                            face_id=np.arange(len(F), dtype=np.uint32)))
assert model.status() == mf.Error.NoError, model.status()
fm = mf.Manifold(mf.Mesh(vert_properties=vvT.astype(np.float32), tri_verts=fN.astype(np.uint32))).as_original()
assert fm.status() == mf.Error.NoError, fm.status()
out = model + fm
parts = out.decompose()
if len(parts) > 1:
    vols = sorted([p.volume() for p in parts], reverse=True)
    print("bodies", len(parts), "dropping", [round(v, 4) for v in vols[1:6]])
    out = max(parts, key=lambda p: p.volume())
mg = out.to_mesh()
V2 = np.asarray(mg.vert_properties)[:, :3].astype(np.float64); F2 = np.asarray(mg.tri_verts).astype(np.int64)
run_idx, run_oid, fid = np.asarray(mg.run_index), np.asarray(mg.run_original_id), np.asarray(mg.face_id)
tri_run = np.searchsorted(run_idx[1:], np.arange(len(F2)) * 3, side="right")
from_model = run_oid[tri_run] != fm.original_id()
o = {"v": V2.astype(z["v"].dtype), "f": F2.astype(z["f"].dtype)}
nf = len(F)
for k, v in z.items():
    if k in ("v", "f") or not hasattr(v, "__len__") or len(v) != nf:
        continue
    a = np.zeros(len(F2), dtype=v.dtype) if v.dtype == bool else np.full(len(F2), -1, dtype=v.dtype)
    a[from_model] = v[fid[from_model]]
    o[k] = a
o["l"][~from_model] = 1
np.savez(sys.argv[2], **o)
rep = {"old_fill_mm3": round(float(O.volume), 2), "new_fill_mm3": round(float(fm.volume()), 2),
       "old_inside_pct": round(float(100 * inside.mean()), 1), "volume": [round(model.volume(), 1), round(out.volume(), 1)],
       "faces": [nf, len(F2)], "new_faces": int((~from_model).sum()), "params": dict(VX=VX, CLOSE=CLOSE, DIL=DIL, SIG=SIG),
       "seconds": round(time.time() - t0, 1)}
json.dump(rep, open(sys.argv[2] + ".json", "w"), indent=1); print(json.dumps(rep))
