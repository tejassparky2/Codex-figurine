#!/usr/bin/env python3
"""F1 step 1: Tripo GLB -> a lighter printable mesh with an exact-UV per-face texture colour, BEFORE painting.

    python scripts/f1/decimate.py model.glb out.npz --faces 1500000 [--height 150] [--samples 4] [--peg-gap 1.0]
    python scripts/f1/decimate.py model.glb out.npz --max-error 4e-4      # ADAPTIVE: error-bounded, like Orca

--max-error E (mm^2): error-bounded quadric collapse (pyfqmr lossless mode = Fast Quadric Mesh Simplification): every
edge whose quadric error (sum of squared distances to the planes of the faces around it, unit normals, unweighted)
is below E is collapsed; nothing else.  That is the same error measure and stop rule as Orca / PrusaSlicer
QuadricEdgeCollapse.cpp (`if (e.value >= maximal_error) break;`), whose "Detail level" slider sets max_error
1e-3 / 1e-2 / 0.1 / 0.5 / 1.0 (Extra high .. Extra low, GLGizmoSimplify.cpp) on the PRINT-size model.  Triangles
stay dense where the surface curves and go sparse on flat cloth.  E ~ d^2 for a deviation d mm.
--hausdorff: also measure the two-sided distance to the original surface (vertex samples, f1/uvsample.project).
--regions JSON: {"name": [x0,x1,y0,y1,z0,z1], ...} boxes for median-edge statistics (face vs gown).

1. GLB -> print frame (Z up, front -Y, mm, standing on z = 0: the same frame as scripts/intake.py / mesh.npz).
2. weld by position; bodies; the big body is quadric-decimated (pymeshlab, topology and normals kept; the same
   settings as the couple prep.py: optimal placement, quality 0.4) to --faces.  Small loose shells (earrings etc.)
   stay full resolution.
3. loose shells closer than --peg-gap mm to the main body are joined by a 0.6 mm peg + manifold union (couple
   prep.py: the bride's earrings hung 0.27-0.5 mm off the lobes); farther shells are reported.
4. per-face colour = mean of --samples texture samples per face, each projected onto the ORIGINAL surface and
   sampled by exact UV (f1/uvsample.py).
out.npz: v, f, rgb (per face, uint8) = the printable.npz format of the job colour chains.  out.json: numbers + times.
"""
from __future__ import annotations

import argparse
import gc
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[1])); sys.path.insert(0, str(HERE))
import meshops  # noqa: E402
from pipeline.parts import face_components  # noqa: E402
import uvsample  # noqa: E402


def median_edge(V, F):
    e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]
    return float(np.median(np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)))


def topo(V, F):
    edges, _, cnt = meshops.unique_edges(F, len(V))
    return {"open_edges": int((cnt == 1).sum()), "nonmanifold_edges": int((cnt > 2).sum()),
            "bodies": int(meshops.body_count(F, len(V)))}


def decimate(V, F, target):
    import pymeshlab as ml
    ms = ml.MeshSet()
    ms.add_mesh(ml.Mesh(vertex_matrix=V, face_matrix=F.astype(np.int32)))
    ms.meshing_decimation_quadric_edge_collapse(targetfacenum=int(target), preservetopology=True, preservenormal=True,
                                                optimalplacement=True, qualitythr=0.4)
    m = ms.current_mesh()
    return np.asarray(m.vertex_matrix(), float), np.asarray(m.face_matrix(), np.int64)


def decimate_error(V, F, eps):
    import pyfqmr
    s = pyfqmr.Simplify()
    s.setMesh(np.asarray(V, np.float64), np.asarray(F, np.int32))
    s.simplify_mesh_lossless(epsilon=float(eps), max_iterations=100, verbose=False)
    v, f, _ = s.getMesh()
    return drop_debris(np.asarray(v, float), np.asarray(f, np.int64))


def drop_debris(v, f):
    # FQMR has no topology guard: where a thin fold pinches it leaves closed debris shells of 4-20 faces
    # (couple, eps 4e-4: six shells, 0.005-0.13 mm2 each).  Keep shells >= 1 mm2; report what was dropped.
    comp = face_components(f, len(v))
    _, area = meshops.face_normals_areas(v, f)
    ca = np.bincount(comp, weights=area)
    keep = ca[comp] >= 1.0
    DEBRIS.append({"shells": int((ca < 1.0).sum()), "faces": int((~keep).sum()), "mm2": round(float(ca[ca < 1.0].sum()), 3)})
    u, inv = np.unique(f[keep], return_inverse=True)
    return v[u], inv.reshape(-1, 3)


DEBRIS = []
BAMBU = []


def decimate_with_texture(glb, target, height, samples):
    """pymeshlab Quadric Edge Collapse WITH TEXTURE on the GLB itself (wedge UVs carried through the collapse).
    -> (V print frame, F, rgb per face from the carried UVs, report)."""
    import pymeshlab as ml
    import glbread
    ms = ml.MeshSet()
    ms.load_new_mesh(str(glb))
    raw = np.asarray(ms.current_mesh().vertex_matrix(), float)
    rot = np.stack([raw[:, 0], -raw[:, 2], raw[:, 1]], 1)
    sc = height / np.ptp(rot[:, 2])
    off = np.array([(rot[:, 0].min() + rot[:, 0].max()) / 2, (rot[:, 1].min() + rot[:, 1].max()) / 2, rot[:, 2].min()]) * sc
    ms.meshing_merge_close_vertices(threshold=ml.PercentageValue(0.0001))
    n0 = ms.current_mesh().face_number()
    ms.meshing_decimation_quadric_edge_collapse_with_texture(targetfacenum=int(target), qualitythr=0.4, extratcoordw=1.0,
                                                             preserveboundary=True, boundaryweight=1.0,
                                                             optimalplacement=True, preservenormal=True)
    m = ms.current_mesh()
    v = np.asarray(m.vertex_matrix(), float); f = np.asarray(m.face_matrix(), np.int64)
    wuv = np.asarray(m.wedge_tex_coord_matrix(), float).reshape(-1, 3, 2)
    V = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1) * sc - off
    g = glbread.GLB(glb)
    W = uvsample.LAYOUTS[samples]
    uv = np.einsum("sk,nkd->nsd", W, wuv).reshape(-1, 2)
    t_img = None
    for mesh_idx, _, _ in g._walk():
        for prim in g.gltf["meshes"][mesh_idx].get("primitives", []):
            t_img, fac = g._material_color(prim.get("material"))
            break
        break
    out = {}
    for name, u in (("v_as_is", uv), ("v_flipped", np.c_[uv[:, 0], 1 - uv[:, 1]])):
        col = glbread._sample(t_img, u, "bilinear")
        out[name] = np.clip(col.reshape(len(f), len(W), 3).mean(1), 0, 255).round().astype(np.uint8)
    return V, f, out, {"faces_in_after_merge": int(n0), "faces_out": int(len(f))}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("glb"); ap.add_argument("out")
    ap.add_argument("--faces", type=int, default=0, help="target faces of the main body (pymeshlab quadric)")
    ap.add_argument("--max-error", type=float, default=0.0, help="error-bounded collapse instead (mm^2, pyfqmr)")
    ap.add_argument("--bambu-level", type=int, choices=[0, 1, 2, 3, 4], help="Bambu Studio's own simplify "
                    "(tools/bambu_simplify, unchanged QuadricEdgeCollapse.cpp) at its GUI detail level")
    ap.add_argument("--print-height", type=float, default=130.0, help="the size the slicer sees (max_error is in "
                    "print mm^2): the mesh is scaled to this height for the collapse and back after")
    ap.add_argument("--with-texture", action="store_true", help="pymeshlab quadric WITH TEXTURE on the GLB (UVs "
                    "carried); colour from the carried UVs, and the closest-point colour error is measured")
    ap.add_argument("--hausdorff", action="store_true")
    ap.add_argument("--regions", help="json {name: box6} for median-edge statistics")
    ap.add_argument("--height", type=float, default=150.0)
    ap.add_argument("--samples", type=int, default=4, choices=sorted(uvsample.LAYOUTS))
    ap.add_argument("--peg-gap", type=float, default=1.0)
    a = ap.parse_args(argv)
    T = {}; t0 = time.time(); t = t0
    src = uvsample.load_glb_uv(a.glb, a.height)
    T["load_glb"] = round(time.time() - t, 1); t = time.time()
    Vw, Fw, _, _ = meshops.weld(src["v"], src["f"], 5)
    Fw = np.asarray(Fw, np.int64)
    src_faces = len(Fw)
    V_orig = Vw                                  # the original surface (Vw is reused for the decimated one below)
    body = face_components(Fw, len(Vw))
    T["weld_bodies"] = round(time.time() - t, 1); t = time.time()
    import manifold3d as m3
    tex_rep = None
    if a.with_texture:
        Vt, Ft, cols, tex_rep = decimate_with_texture(a.glb, a.faces, a.height, a.samples)
        T["decimate"] = round(time.time() - t, 1); t = time.time()
        Vt, Ft2, _, _ = meshops.weld(Vt, Ft, 5)
        Ft2 = np.asarray(Ft2, np.int64)
        tex_rep["topology_after_weld"] = topo(Vt, Ft2)
        rgb_cp, _ = uvsample.sample_faces(src, Vt, Ft2, a.samples)
        from colorspace import srgb_to_lab
        lab_cp = np.asarray(srgb_to_lab(rgb_cp / 255.0))
        best = None
        for k_, c_ in cols.items():
            dE = np.linalg.norm(np.asarray(srgb_to_lab(c_ / 255.0)) - lab_cp, axis=1)
            r_ = {"median": round(float(np.median(dE)), 2), "p95": round(float(np.percentile(dE, 95)), 2),
                  "share_over_10": round(float((dE > 10).mean()), 4)}
            tex_rep["deltaE_carried_vs_closest_point_" + k_] = r_
            if best is None or r_["median"] < best[0]:
                best = (r_["median"], k_)
        tex_rep["uv_convention"] = best[1]
        T["uv_compare"] = round(time.time() - t, 1); t = time.time()
        carried = cols[best[1]]
        Vw, Fw, body = Vt, Ft2, face_components(Ft2, len(Vt))         # bodies of the decimated mesh from here on
        pre_cent = Vt[Ft2].mean(1)
    nb = int(body.max()) + 1
    sizes = np.bincount(body, minlength=nb)
    main_b = int(sizes.argmax())
    mans, rep_b = [], []
    for b in [main_b] + [i for i in range(nb) if i != main_b]:
        u, inv = np.unique(Fw[body == b], return_inverse=True)
        v, f = Vw[u], inv.reshape(-1, 3)
        if a.with_texture:
            pass
        elif b == main_b and a.bambu_level is not None:
            import bambu_simplify as BS
            k = a.print_height / a.height
            v, f, binfo = BS.simplify(v * k, f, max_error=BS.LEVELS[a.bambu_level])
            v = v / k
            v, f = drop_debris(v, f)
            BAMBU.append({"level": a.bambu_level, "max_error_print_mm2": BS.LEVELS[a.bambu_level],
                          "print_height": a.print_height, **binfo})
        elif b == main_b and a.max_error > 0:
            v, f = decimate_error(v, f, a.max_error)
        elif b == main_b and 0 < a.faces < len(f):
            v, f = decimate(v, f, a.faces)
        M = m3.Manifold(m3.Mesh(vert_properties=np.asarray(v, np.float32), tri_verts=np.asarray(f, np.uint32)))
        if M.status() != m3.Error.NoError:
            raise SystemExit(f"body {b}: not manifold after decimation: {M.status()}")
        rep_b.append({"body": b, "faces_in": int(sizes[b]), "faces_out": int(len(f))})
        mans.append(M)
    T["decimate" if not a.with_texture else "bodies"] = round(time.time() - t, 1); t = time.time()
    U = mans[0]
    main_v = np.asarray(U.to_mesh().vert_properties, float)[:, :3]
    from scipy.spatial import cKDTree
    mt = cKDTree(main_v)
    pegs = []
    for M in mans[1:]:
        ev = np.asarray(M.to_mesh().vert_properties, float)[:, :3]
        d, i = mt.query(ev, workers=-1)
        j = int(d.argmin())
        if d[j] > a.peg_gap:
            pegs.append({"gap_mm": round(float(d[j]), 3), "joined": False})
            U = U + M
            continue
        p, q = ev[j], main_v[i[j]]
        u = (q - p) / max(np.linalg.norm(q - p), 1e-6)
        peg = m3.Manifold.batch_hull([m3.Manifold.sphere(0.6, 24).translate(tuple(p - 0.5 * u)),
                                      m3.Manifold.sphere(0.6, 24).translate(tuple(q + 0.5 * u))])
        U = U + M + peg
        pegs.append({"gap_mm": round(float(d[j]), 3), "at": np.round(p, 2).tolist(), "joined": True})
    mesh = U.to_mesh()
    V = np.asarray(mesh.vert_properties, float)[:, :3]
    F = np.asarray(mesh.tri_verts, np.int64)
    T["pegs_union"] = round(time.time() - t, 1); t = time.time()
    tp = topo(V, F)
    rgb, dmax = uvsample.sample_faces(src, V, F, a.samples)
    if a.with_texture:                    # the colour the carried UVs give (pre-union face at the same place)
        from scipy.spatial import cKDTree as _T
        _, jj = _T(pre_cent).query(V[F].mean(1), workers=-1)
        rgb_cp, rgb = rgb, carried[jj]
    T["uv_sample"] = round(time.time() - t, 1); t = time.time()
    extra = {}
    if a.hausdorff:      # original -> new: every 4th original vertex; new -> original: every new vertex
        new = {"v": V, "f": F}
        _, _, d1 = uvsample.project(new, V_orig[::4], k=8)
        _, _, d2 = uvsample.project(src, V, k=8)
        extra["hausdorff_mm"] = {"orig_to_new_p99": round(float(np.percentile(d1, 99)), 4),
                                 "orig_to_new_max": round(float(d1.max()), 4),
                                 "new_to_orig_p99": round(float(np.percentile(d2, 99)), 4),
                                 "new_to_orig_max": round(float(d2.max()), 4),
                                 "two_sided_max": round(float(max(d1.max(), d2.max())), 4),
                                 "mean": round(float(0.5 * (d1.mean() + d2.mean())), 5)}
        T["hausdorff"] = round(time.time() - t, 1); t = time.time()
    if a.regions:
        c = V[F].mean(1)
        el = np.linalg.norm(V[F] - np.roll(V[F], 1, axis=1), axis=2).mean(1)
        extra["regions"] = {}
        for name, b in json.loads(Path(a.regions).read_text()).items():
            m = ((c[:, 0] > b[0]) & (c[:, 0] < b[1]) & (c[:, 1] > b[2]) & (c[:, 1] < b[3]) & (c[:, 2] > b[4])
                 & (c[:, 2] < b[5]))
            extra["regions"][name] = {"faces": int(m.sum()), "median_edge_mm": round(float(np.median(el[m])), 4)
                                      if m.any() else None}
    T["total"] = round(time.time() - t0, 1)
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    np.savez(out, v=V, f=F.astype(np.int32), rgb=rgb, **({"rgb_closest": rgb_cp} if a.with_texture else {}))
    _, area = meshops.face_normals_areas(V, F)
    rep = {"glb": str(a.glb), "source_faces": src_faces, "faces": int(len(F)), "vertices": int(len(V)),
           "median_edge_mm": round(median_edge(V, F), 4), "area_mm2": round(float(area.sum()), 1),
           "size_mm": np.round(np.ptp(V, 0), 2).tolist(), **tp, "bodies_in": rep_b, "pegs": pegs,
           "uv_projection_mm": {"median": round(float(np.median(dmax)), 4), "p99": round(float(np.percentile(dmax, 99)), 4),
                                "max": round(float(dmax.max()), 4)},
           "nozzle_bead_target_faces": int(len(F) * (median_edge(V, F) / 0.4) ** 2),
           "mode": (f"bambu level {a.bambu_level}" if a.bambu_level is not None else f"max_error {a.max_error}"
                    if a.max_error > 0 else f"faces {a.faces}"), **extra,
           "debris_dropped": DEBRIS, "with_texture": tex_rep, "bambu": BAMBU,
           "seconds": T}
    Path(str(out) + ".json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))
    del src; gc.collect()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
