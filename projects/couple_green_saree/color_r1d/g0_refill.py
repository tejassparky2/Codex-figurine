"""r1d G0 (BRIEF item 2): REPLACE the r1b glasses fuse fill by a smooth one.
The r1b fill O (color_r1/parts/groom_fill.npz) has row-by-row ridges up to ~0.3 mm (per-pixel gap depths and the
HIDE2 per-row trim) and a toothed seam on the cheek; Taubin on its vertices (g0_fill.py) moved them <= 0.19 mm and
left the ridges; a smooth envelope unioned on top (g0_fill2.py) let the old surface poke through.  So:
  1. X = dilate(O, DX) - P   (P = the prefuse part solid): final - X removes the old fill (the face / rim surface it
     had swallowed comes back as the X cut faces, lying on P's surface);
  2. N = blur(closing(O, CLOSE), SIG) clipped smoothly to (a) O's front footprint (= the rims' outline, the r1b rule)
     eroded ERO, and (b) O's footprint along his face-on view (HIDE2) closed by CLOSE2 (the row steps become a smooth
     outline); old volume is kept within a few % (strength: fragile gate re-run after);
  3. result = (final - X) U N, manifold3d with face ids: kept faces keep label/src/cap; X faces = 'restored' (label set
     later by the face pass, src -2); N faces = frame black, src -1.
usage: g0_refill.py final.npz out.npz"""
import sys, json, time, os
import numpy as np
from scipy import ndimage as ndi
from skimage import measure
import trimesh
import manifold3d as mf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1d
P_ = {k: float(os.environ.get(k, d)) for k, d in (("VX", 0.04), ("DX", 0.08), ("CLOSE", 0.35), ("SIG", 0.1),
                                                   ("ERO", 0.06), ("CLOSE2", 0.35), ("FSIG", 0.12))}
VX = P_["VX"]
t0 = time.time()
z = dict(np.load(sys.argv[1]))
Rt = r1d.rot(r1d.TURN["groom"])
fz = np.load(r1d.JOBD / "color_r1/parts/groom_fill.npz")
Wv = fz["v"].astype(float); ff = fz["f"].astype(np.int64)
pf = np.load(r1d.JOBD / "color_r1/parts/groom_prefuse.npz")
O = trimesh.Trimesh(Wv, ff, process=False)
pad = 14
lo = Wv.min(0) - pad * VX; hi = Wv.max(0) + pad * VX
gx = np.arange(lo[0], hi[0], VX); gy = np.arange(lo[1], hi[1], VX); gz = np.arange(lo[2], hi[2], VX)
X, Z = np.meshgrid(gx, gz, indexing="ij")
org = np.c_[X.ravel(), np.full(X.size, lo[1] - 1), Z.ravel()]
loc, ri, _ = O.ray.intersects_location(org, np.tile([0, 1.0, 0], (len(org), 1)), multiple_hits=True)
occ = np.zeros((len(gx), len(gy), len(gz)), bool)
order = np.lexsort((loc[:, 1], ri)); loc, ri = loc[order], ri[order]
st = np.flatnonzero(np.r_[True, ri[1:] != ri[:-1]]); en_ = np.r_[st[1:], len(ri)]
for s, e in zip(st, en_):
    ys = loc[s:e, 1]; ys = ys[:len(ys) // 2 * 2]
    ix, iz = np.unravel_index(ri[s], X.shape)
    for a, b in zip(ys[0::2], ys[1::2]):
        j0 = int(np.ceil((a - lo[1]) / VX)); j1 = int(np.floor((b - lo[1]) / VX))
        if j1 >= j0:
            occ[ix, j0:j1 + 1, iz] = True
org0 = np.array([gx[0], gy[0], gz[0]])


def ball(r):
    k = int(np.ceil(r / VX)); a, b, c = np.mgrid[-k:k + 1, -k:k + 1, -k:k + 1]
    return (a * a + b * b + c * c) * VX * VX <= r * r + 1e-9


def disk(r):
    k = int(np.ceil(r / VX)); a, b = np.mgrid[-k:k + 1, -k:k + 1]
    return (a * a + b * b) * VX * VX <= r * r + 1e-9


def mesh_of(field, iso=0.5):
    vv, fN, _, _ = measure.marching_cubes(field, iso, spacing=(VX, VX, VX))
    vv = vv + org0
    e1 = vv[fN[:, 1]] - vv[fN[:, 0]]; e2 = vv[fN[:, 2]] - vv[fN[:, 0]]
    if np.einsum("ij,ij->i", vv[fN[:, 0]] - vv.mean(0), np.cross(e1, e2)).sum() < 0:
        fN = fN[:, ::-1]
    return mf.Manifold(mf.Mesh(vert_properties=(vv @ Rt).astype(np.float32), tri_verts=fN.astype(np.uint32)))


# 1. X = dilate(O) - P
Od = mesh_of(ndi.gaussian_filter(ndi.binary_dilation(occ, ball(P_["DX"])).astype(np.float32), 0.6))
Pv = pf["v"].astype(float) @ Rt
Pm = mf.Manifold(mf.Mesh(vert_properties=Pv.astype(np.float32), tri_verts=pf["f"].astype(np.uint32)))
assert Pm.status() == mf.Error.NoError and Od.status() == mf.Error.NoError
Xm = Od - Pm
# 2. N
cl = ndi.binary_closing(occ, ball(P_["CLOSE"])) | occ
fld = ndi.gaussian_filter(cl.astype(np.float32), P_["SIG"] / VX)
f1 = occ.any(1)
f1 = ndi.binary_closing(f1, disk(P_["CLOSE2"])) | f1
f1 = ndi.binary_erosion(f1, disk(P_["ERO"]))
F1 = ndi.gaussian_filter(f1.astype(np.float32), P_["FSIG"] / VX)[:, None, :]
d2 = np.array([-0.283, 0.9589, 0.0]); d2 /= np.linalg.norm(d2); s2 = np.array([d2[1], -d2[0], 0.0])
S = gx[:, None] * s2[0] + gy[None, :] * s2[1]                 # (nx, ny) plane coordinate
s0 = S.min() - 1.0; ns = int((S.max() + 1.0 - s0) / VX) + 1
ii, jj, kk = np.nonzero(occ)
f2 = np.zeros((ns, len(gz)), bool); f2[np.round((S[ii, jj] - s0) / VX).astype(int), kk] = True
f2 = ndi.binary_closing(f2, disk(P_["CLOSE2"])) | f2
f2f = ndi.gaussian_filter(f2.astype(np.float32), P_["FSIG"] / VX)
SS = np.broadcast_to(((S - s0) / VX)[:, :, None], occ.shape)
KK = np.broadcast_to(np.arange(len(gz))[None, None, :], occ.shape)
F2 = ndi.map_coordinates(f2f, [SS.ravel(), KK.ravel()], order=1).reshape(occ.shape)
Nf = np.minimum(np.minimum(fld, F1), F2)
Nm = mesh_of(Nf)
assert Nm.status() == mf.Error.NoError, Nm.status()
# 3. result
V = z["v"].astype(float); F = z["f"].astype(np.int64)
model = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32),
                            face_id=np.arange(len(F), dtype=np.uint32)))
assert model.status() == mf.Error.NoError
Xo, No = Xm.as_original(), Nm.as_original()
out = (model - Xo) + No
parts = out.decompose()
nb = len(parts)
if nb > 1:
    vols = sorted([p.volume() for p in parts], reverse=True)
    print("bodies", nb, "dropping", [round(v, 4) for v in vols[1:6]])
    out = max(parts, key=lambda p: p.volume())
mg = out.to_mesh()
V2 = np.asarray(mg.vert_properties)[:, :3].astype(np.float64); F2_ = np.asarray(mg.tri_verts).astype(np.int64)
run_idx, run_oid, fid = np.asarray(mg.run_index), np.asarray(mg.run_original_id), np.asarray(mg.face_id)
tri_run = np.searchsorted(run_idx[1:], np.arange(len(F2_)) * 3, side="right")
oid = run_oid[tri_run]
fromX = oid == Xo.original_id(); fromN = oid == No.original_id(); from_model = ~(fromX | fromN)
o = {"v": V2.astype(z["v"].dtype), "f": F2_.astype(z["f"].dtype)}
nf = len(F)
for k, v in z.items():
    if k in ("v", "f") or not hasattr(v, "__len__") or len(v) != nf:
        continue
    a = np.zeros(len(F2_), dtype=v.dtype) if v.dtype == bool else np.full(len(F2_), -1, dtype=v.dtype)
    a[from_model] = v[fid[from_model]]
    o[k] = a
o["l"][fromN] = 1
o["src"][fromX] = -2; o["l"][fromX] = 0
oldfill = from_model & (o["src"] == -1)
np.savez(sys.argv[2], **o)
A = 0.5 * np.linalg.norm(np.cross(V2[F2_[:, 1]] - V2[F2_[:, 0]], V2[F2_[:, 2]] - V2[F2_[:, 0]]), axis=1)
rep = {"params": P_, "old_fill_mm3": round(float(O.volume), 2), "new_fill_mm3": round(float(Nm.volume()), 2),
       "X_mm3": round(Xm.volume(), 2), "volume_in_out": [round(model.volume(), 1), round(out.volume(), 1)], "bodies": nb,
       "faces": [nf, len(F2_)], "N_faces": int(fromN.sum()), "X_faces": int(fromX.sum()), "X_mm2": round(float(A[fromX].sum()), 2),
       "old_fill_faces_left": int(oldfill.sum()), "old_fill_mm2_left": round(float(A[oldfill].sum()), 3),
       "seconds": round(time.time() - t0, 1)}
json.dump(rep, open(sys.argv[2] + ".json", "w"), indent=1); print(json.dumps(rep))
