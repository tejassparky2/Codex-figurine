#!/usr/bin/env python3
"""F1: (re)sample the per-face texture colour of an existing decimated npz by exact UV (f1/uvsample.py).
    python scripts/f1/resample_rgb.py model.glb mesh.npz [--samples 4]      (rewrites mesh.npz `rgb` in place)"""
import argparse, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import uvsample
ap = argparse.ArgumentParser(); ap.add_argument("glb"); ap.add_argument("npz"); ap.add_argument("--samples", type=int, default=4)
a = ap.parse_args()
t = time.time()
src = uvsample.load_glb_uv(a.glb)
z = dict(np.load(a.npz))
z["rgb"], d = uvsample.sample_faces(src, np.asarray(z["v"], float), np.asarray(z["f"], np.int64), a.samples)
np.savez(a.npz, **z)
print(f"{a.npz}: {len(z['f']):,} faces resampled in {time.time() - t:.1f} s, mean rgb {z['rgb'].mean(0).round(1)}, "
      f"projection p99 {np.percentile(d, 99):.4f} mm")
