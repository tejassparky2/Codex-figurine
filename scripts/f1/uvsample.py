#!/usr/bin/env python3
"""F1: exact-UV texture sampling for a mesh that is NOT the Tripo mesh (decimated, repaired, cut).

Every sample point is projected onto the closest point of the ORIGINAL textured surface (KD-tree on the source
face centroids, then the exact point-triangle distance over the k nearest candidates), its barycentric weights give
the UV of that point on the original wedge UVs, and the 4K texture is sampled bilinearly there.  So a decimated
face gets the texture of the surface it replaces, not the colour of a far-away vertex.

    from f1.uvsample import load_glb_uv, sample_faces
    src = load_glb_uv("model.glb", height=150)          # print frame (Z up, front -Y, mm), like scripts/intake.py
    rgb, dist = sample_faces(src, V, F, samples=4)       # per-face mean colour (uint8) and the projection distance

GPU (CuPy) for the point-triangle math when there is one (RULES 8.6), cKDTree workers=-1.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[1]))
import glbread  # noqa: E402
import speed  # noqa: E402
from pipeline.intake import to_print_frame  # noqa: E402


def load_glb_uv(path, height=150.0, turn_deg=0.0):
    """GLB -> dict(v (raw, print frame), f, uv (per raw vertex), tex (H,W,3 uint8), factor, scale)."""
    g = glbread.GLB(path)
    V, F, UV, tex, factor = [], [], [], None, None
    off = 0
    for mesh_idx, world, _ in g._walk():
        for prim in g.gltf["meshes"][mesh_idx].get("primitives", []):
            if prim.get("mode", 4) != 4 or "POSITION" not in prim["attributes"]:
                continue
            a = prim["attributes"]
            pos = np.atleast_2d(np.asarray(g.accessor(a["POSITION"]), np.float64))
            n = len(pos)
            idx = (np.asarray(g.accessor(prim["indices"])).astype(np.int64).ravel() if "indices" in prim
                   else np.arange(n))
            hom = np.hstack([pos, np.ones((n, 1))])
            V.append((hom @ world.T)[:, :3])
            F.append(idx[: len(idx) // 3 * 3].reshape(-1, 3) + off)
            t, fac = g._material_color(prim.get("material"))
            if t is None or "TEXCOORD_0" not in a:
                raise SystemExit(f"{path}: a primitive has no base-colour texture / TEXCOORD_0")
            if tex is not None and t.shape != tex.shape:
                raise SystemExit(f"{path}: several textures; uvsample handles one")
            tex, factor = t, fac
            UV.append(np.atleast_2d(np.asarray(g.accessor(a["TEXCOORD_0"]), np.float64)))
            off += n
    V = np.vstack(V)
    P, s = to_print_frame(V, height, True, turn_deg)
    return {"v": P.astype(np.float64), "f": np.vstack(F), "uv": np.vstack(UV), "tex": tex,
            "factor": np.asarray(factor, float), "scale": s}


def _closest_on_tri(m, p, a, b, c):
    """Ericson 5.1.5, vectorised (numpy or cupy module m).  p, a, b, c: (N,3) -> barycentric (N,3)."""
    ab, ac, ap = b - a, c - a, p - a
    d1 = (ab * ap).sum(1); d2 = (ac * ap).sum(1)
    bp = p - b
    d3 = (ab * bp).sum(1); d4 = (ac * bp).sum(1)
    cp = p - c
    d5 = (ab * cp).sum(1); d6 = (ac * cp).sum(1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    den = m.where(m.abs(va + vb + vc) < 1e-30, 1e-30, va + vb + vc)
    v = vb / den; w = vc / den                          # interior
    u = 1 - v - w
    bary = m.stack([u, v, w], 1)

    def put(mask, uu, vv, ww):
        nonlocal bary
        bary = m.where(mask[:, None], m.stack([uu, vv, ww], 1), bary)
    z = m.zeros_like(d1); o = m.ones_like(d1)
    # edges (order matters: later regions override earlier ones only where they apply)
    t = d1 / m.where(d1 - d3 == 0, 1e-30, d1 - d3)
    put((vc <= 0) & (d1 >= 0) & (d3 <= 0), 1 - t, t, z)                        # AB
    t = d2 / m.where(d2 - d6 == 0, 1e-30, d2 - d6)
    put((vb <= 0) & (d2 >= 0) & (d6 <= 0), 1 - t, z, t)                        # AC
    t = (d4 - d3) / m.where((d4 - d3) + (d5 - d6) == 0, 1e-30, (d4 - d3) + (d5 - d6))
    put((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0), z, 1 - t, t)          # BC
    put((d1 <= 0) & (d2 <= 0), o, z, z)                                         # vertex regions
    put((d3 >= 0) & (d4 <= d3), z, o, z)
    put((d6 >= 0) & (d5 <= d6), z, z, o)
    return bary


def project(src, P, k=8, tree=None, chunk=400_000, normals=None, w_normal=0.3):
    """Closest point on the source surface for each point P (N,3) -> (face id, barycentric (N,3), distance).
    normals (N,3): the points' own unit normals; then the pick is distance + w_normal * (1 - n.n_src), so a thin
    sheet's far side (ear, cape, finger) is not taken for the near side."""
    Vs, Fs = src["v"], src["f"]
    if tree is None:
        tree = src.get("_tree")
        if tree is None:
            tree = cKDTree(Vs[Fs].mean(1))
        src["_tree"] = tree
    if normals is not None and "_fn" not in src:
        T0 = Vs[Fs]
        n0 = np.cross(T0[:, 1] - T0[:, 0], T0[:, 2] - T0[:, 0])
        src["_fn"] = n0 / np.maximum(np.linalg.norm(n0, axis=1), 1e-30)[:, None]
        del T0
    m = speed.xp()
    fid = np.empty(len(P), np.int64); bar = np.empty((len(P), 3)); dist = np.empty(len(P))
    for s in range(0, len(P), chunk):
        p = P[s:s + chunk]
        _, cand = tree.query(p, k=k, workers=-1)                         # (n,k)
        T = Vs[Fs[cand.ravel()]]                                         # (n*k,3,3)
        pd = speed.to_dev(np.repeat(p, k, axis=0)); Td = speed.to_dev(T)
        b = _closest_on_tri(m, pd, Td[:, 0], Td[:, 1], Td[:, 2])
        q = (b[:, :, None] * Td).sum(1)
        d = m.linalg.norm(q - pd, axis=1).reshape(-1, k)
        if normals is not None:
            nd = speed.to_dev(np.repeat(normals[s:s + chunk], k, axis=0))
            dots = (nd * speed.to_dev(src["_fn"][cand.ravel()])).sum(1).reshape(-1, k)
            j = m.argmin(d + w_normal * (1 - dots), 1)
        else:
            j = m.argmin(d, 1)
        r = m.arange(len(p))
        bb = b.reshape(-1, k, 3)[r, j]
        fid[s:s + len(p)] = cand[np.arange(len(p)), speed.to_host(j)]
        bar[s:s + len(p)] = speed.to_host(bb)
        dist[s:s + len(p)] = speed.to_host(d[r, j])
    return fid, bar, dist


# barycentric sample layouts inside a face (rows sum to 1)
LAYOUTS = {1: np.array([[1 / 3, 1 / 3, 1 / 3]]),
           4: np.array([[1 / 3, 1 / 3, 1 / 3], [2 / 3, 1 / 6, 1 / 6], [1 / 6, 2 / 3, 1 / 6], [1 / 6, 1 / 6, 2 / 3]]),
           7: np.array([[1 / 3, 1 / 3, 1 / 3], [2 / 3, 1 / 6, 1 / 6], [1 / 6, 2 / 3, 1 / 6], [1 / 6, 1 / 6, 2 / 3],
                        [1 / 6, 5 / 12, 5 / 12], [5 / 12, 1 / 6, 5 / 12], [5 / 12, 5 / 12, 1 / 6]])}


def sample_points(src, P, k=8):
    """Texture colour (float RGB 0-255) at points P projected onto the source surface, + the projection distance."""
    fid, bar, dist = project(src, P, k)
    uv = (bar[:, :, None] * src["uv"][src["f"][fid]]).sum(1)
    col = glbread._sample(src["tex"], uv, "bilinear") * (src["factor"][:3] / 255.0)    # factor is 0-255
    return col, dist


def sample_faces(src, V, F, samples=4, k=8, chunk_faces=300_000):
    """Mean texture colour over each face of (V, F) -> (rgb uint8 (M,3), max projection distance per face)."""
    W = LAYOUTS[samples]
    rgb = np.empty((len(F), 3), np.uint8); dmax = np.empty(len(F))
    for s in range(0, len(F), chunk_faces):
        T = V[F[s:s + chunk_faces]]                                       # (n,3,3)
        P = np.einsum("sk,nkd->nsd", W, T).reshape(-1, 3)
        col, d = sample_points(src, P, k)
        rgb[s:s + len(T)] = np.clip(col.reshape(len(T), len(W), 3).mean(1), 0, 255).round().astype(np.uint8)
        dmax[s:s + len(T)] = d.reshape(len(T), len(W)).max(1)
    return rgb, dmax


if __name__ == "__main__":                                                # selftest: a unit triangle
    m = np
    a = np.array([[0., 0, 0]] * 4); b = np.array([[1., 0, 0]] * 4); c = np.array([[0., 1, 0]] * 4)
    p = np.array([[0.2, 0.2, 1.0], [2, 0, 0], [-1, -1, 0], [0.6, 0.6, 0]])
    bb = _closest_on_tri(m, p, a, b, c)
    q = (bb[:, :, None] * np.stack([a, b, c], 1)).sum(1)
    assert np.allclose(q, [[0.2, 0.2, 0], [1, 0, 0], [0, 0, 0], [0.5, 0.5, 0]]), q
    print("uvsample selftest PASS")
