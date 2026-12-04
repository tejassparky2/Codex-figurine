#!/usr/bin/env python3
"""F1 glue: call Bambu Studio's own simplify (tools/bambu_simplify/bambu_simplify.exe = the unchanged
QuadricEdgeCollapse.cpp, AGPL-3.0, built separately; see tools/bambu_simplify/README.md).  Python only runs the exe.

    python scripts/f1/bambu_simplify.py model.3mf|mesh.npz --levels          # faces per GUI detail level
    from f1.bambu_simplify import simplify, LEVELS
    V2, F2, info = simplify(V, F, max_error=LEVELS[0])                          # error mode = the GUI detail level

LEVELS = Bambu Studio GLGizmoSimplify.cpp on_dialog_detail_changed(): detail level 0..4 -> max_error
1e-3 / 1e-2 / 0.1 / 0.5 / 1.0 (default 2).  max_error is a quadric error (sum of squared distances to the planes
around a vertex, mm^2) on the model AS PLACED in the slicer (print size), so scale the mesh to print size first.
The GUI suggests simplifying an object with one volume and >= 1,000,000 triangles (triangles_to_suggest_simplify).
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EXE = HERE.parents[1] / "tools" / "bambu_simplify" / "bambu_simplify.exe"
LEVELS = {0: 1e-3, 1: 1e-2, 2: 0.1, 3: 0.5, 4: 1.0}
SUGGEST_AT = 1_000_000


def simplify(V, F, max_error=None, count=None):
    V = np.ascontiguousarray(V, np.float32); F = np.ascontiguousarray(F, np.int32)
    with tempfile.TemporaryDirectory() as td:
        i, o = Path(td) / "in.bin", Path(td) / "out.bin"
        with open(i, "wb") as fh:
            np.array([len(V), len(F)], np.uint32).tofile(fh); V.tofile(fh); F.tofile(fh)
        args = [str(EXE), str(i), str(o)] + (["--max-error", repr(float(max_error))] if max_error is not None
                                             else ["--count", str(int(count))])
        r = subprocess.run(args, capture_output=True, text=True, check=True)
        info = json.loads(r.stdout.strip().splitlines()[-1])
        raw = np.fromfile(o, np.uint8)
        nv, nf = np.frombuffer(raw[:8].tobytes(), np.uint32)
        V2 = np.frombuffer(raw[8:8 + 12 * nv].tobytes(), np.float32).reshape(-1, 3).astype(float)
        F2 = np.frombuffer(raw[8 + 12 * nv:8 + 12 * nv + 12 * nf].tobytes(), np.int32).reshape(-1, 3).astype(np.int64)
    return V2, F2, info


def _load(path):
    p = Path(path)
    if p.suffix == ".npz":
        z = np.load(p)
        return [("npz", np.asarray(z["v"], float), np.asarray(z["f"], np.int64))]
    sys.path.insert(0, str(HERE.parent))
    import mesh3mf
    out = []
    for m in mesh3mf.read_3mf(str(p)).meshes:
        out.append((getattr(m, "object_id", "?"), np.asarray(m.vertices, float), np.asarray(m.triangles, np.int64)))
    return out


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[2] != "--levels":
        raise SystemExit(__doc__)
    for name, V, F in _load(sys.argv[1]):
        row = {"object": name, "faces": int(len(F)), "suggest_simplify": len(F) >= SUGGEST_AT}
        for lv, e in LEVELS.items():
            _, F2, info = simplify(V, F, max_error=e)
            row[f"level{lv}_maxerr{e:g}"] = {"faces": int(len(F2)), "s": info["seconds"]}
        print(json.dumps(row))
