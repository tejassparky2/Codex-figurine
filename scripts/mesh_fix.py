#!/usr/bin/env python3
"""Close pinholes and fix winding on a welded working mesh (.npz).  No model numbers.

    python scripts/mesh_fix.py in.npz out.npz [--no-close] [--no-orient] [--decimals 5]

The ONE shared version of the per-job `repair.py` (22 copies, 5 diverged) and `orient.py`
(19 copies) under projects/.  `prep_glb.py` (18 copies) is `scripts/intake.py`, which writes
the welded, Z-up, mm `mesh.npz` this tool reads.  The job copies are frozen history: do not
copy them into a new job.

  in.npz   v, f and any per-vertex arrays (c, rgb ...).  Per-face arrays are dropped when
           faces are added or removed (said in the output), so run this BEFORE colouring.
  out.npz  the same arrays; unused vertices removed.

Steps (all in meshops.py): weld -> close_pinholes (cut non-manifold faces, fan-fill boundary
loops, widen and retry) -> orient_outward (consistent winding per body, positive volume).
Exit 1 when the result still has open or non-manifold edges.  Many Tripo GLBs are already
closed after the weld (memory: glb-often-printable-skip-convert); then nothing changes.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import meshops  # noqa: E402


def fix(V, F, vertex_arrays=None, close=True, orient=True, decimals=5, log=print):
    """-> (V, F, vertex_arrays, report).  Shared entry point for other tools."""
    vertex_arrays = dict(vertex_arrays or {})
    names = list(vertex_arrays)
    V, F, _, attrs = meshops.weld(np.asarray(V, np.float64), np.asarray(F, np.int64), decimals,
                                  attrs=[vertex_arrays[k] for k in names])
    F, degen = meshops.drop_degenerate(F)
    rep = {"degenerate_dropped": degen, "start": meshops.topology(F, len(V))}
    if close and (rep["start"]["open_edges"] or rep["start"]["non_manifold_edges"]):
        F, rep["close"] = meshops.close_pinholes(V, F, log=log)
    if orient:
        F, rep["orient"] = meshops.orient_outward(V, F)
    used = np.unique(F)
    remap = -np.ones(len(V), np.int64)
    remap[used] = np.arange(len(used))
    V, F = V[used], remap[F]
    rep["end"] = meshops.topology(F, len(V))
    rep["faces"] = int(len(F))
    return V, F, {k: a[used] for k, a in zip(names, attrs)}, rep


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--no-close", action="store_true")
    ap.add_argument("--no-orient", action="store_true")
    ap.add_argument("--decimals", type=int, default=5, help="weld tolerance, 10^-N of the mesh unit (default 5)")
    a = ap.parse_args(argv)
    with np.load(a.src) as zf:
        z = {k: zf[k] for k in zf.files}
    V, F = z["v"], z["f"]
    per_v = {k: z[k] for k in z if k not in ("v", "f") and len(z[k]) == len(V) and len(V) != len(F)}
    other = [k for k in z if k not in ("v", "f") and k not in per_v]
    V2, F2, arrs, rep = fix(V, F, per_v, close=not a.no_close, orient=not a.no_orient, decimals=a.decimals)
    out = {"v": V2, "f": F2, **arrs}
    same_faces = len(F2) == len(F) and "close" not in rep and rep["degenerate_dropped"] == 0
    for k in other:
        if same_faces and len(z[k]) == len(F):
            out[k] = z[k]
        else:
            print(f"  dropped array '{k}' (not per-vertex, or the faces changed)")
    np.savez_compressed(a.dst, **out)
    print(json.dumps(rep, indent=1))
    ok = rep["end"]["open_edges"] == 0 and rep["end"]["non_manifold_edges"] == 0
    print(f"{'OK' if ok else 'FAIL'}: {rep['faces']} faces, {rep['end']} -> {a.dst}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
