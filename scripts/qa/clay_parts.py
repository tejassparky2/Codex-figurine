"""clay_parts.py: split a mesh into CREASE-BOUNDED sculpted parts (the clay decides every edge), and measure how good
per-part colouring could ever be with these parts (Fable kill test #1, docs/PERFECT_COLOUR_ROADMAP.md).

Method (numpy / scipy only, vectorised, one pass over the edges):
  1 crease edges: dihedral of lightly smoothed face normals > --crease-deg (concave edges count x --concave-gain:
    colour boundaries sit in grooves more often than on ridges);
  2 the crease faces are dilated by --close-mm along the surface, so a crease with a gap < 2 x close-mm still
    separates; the connected pieces of what is left are the part CORES;
  3 the cores grow back over the crease band (multi-source Dijkstra, crossing a crease edge costs x5), so the part
    boundaries land ON the crease lines;
  4 parts below --min-part-mm2 merge into the neighbour they share the longest WEAK border with (repeated).

usage:
  python scripts/qa/clay_parts.py MESH.npz OUT.npz [--crease-deg 25 --close-mm 0.15 --min-part-mm2 0.5]
         [--ceiling TRUTH.npz] [--json REPORT.json]
MESH.npz: v (mm), f; optional l, frgb (per-face texture), ignore (bool per face: no truth).
OUT.npz: part (int32 per face), part_area, part_rgb (mean frgb, zeros without one), nbr (k,2 part pairs), nbr_len (mm).
--ceiling TRUTH.npz (same faces, key l; another mesh of the same surface is matched by nearest centroid): every part
  takes its majority TRUE label -> area accuracy = the best any per-part colouring can reach.  Also, for the owner's
  region/edge goal: the share of the TRUE colour-boundary length that lies within 0.15 mm of a part boundary, with
  p50 / p95 distances (mm).  The trivial ceiling rises with the part count, so the count and sizes are printed too.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT))
from qa_az.core import Part, components  # noqa: E402


def load_part(path):
    z = np.load(path, allow_pickle=False)
    k = {x.lower(): x for x in z.files}
    F = z[k["f"]]
    L = z[k["l"]] if "l" in k else np.zeros(len(F), np.int64)
    extra = {x: z[x] for x in z.files if x.lower() not in ("v", "f", "l") and z[x].shape[:1] == (len(F),)}
    return Part(z[k["v"]], F, L, None, extra, Path(path).stem)


def smoothed_normals(P, it=1):
    E = P.edges(); fa, fb = E["fa"], E["fb"]
    n = P.normal * P.area[:, None]
    for _ in range(it):
        m = n.copy()
        np.add.at(m, fa, n[fb]); np.add.at(m, fb, n[fa])
        n = m
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-15)[:, None]


def edge_strength(P, smooth_it=1, concave_gain=1.5):
    """per manifold edge: crease strength in degrees (dihedral of smoothed normals, concave x gain), edge length."""
    E = P.edges(); fa, fb = E["fa"], E["fb"]
    sn = smoothed_normals(P, smooth_it)
    ang = np.degrees(np.arccos(np.clip((sn[fa] * sn[fb]).sum(1), -1, 1)))
    concave = ((P.cent[fb] - P.cent[fa]) * sn[fa]).sum(1) > 0
    el = np.linalg.norm(P.V[E["e"][:, 0]] - P.V[E["e"][:, 1]], axis=1)
    return ang * np.where(concave, concave_gain, 1.0), el


def face_graph(P, w):
    E = P.edges(); fa, fb = E["fa"], E["fb"]; n = len(P.F)
    return sparse.coo_matrix((np.r_[w, w], (np.r_[fa, fb], np.r_[fb, fa])), shape=(n, n)).tocsr()


def merge_small(part, P, strength, el, crease_deg, min_mm2, rounds=12):
    E = P.edges(); fa, fb = E["fa"], E["fb"]
    weak = el * np.clip(1.0 - strength / (2.0 * crease_deg), 0.05, 1.0)
    for _ in range(rounds):
        npart = int(part.max()) + 1
        area = np.bincount(part, P.area, npart)
        small = area < min_mm2
        if not small.any():
            break
        pa, pb = part[fa], part[fb]
        d = pa != pb
        r = np.r_[pa[d], pb[d]]; c = np.r_[pb[d], pa[d]]; s = np.r_[weak[d], weak[d]]
        k = small[r]
        if not k.any():
            break
        M = sparse.coo_matrix((s[k], (r[k], c[k])), shape=(npart, npart)).tocsr()   # sums duplicates
        M.sum_duplicates()
        rows = np.repeat(np.arange(npart), np.diff(M.indptr))
        o = np.lexsort((-M.data, rows))
        first = o[np.r_[True, rows[o][1:] != rows[o][:-1]]] if len(o) else o
        src, dst = rows[first], M.indices[first]
        # every small part has ONE link.  small -> big always applies; small -> small only from the higher id (breaks
        # cycles), so a merged group never holds two big parts and two big parts never join through a small one.
        use = ~small[dst] | (src > dst)
        src, dst = src[use], dst[use]
        _, lab = connected_components(sparse.coo_matrix((np.ones(len(src)), (src, dst)), shape=(npart, npart)),
                                      directed=False)
        part = np.unique(lab[part], return_inverse=True)[1].astype(np.int32)
    return part


def clay_parts(P, crease_deg=25.0, close_mm=0.15, min_mm2=0.5, concave_gain=1.5, smooth_it=1, log=print):
    t0 = time.time()
    E = P.edges(); fa, fb = E["fa"], E["fb"]; n = len(P.F)
    strength, el = edge_strength(P, smooth_it, concave_gain)
    hit = strength > crease_deg
    cf = np.zeros(n, bool); cf[fa[hit]] = True; cf[fb[hit]] = True
    dc = np.linalg.norm(P.cent[fa] - P.cent[fb], axis=1) + 1e-9
    if close_mm > 0 and cf.any():
        d = dijkstra(face_graph(P, dc), directed=False, indices=np.flatnonzero(cf), limit=close_mm, min_only=True)
        band = d <= close_mm
    else:
        band = cf.copy()
    core = ~band
    keep = core[fa] & core[fb] & ~hit
    _, comp = components(n, fa[keep], fb[keep])
    part = np.full(n, -1, np.int64)
    if core.any():
        src_idx = np.flatnonzero(core)
        _, _, src = dijkstra(face_graph(P, dc * np.where(hit, 5.0, 1.0)), directed=False, indices=src_idx,
                             min_only=True, return_predecessors=True)
        ok = src >= 0
        part[ok] = comp[src[ok]]
    left = part < 0
    if left.any():                                   # faces no core reaches: their own pieces
        k2 = left[fa] & left[fb] & ~hit
        _, c2 = components(n, fa[k2], fb[k2])
        part[left] = c2[left] + part.max() + 1
    part = np.unique(part, return_inverse=True)[1].astype(np.int32)
    n0 = int(part.max()) + 1
    part = merge_small(part, P, strength, el, crease_deg, min_mm2)
    log(f"  clay_parts: {n} faces, crease edges {hit.mean():.3f}, band faces {band.mean():.3f}, "
        f"{n0} raw -> {int(part.max()) + 1} parts, {time.time() - t0:.1f} s")
    return part, strength, el


def parts_table(P, part):
    E = P.edges(); fa, fb = E["fa"], E["fb"]
    npart = int(part.max()) + 1
    area = np.bincount(part, P.area, npart)
    rgb = np.zeros((npart, 3))
    if "frgb" in P.extra:
        fr = P.extra["frgb"].astype(np.float64)
        for k in range(3):
            rgb[:, k] = np.bincount(part, fr[:, k] * P.area, npart) / np.maximum(area, 1e-12)
    el = np.linalg.norm(P.V[E["e"][:, 0]] - P.V[E["e"][:, 1]], axis=1)
    pa, pb = part[fa], part[fb]
    d = pa != pb
    lo = np.minimum(pa[d], pb[d]).astype(np.int64); hi = np.maximum(pa[d], pb[d]).astype(np.int64)
    key, inv = np.unique(lo * npart + hi, return_inverse=True)
    return area, rgb.astype(np.float32), np.stack([key // npart, key % npart], 1).astype(np.int32), \
        np.bincount(inv, el[d], len(key)).astype(np.float32)


def truth_labels(P, truth_path):
    t = np.load(truth_path, allow_pickle=False)
    k = {x.lower(): x for x in t.files}
    Lt = t[k["l"]].astype(np.int64)
    ign = t["ignore"].astype(bool) if "ignore" in t.files else np.zeros(len(Lt), bool)
    if len(Lt) == len(P.F):
        return Lt, ign
    Vt = t[k["v"]].astype(np.float64); Ft = t[k["f"]].astype(np.int64)
    d, j = cKDTree(Vt[Ft].mean(1)).query(P.cent, workers=-1)
    return Lt[j], ign[j] | (d > 0.3)


def ceiling(P, part, Lt, ignore=None, tol=0.15):
    """majority TRUE label per part -> area accuracy; + how much of the true colour-boundary length is on a part edge."""
    ok = np.ones(len(part), bool) if ignore is None else ~ignore
    npart = int(part.max()) + 1; K = int(Lt.max()) + 1
    M = sparse.coo_matrix((P.area[ok], (part[ok], Lt[ok])), shape=(npart, K)).tocsr()
    M.sum_duplicates()
    best = np.asarray(M.max(axis=1).todense()).ravel()
    maj = np.asarray(M.argmax(axis=1)).ravel()
    tot = P.area[ok].sum()
    per = {}
    pred = maj[part]
    for k in range(K):
        m = ok & (Lt == k)
        if m.any():
            per[int(k)] = float(P.area[m & (pred == k)].sum() / P.area[m].sum())
    area = np.bincount(part, P.area, npart)
    E = P.edges(); fa, fb = E["fa"], E["fb"]
    el = np.linalg.norm(P.V[E["e"][:, 0]] - P.V[E["e"][:, 1]], axis=1)
    mid = (P.V[E["e"][:, 0]] + P.V[E["e"][:, 1]]) / 2
    tb = (Lt[fa] != Lt[fb]) & ok[fa] & ok[fb]
    pbnd = part[fa] != part[fb]
    out = dict(area_accuracy=float(best.sum() / max(tot, 1e-12)), per_label_recall=per, parts=npart,
               part_area_median=float(np.median(area)), parts_ge_1mm2=int((area >= 1.0).sum()),
               wrong_mm2=float(tot - best.sum()), surface_mm2=float(tot))
    if tb.any() and pbnd.any():
        d = cKDTree(mid[pbnd]).query(mid[tb], workers=-1)[0]
        w = el[tb]
        o = np.argsort(d); cw = np.cumsum(w[o]) / w.sum()
        out.update(edge_on_part_share=float(w[d <= tol].sum() / w.sum()), edge_exact_share=float(w[pbnd[tb]].sum() / w.sum()),
                   edge_p50_mm=float(d[o][np.searchsorted(cw, 0.5)]), edge_p95_mm=float(d[o][min(np.searchsorted(cw, 0.95), len(d) - 1)]),
                   true_boundary_mm=float(w.sum()), part_boundary_mm=float(el[pbnd].sum()))
    return out, pred


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mesh"); ap.add_argument("out")
    ap.add_argument("--crease-deg", type=float, default=25.0)
    ap.add_argument("--close-mm", type=float, default=0.15, help="crease gaps below 2 x this are closed")
    ap.add_argument("--min-part-mm2", type=float, default=0.5)
    ap.add_argument("--concave-gain", type=float, default=1.5)
    ap.add_argument("--smooth", type=int, default=1, help="normal smoothing passes before the dihedral")
    ap.add_argument("--ceiling", help="TRUTH.npz: per-part majority-label area accuracy (kill test #1)")
    ap.add_argument("--edge-tol", type=float, default=0.15)
    ap.add_argument("--json", help="report file (default OUT with .json)")
    ap.add_argument("--force", action="store_true", help="recompute even when OUT exists")
    a = ap.parse_args(argv)
    out = Path(a.out); rep_path = Path(a.json) if a.json else out.with_suffix(".json")
    t0 = time.time()
    P = load_part(a.mesh)
    if out.exists() and not a.force:
        part = np.load(out)["part"]
        print(f"  {out.name} exists: reused ({int(part.max()) + 1} parts)")
    else:
        part, _, _ = clay_parts(P, a.crease_deg, a.close_mm, a.min_part_mm2, a.concave_gain, a.smooth)
        area, rgb, nbr, nlen = parts_table(P, part)
        out.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(out, part=part, part_area=area.astype(np.float32), part_rgb=rgb, nbr=nbr, nbr_len=nlen)
    rep = dict(mesh=str(a.mesh), faces=int(len(P.F)), parts=int(part.max()) + 1, crease_deg=a.crease_deg,
               close_mm=a.close_mm, min_part_mm2=a.min_part_mm2)
    if a.ceiling:
        Lt, ign = truth_labels(P, a.ceiling)
        if "ignore" in P.extra:
            ign = ign | P.extra["ignore"].astype(bool)
        c, _ = ceiling(P, part, Lt, ign, a.edge_tol)
        rep["ceiling"] = c
        print(f"  CEILING {P.name}: area accuracy {c['area_accuracy']:.4f} with {c['parts']} parts "
              f"(median {c['part_area_median']:.2f} mm2); true edges on a part edge (<= {a.edge_tol} mm) "
              f"{c.get('edge_on_part_share', float('nan')):.3f}, p50 {c.get('edge_p50_mm', float('nan')):.3f} / "
              f"p95 {c.get('edge_p95_mm', float('nan')):.3f} mm")
    rep["runtime_s"] = round(time.time() - t0, 1)
    rep_path.write_text(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
