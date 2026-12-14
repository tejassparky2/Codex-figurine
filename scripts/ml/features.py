"""Per-face features for any figurine at print scale (mm).  Shared by the colour model and the fault ranker.

Scale-true in millimetres (voxel pooling at fixed mm sizes, not "k rings", so a 0.03 mm re-meshed final and a 0.1 mm
Tripo part give the same numbers).  Everything is numpy / scipy / embree; 1-7 M faces in 10-60 s.

Face features (candidate-independent), FACE_NAMES:
  texture   L a b of the face; voxel mean L a b at 0.6 / 2.0 mm; L and chroma std at 0.6 / 2.0 mm
  geometry  normal x y z; normal coherence |mean n| at 0.6 / 2 / 5 mm (1 = flat); signed offset of the face from the
            local mean surface along its normal at 0.6 / 2 / 5 mm (+ bump, - cavity, in units of the scale);
            max convex / concave smoothed dihedral at the face (deg); distance to the nearest clay crease (25 / 50 deg,
            capped 3 mm); ambient occlusion (share of 16 hemisphere rays that escape, sampled + interpolated);
            relative height; log face area
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT))

FACE_NAMES = (["L", "a", "b"] + [f"{c}_m{s}" for s in ("06", "20") for c in ("L", "a", "b")] +
              [f"{c}_sd{s}" for s in ("06", "20") for c in ("L", "C")] +
              ["nx", "ny", "nz"] + [f"coh{s}" for s in ("06", "20", "50")] + [f"off{s}" for s in ("06", "20", "50")] +
              ["dih_cvx", "dih_ccv", "dcr25", "dcr50", "ao", "zrel", "logarea"])
SCALES_TEX = (0.6, 2.0)
SCALES_GEO = (0.6, 2.0, 5.0)


class Mesh:
    """faces, centroids, normals, areas, face adjacency (manifold edges) of one model, in mm."""

    def __init__(self, V, F, adj=True):
        import meshops
        self.V = np.asarray(V, np.float64); self.F = np.asarray(F, np.int64)
        self.n = len(self.F)
        self.normal, self.area = meshops.face_normals_areas(self.V, self.F)
        self.cent = self.V[self.F].mean(1)
        if adj:                                        # light mode (area / centroid only) skips the adjacency
            self.fa, self.fb, self.ev = meshops.face_adjacency(self.F, len(self.V))
            self.EL = np.linalg.norm(self.V[self.ev[:, 0]] - self.V[self.ev[:, 1]], axis=1)
        self._A = None

    def adj(self):
        if self._A is None:
            n = self.n
            self._A = sparse.coo_matrix((np.ones(2 * len(self.fa), np.float32), (np.r_[self.fa, self.fb], np.r_[self.fb, self.fa])),
                                        shape=(n, n)).tocsr()
        return self._A

    def smoothed_normals(self, it=2):
        A = self.adj()
        nn = self.normal * self.area[:, None]
        for _ in range(it):
            nn = nn + A @ nn
        return nn / np.maximum(np.linalg.norm(nn, axis=1), 1e-15)[:, None]


def _voxel_inv(C, s, off):
    key = np.floor((C + off) / s).astype(np.int64)
    key -= key.min(0)
    dims = key.max(0) + 1
    idx = (key[:, 0] * dims[1] + key[:, 1]) * dims[2] + key[:, 2]
    u, inv = np.unique(idx, return_inverse=True)
    return inv, len(u)


def voxel_pool(C, X, w, s, offsets=2):
    """area-weighted mean of X (n,d) over mm voxels of size s, averaged over `offsets` shifted grids (less blocky)."""
    X = np.asarray(X, np.float64)
    if X.ndim == 1:
        X = X[:, None]
    out = np.zeros(X.shape, np.float64)
    for o in range(offsets):
        inv, nv = _voxel_inv(C, s, o * s / offsets)
        W = np.bincount(inv, w, nv)
        for j in range(X.shape[1]):
            out[:, j] += (np.bincount(inv, X[:, j] * w, nv) / np.maximum(W, 1e-30))[inv]
    return out / offsets


def ambient_occlusion(M, n_samples=200_000, rays=16, seed=0):
    """share of hemisphere rays that escape, on a random face sample, then interpolated (k=4) to every face."""
    from qa_az.render import EmbreeIds
    rng = np.random.default_rng(seed)
    s = rng.choice(M.n, min(n_samples, M.n), replace=False)
    E = EmbreeIds(M.V, M.F)
    d = rng.normal(size=(rays, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    nr = M.normal[s]
    D = np.repeat(d[None], len(s), 0)                                   # (S, rays, 3)
    flip = np.einsum("srk,sk->sr", D, nr) < 0
    D[flip] *= -1                                                       # hemisphere about the face normal
    org = np.repeat((M.cent[s] + nr * 0.02)[:, None], rays, 1)
    _, dist = E.cast(org.reshape(-1, 3), D.reshape(-1, 3))
    ao = (~np.isfinite(dist) | (dist > 15.0)).reshape(len(s), rays).mean(1)
    dd, j = cKDTree(M.cent[s]).query(M.cent, k=4, workers=-1)
    w = 1.0 / (dd + 0.05)
    return (ao[j] * w).sum(1) / w.sum(1)


def face_features(M, lab, ao=True, log=print):
    """(n, len(FACE_NAMES)) float32."""
    import time
    t0 = time.time()
    C, w = M.cent, M.area
    cols = [lab]
    sd = []
    chroma = np.hypot(lab[:, 1], lab[:, 2])
    for s in SCALES_TEX:
        m = voxel_pool(C, np.c_[lab, lab[:, 0] ** 2, chroma, chroma ** 2], w, s)
        cols.append(m[:, :3])
        sd.append(np.sqrt(np.maximum(m[:, 3] - m[:, 0] ** 2, 0))); sd.append(np.sqrt(np.maximum(m[:, 5] - m[:, 4] ** 2, 0)))
    cols.append(np.stack(sd, 1))
    cols.append(M.normal)
    coh, off = [], []
    for s in SCALES_GEO:
        m = voxel_pool(C, np.c_[M.normal, C], w, s)
        coh.append(np.linalg.norm(m[:, :3], axis=1))
        off.append(np.einsum("ij,ij->i", C - m[:, 3:], M.normal) / s)
    cols.append(np.stack(coh, 1)); cols.append(np.stack(off, 1))
    log(f"    pooled features {time.time() - t0:.0f} s"); t1 = time.time()
    sn = M.smoothed_normals(2)
    fa, fb = M.fa, M.fb
    ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", sn[fa], sn[fb]), -1, 1)))
    convex = np.einsum("ij,ij->i", C[fb] - C[fa], M.normal[fa]) < 0
    cv = np.zeros(M.n); cc = np.zeros(M.n)
    a1 = np.where(convex, ang, 0); a2 = np.where(convex, 0, ang)
    np.maximum.at(cv, fa, a1); np.maximum.at(cv, fb, a1); np.maximum.at(cc, fa, a2); np.maximum.at(cc, fb, a2)
    dcr = []
    for th in (25.0, 50.0):
        cf = np.zeros(M.n, bool); hit = ang > th; cf[fa[hit]] = True; cf[fb[hit]] = True
        if cf.any():
            d, _ = cKDTree(C[cf]).query(C, distance_upper_bound=3.0, workers=-1)
            dcr.append(np.minimum(d, 3.0))
        else:
            dcr.append(np.full(M.n, 3.0))
    cols.append(np.c_[cv, cc, dcr[0], dcr[1]])
    log(f"    creases {time.time() - t1:.0f} s"); t1 = time.time()
    aov = ambient_occlusion(M) if ao else np.full(M.n, 0.5)
    log(f"    ambient occlusion {time.time() - t1:.0f} s")
    z = C[:, 2]
    zrel = (z - z.min()) / max(z.max() - z.min(), 1e-9)
    cols.append(np.c_[aov, zrel, np.log(np.maximum(w, 1e-8))])
    X = np.concatenate([np.asarray(c, np.float64).reshape(M.n, -1) for c in cols], 1).astype(np.float32)
    assert X.shape[1] == len(FACE_NAMES), (X.shape, len(FACE_NAMES))
    return X
