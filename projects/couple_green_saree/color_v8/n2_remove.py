"""color_v8 n2: remove Tripo's donut nose ring and rebuild her LEFT nostril wing from her RIGHT one.
Tripo made the ring INSTEAD of the left wing (after deleting the ring a C-shaped ridge stays and there is no wing), so:
1. delete the left-wing REGION (face frame, u from the nose-tip midline: REGION) + the ring faces (n1) + floating bits;
2. pymeshlab close hole, isotropic remesh of the new faces (TL mm), bi-harmonic fair (old vertices fixed) = baseline;
3. the same delete + fill + fair on the MIRRORED region of her right side (a copy) gives the right baseline; the right
   WING BUMP = original right surface minus its faired baseline, measured along the face normal N on a 0.05 mm grid;
4. left patch vertices move along N by that bump at the mirrored (u, v)  -> the left wing = the right wing's shape,
   relative to a smooth baseline (robust to the face's asymmetry / a few degrees of frame error; the first try, a
   projection onto the mirrored right side, left 0.7 mm steps and flat walls: renders/n2_try_mirror_proj.png).
out: work/base_noring.npz (v, f, src: base face per face or -1 = new patch face, patch: bool), renders/n2_ring_removed.png
usage: n2_remove.py [--render]"""
import sys, json, os
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import numpy as np, v8
import meshops
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from scipy.interpolate import RegularGridInterpolator
import pymeshlab as ml
import trimesh

TL = 0.10
RU0, RU1, RV0, RV1 = (float(x) for x in os.environ.get("REGION", "1.5,3.6,-5.8,-2.2").split(","))
GAIN = float(os.environ.get("GAIN", "0"))
V, F = v8.mesh()
o, R, U, N, D = v8.frame("bride")
umid = json.load(open(H / "work/n1.json"))["umid"]
ring = np.load(H / "work/ring.npy")
c0 = V[F].mean(1); r0 = c0 - o; u0, v0, n0 = r0 @ R - umid, r0 @ U, r0 @ N


def lap(Fx, n):
    e = np.unique(np.sort(np.concatenate([Fx[:, [0, 1]], Fx[:, [1, 2]], Fx[:, [2, 0]]]), 1), axis=0)
    A = sp.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
    A.data[:] = 1.0
    return sp.diags(np.asarray(A.sum(1)).ravel()) - A


def fill_fair(dele):
    keep = ~dele; Fk = F[keep]; srck = np.flatnonzero(keep)
    fa, fb, _ = meshops.face_adjacency(Fk, len(V))
    nc, cp = connected_components(sp.coo_matrix((np.ones(len(fa)), (fa, fb)), shape=(len(Fk),) * 2), directed=False)
    main = cp == np.argmax(np.bincount(cp, minlength=nc))
    dropped = int((~main).sum())
    Fk = Fk[main]; srck = srck[main]
    used = np.unique(Fk); remap = -np.ones(len(V), np.int64); remap[used] = np.arange(len(used))
    V1 = V[used]; F1 = remap[Fk]
    ms = ml.MeshSet(); ms.add_mesh(ml.Mesh(vertex_matrix=V1, face_matrix=F1.astype(np.int32)))
    ms.meshing_close_holes(maxholesize=4000, newfaceselected=True, selfintersection=False)
    ms.meshing_isotropic_explicit_remeshing(targetlen=ml.PureValue(TL), iterations=6, selectedonly=True,
                                           adaptive=False, featuredeg=60, checksurfdist=False)
    m = ms.current_mesh()
    V2 = m.vertex_matrix().astype(np.float64); F2 = m.face_matrix().astype(np.int64)
    dv, iv = cKDTree(V1).query(V2); old_v = dv < 1e-7
    key = {tuple(sorted(t)): k for k, t in enumerate(F1.tolist())}
    src = -np.ones(len(F2), np.int64)
    for k, t in enumerate(F2):
        if old_v[t].all():
            j = key.get(tuple(sorted(iv[t].tolist())))
            if j is not None:
                src[k] = srck[j]
    patch = src < 0
    free = np.zeros(len(V2), bool); free[np.unique(F2[patch])] = True; free &= ~old_v
    Lm = lap(F2, len(V2)); L2 = (Lm @ Lm).tocsr()
    fi = np.flatnonzero(free); fx = np.flatnonzero(~free)
    A = L2[fi][:, fi].tocsc(); B = L2[fi][:, fx]
    X = V2.copy()
    for d_ in range(3):
        X[fi, d_] = spsolve(A, -B @ V2[fx, d_])
    print(f"  fill+fair: deleted {dele.sum()} faces (+{dropped} floating), patch {patch.sum()} faces, {len(fi)} free verts")
    return X, F2, src, patch, fi


def nmap(Vx, Fx, uu, vv):
    """n (along N) of the first hit of a ray along -N at face-frame (u from midline, v)."""
    P = o + np.outer(uu + umid, R) + np.outer(vv, U) + N * 8.0
    tm = trimesh.Trimesh(Vx, Fx, process=False)
    loc, ri, _ = tm.ray.intersects_location(P, np.tile(-N, (len(P), 1)), multiple_hits=False)
    out = np.full(len(P), np.nan); out[ri] = (loc - o) @ N
    return out


regL = (u0 > RU0) & (u0 < RU1) & (v0 > RV0) & (v0 < RV1) & (n0 > -6)
regR = (u0 < -RU0) & (u0 > -RU1) & (v0 > RV0) & (v0 < RV1) & (n0 > -6)
print("left (ring side):")
X, F2, src, patch, fi = fill_fair(ring | regL)
if GAIN == 0:   # r3 default: ring + ridge only, faired (the bump transfer made a fin: renders/n2_try_bump_fin.png)
    XR, FR = V, F
else:
    print("right (mirror source, copy):")
    XR, FR, _, _, _ = fill_fair(regR)
gu = np.arange(RU0 - 0.2, RU1 + 0.2, 0.05); gv = np.arange(RV0 - 0.2, RV1 + 0.2, 0.05)
UU, VV = np.meshgrid(gu, gv, indexing="ij")
n_orig = nmap(V, F, -UU.ravel(), VV.ravel()); n_fair = nmap(XR, FR, -UU.ravel(), VV.ravel())
dd = (n_orig - n_fair).reshape(UU.shape)
bump = np.where(np.isfinite(dd), dd, 0.0)
print(f"right wing bump: max {bump.max():.2f} mm, min {bump.min():.2f} mm, area > 0.1 mm: {(bump > 0.1).sum() * 0.0025:.2f} mm2")
itp = RegularGridInterpolator((gu, gv), bump, bounds_error=False, fill_value=0.0)
q = X[fi] - o; qu = q @ R - umid; qv = q @ U
X[fi] += GAIN * itp(np.c_[qu, qv])[:, None] * N[None]
np.savez(H / "work/base_noring.npz", v=X, f=F2.astype(np.int32), src=src, patch=patch)
np.save(H / "work/bump_grid.npy", np.stack([UU, VV, bump]))
e = np.sort(np.concatenate([F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]]), 1)
_, cnt = np.unique(e[:, 0] * len(X) + e[:, 1], return_counts=True)
fa2, fb2, _ = meshops.face_adjacency(F2, len(X))
nb, _ = connected_components(sp.coo_matrix((np.ones(len(fa2)), (fa2, fb2)), shape=(len(F2),) * 2), directed=False)
print(f"topology: edges used != 2: {(cnt != 2).sum()}, bodies {nb}, faces {len(F2)} (base {len(F)})")
json.dump({"region_u_v": [RU0, RU1, RV0, RV1], "gain": GAIN, "bump_max_mm": float(bump.max()), "faces": int(len(F2)),
           "patch_faces": int(patch.sum()), "open_edges": int((cnt == 1).sum()), "nonmanifold": int((cnt > 2).sum()),
           "bodies": int(nb)}, open(H / "work/n2.json", "w"), indent=1)
if "--render" in sys.argv:
    import rv
    hd = v8.heads()["bride"]
    tiles = []
    for nm, (VV_, FF, LL) in (("before", (V, F, np.where(ring | regL, 8, 6))), ("after", (X, F2, np.where(patch, 7, 6)))):
        c = VV_[FF].mean(1); rel = c - o; u, v, n = rel @ R, rel @ U, rel @ N
        s = np.flatnonzero((np.abs(u - umid) < 12) & (v > -14) & (v < 6) & (n > -14))
        rm = -np.ones(len(VV_), np.int64); vs = np.unique(FF[s]); rm[vs] = np.arange(len(vs))
        for mode in (("grey", "lit") if nm == "after" else ("grey",)):
            lk = rv.Look(VV_[vs], rm[FF[s]], LL[s])
            p = o + R * (umid + 0.5) + U * (-4.8)
            for (yw, el) in ((0, 0), (-35, 0), (-70, 0), (0, -50), (35, 0)):
                im, _ = lk.shot(p, 5.0, yw + hd["yaw_deg"], el, 360, mode=mode)
                tiles.append(rv.label(im, f"{nm} {mode} y{yw} e{el}"))
    rv.grid(tiles, 5).save(H / "renders/n2_ring_removed.png")
