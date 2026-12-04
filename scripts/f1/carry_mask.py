#!/usr/bin/env python3
"""F1 glue: carry a per-face bool mask (default `protect`: the designed eyes / mouth that autocheck never flags) from
source part npz files onto rebuilt part npz files of the same parts and frame, by closest source face.
    python scripts/f1/carry_mask.py target_parts_dir source_parts_dir [--key protect]"""
import argparse, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import uvsample
ap = argparse.ArgumentParser(); ap.add_argument("target"); ap.add_argument("source"); ap.add_argument("--key", default="protect")
a = ap.parse_args()
for t in sorted(Path(a.target).glob("*.npz")):
    s = Path(a.source) / t.name
    if not s.exists():
        print(f"{t.name}: no source part"); continue
    zs = np.load(s)
    if a.key not in zs.files:
        print(f"{t.name}: source has no {a.key}"); continue
    src = {"v": np.asarray(zs["v"], float), "f": np.asarray(zs["f"], np.int64)}
    z = dict(np.load(t))
    V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
    T = V[F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]
    fid, _, d = uvsample.project(src, T.mean(1), k=8, normals=n)
    m = np.asarray(zs[a.key], bool)[fid] & (d < 0.3)
    if "cap" in z:
        m &= ~np.asarray(z["cap"], bool)
    z[a.key] = m
    np.savez(t, **z)
    print(f"{t.name}: {a.key} {int(m.sum()):,} of {len(F):,} faces (source {int(np.asarray(zs[a.key]).sum()):,})")
