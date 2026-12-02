#!/usr/bin/env python3
"""Make glasses strong: fuse the frames to the face so they cannot snap off during support removal or shipping.

Why (owner, 2026-12-02): family #00025 v11 - "the glass broke while removing support ... 26 hours of print".  The frame
rings were ~0.8 mm deep (0.4 mm at the thinnest) and STOOD OFF the face, held only at the temples and the nose; tree
supports touched the rims.  The earlier check compared thickness with a print that happened to survive and called it
OK; nothing was reinforced.

What it does: every frame face (paint colour --frame-label, thin, inside --box if given) shoots a ray along its outward
normal; when the ray meets the skin/head (a non-frame surface, facing back at the ray) within --gap mm, the triangle is
extruded along the ray down into the face (+--sink mm).  All extrusions are unioned with the model (manifold3d), and
the new walls take the frame colour.  From the front the fill sits behind the rim, so the eyes stay open; from the side
the frames read as solid, thicker frames fused to the face.
Optional --thicken mm also extrudes the FRONT of the thin rims outward (deeper frames), off by default.

    python scripts/fuse_glasses.py in.3mf|in.npz out.3mf|out.npz --frame-label 1 [--box x0 x1 y0 y1 z0 z1 ...]
        [--gap 4] [--sink 0.4] [--max-t 1.8]

3MF in -> 3MF out (paint_color, same filament colours; the part is placed on the plate centre like export_paint);
npz in (v, f, l + per-face arrays) -> npz out (new faces: frame label, per-face arrays extended with -1/0).
Reports the fused area per pair of glasses and the gap it closed; check the result with scripts/strength_check.py.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))


def frame_faces(V, F, L, frame_label, boxes, max_t, thick=None, log=print):
    c = V[F].mean(1)
    sel = L == frame_label
    if boxes:
        inb = np.zeros(len(F), bool)
        for x0, x1, y0, y1, z0, z1 in boxes:
            inb |= (c[:, 0] >= x0) & (c[:, 0] <= x1) & (c[:, 1] >= y0) & (c[:, 1] <= y1) & (c[:, 2] >= z0) & (c[:, 2] <= z1)
        sel &= inb
    if max_t and thick is not None:
        sel &= thick < max_t
    log(f"  frame faces: {int(sel.sum()):,}")
    return np.flatnonzero(sel)


def fuse(V, F, L, frame_label, boxes=(), gap=4.0, sink=0.4, max_t=1.8, thick=None, log=print):
    import embreex.rtcore_scene as rtcs
    from embreex.mesh_construction import TriangleMesh
    import manifold3d as mf
    t0 = time.time()
    V = np.asarray(V, np.float64); F = np.asarray(F, np.int64); L = np.asarray(L)
    idx = frame_faces(V, F, L, frame_label, boxes, max_t, thick, log)
    if not len(idx):
        raise SystemExit("no frame faces found (check --frame-label / --box)")
    e1 = V[F[idx, 1]] - V[F[idx, 0]]; e2 = V[F[idx, 2]] - V[F[idx, 0]]
    n = np.cross(e1, e2); area = 0.5 * np.linalg.norm(n, axis=1); n /= (2 * area[:, None] + 1e-12)
    c = V[F[idx]].mean(1)
    scene = rtcs.EmbreeScene()
    TriangleMesh(scene, V[F].astype(np.float32))
    org = (c + n * 1e-3).astype(np.float32)
    res = scene.run(org, n.astype(np.float32), output=1)
    hit = res["geomID"] >= 0
    dist = res["tfar"].astype(np.float64)
    prim = res["primID"]
    ok = hit & (dist <= gap)
    hf = prim[ok]
    # the hit must be the skin/head (not the frame itself), seen from outside (its normal faces back at the ray)
    hn = np.cross(V[F[hf, 1]] - V[F[hf, 0]], V[F[hf, 2]] - V[F[hf, 0]])
    facing = (hn * n[ok]).sum(1) < 0
    notframe = L[hf] != frame_label
    good = np.flatnonzero(ok)[facing & notframe]
    log(f"  rear frame faces with the face within {gap} mm behind them: {len(good):,} "
        f"({area[good].sum():.1f} mm2); gap median {np.median(dist[good]) if len(good) else 0:.2f} mm, "
        f"max {dist[good].max() if len(good) else 0:.2f} mm")
    if not len(good):
        return V, F, L, np.zeros(len(F), bool), {}
    # prisms: the frame triangle (pulled 0.05 mm into the frame) extruded along n by dist + sink
    tri = V[F[idx[good]]]                                     # (k, 3, 3)
    d = n[good][:, None, :]
    top = tri - d * 0.05
    bot = tri + d * (dist[good] + sink)[:, None, None]
    k = len(good)
    PV = np.concatenate([top, bot], 1).reshape(-1, 3)        # 6 verts per prism
    base = (np.arange(k) * 6)[:, None]
    # orientation: top triangle faces -n (outward of the prism) if the frame triangle normal is n -> flip top
    pf = np.array([[0, 2, 1], [3, 4, 5], [0, 1, 4], [0, 4, 3], [1, 2, 5], [1, 5, 4], [2, 0, 3], [2, 3, 5]])
    PF = (pf[None] + base[:, :, None]).reshape(-1, 3)
    # build manifolds in chunks (each prism is closed; union them all with the model)
    log(f"  {k:,} prisms; boolean union ...")
    # face_id given explicitly so every output face maps back to its source triangle.  (original_id() of a Manifold
    # built from a Mesh is -1, and as_original() renumbers faces on a big mesh - both scrambled the colours.)
    model = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32),
                                face_id=np.arange(len(F), dtype=np.uint32)))
    if model.status() != mf.Error.NoError:
        raise SystemExit(f"input is not a valid manifold: {model.status()}")
    pris = []
    for s in range(0, k, 4000):
        sl = slice(s * 6, min(k, s + 4000) * 6)
        pv = PV[sl]; m = (min(k, s + 4000) - s)
        pfc = (pf[None] + (np.arange(m) * 6)[:, None, None]).reshape(-1, 3)
        parts = [mf.Manifold(mf.Mesh(vert_properties=pv[i * 6:(i + 1) * 6].astype(np.float32),
                                     tri_verts=pf.astype(np.uint32))) for i in range(m)]
        parts = [p for p in parts if p.status() == mf.Error.NoError and p.volume() > 1e-9]
        if parts:
            pris.append(mf.Manifold.batch_boolean(parts, mf.OpType.Add))
    fill = mf.Manifold.batch_boolean(pris, mf.OpType.Add).as_original()
    out = model + fill
    mg = out.to_mesh()
    V2 = np.asarray(mg.vert_properties)[:, :3].astype(np.float64)
    F2 = np.asarray(mg.tri_verts).astype(np.int64)
    # colours: triangles that came from the model keep their face's label (run original id + face id), new = frame
    run_idx = np.asarray(mg.run_index); run_oid = np.asarray(mg.run_original_id); fid = np.asarray(mg.face_id)
    tri_run = np.searchsorted(run_idx[1:], np.arange(len(F2)) * 3, side="right")
    from_model = run_oid[tri_run] != fill.original_id()
    L2 = np.full(len(F2), frame_label, dtype=L.dtype)
    src = np.full(len(F2), -1, np.int64)
    src[from_model] = fid[from_model]
    L2[from_model] = L[fid[from_model]]
    added = ~from_model
    a2 = 0.5 * np.linalg.norm(np.cross(V2[F2[:, 1]] - V2[F2[:, 0]], V2[F2[:, 2]] - V2[F2[:, 0]]), axis=1)
    log(f"  union: {len(F):,} -> {len(F2):,} faces, {int(added.sum()):,} new faces ({a2[added].sum():.1f} mm2 of new "
        f"frame-coloured surface), volume {model.volume():.0f} -> {out.volume():.0f} mm3, genus {out.genus()}, "
        f"{time.time() - t0:.0f} s")
    return V2, F2, L2, src, {"fused_mm2": float(area[good].sum()), "gap_median": float(np.median(dist[good])),
                              "gap_max": float(dist[good].max()), "added_faces": int(added.sum())}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", type=Path); ap.add_argument("dst", type=Path)
    ap.add_argument("--frame-label", type=int, required=True, help="0-based paint slot / label of the frames")
    ap.add_argument("--box", type=float, nargs=6, action="append", default=[])
    ap.add_argument("--gap", type=float, default=4.0); ap.add_argument("--sink", type=float, default=0.4)
    ap.add_argument("--max-t", type=float, default=1.8, help="only frame faces thinner than this (mm); 0 = all")
    ap.add_argument("--thickness", type=Path, help="per-face thickness .npy (strength_check); computed if absent")
    a = ap.parse_args(argv)
    if a.src.suffix.lower() == ".3mf":
        from pipeline import model as M
        m = M.load(a.src)
        V, F, L, hexes = m.V.astype(np.float64), m.F.astype(np.int64), m.L.astype(np.int64), m.hexes
        z = None
    else:
        z = dict(np.load(a.src)); V, F, L = z["v"].astype(np.float64), z["f"].astype(np.int64), np.asarray(z["l"]).astype(np.int64)
    thick = None
    if a.max_t:
        if a.thickness and a.thickness.exists():
            thick = np.load(a.thickness)
        else:
            import strength_check
            thick = strength_check.thickness(V, F, max_t=max(2.0, a.max_t + 0.2))
    V2, F2, L2, src, info = fuse(V, F, L, a.frame_label, a.box, a.gap, a.sink, a.max_t, thick)
    if a.dst.suffix.lower() == ".3mf":
        import mesh3mf
        Vp = V2.copy(); Vp[:, :2] += np.array([135.0, 135.0]) - (Vp[:, :2].min(0) + Vp[:, :2].max(0)) / 2
        Vp[:, 2] -= Vp[:, 2].min()
        codes = [mesh3mf.PAINT_CODES[s] if s > 0 else "" for s in L2.tolist()]
        mesh3mf.write_bambu_project(a.dst, [(Vp, F2, codes)], hexes, name=a.dst.stem)
    else:
        nf = len(F)
        out = {"v": V2.astype(np.float32), "f": F2.astype(np.int32), "l": L2.astype(np.int16)}
        for k, v in (z or {}).items():
            if k in ("v", "f", "l") or not hasattr(v, "__len__") or len(v) != nf:
                continue
            arr = np.zeros(len(F2), dtype=v.dtype) if v.dtype == bool else np.full(len(F2), -1, dtype=v.dtype)
            keep = src >= 0
            arr[keep] = v[src[keep]]
            out[k] = arr
        np.savez(a.dst, **out)
    print(f"wrote {a.dst}: {info}")


if __name__ == "__main__":
    sys.exit(main())
