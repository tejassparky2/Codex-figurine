#!/usr/bin/env python3
"""F1: scale part npz files about the origin (soles stay on z = 0, parts keep their relative place); other keys kept.
fig.py export does not scale (RULES 9.12): a model coloured at 150 mm and delivered at 130 mm is scaled here.

    python scripts/f1/scale_parts.py in_dir out_dir --from 150 --to 130
"""
import argparse
from pathlib import Path

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--from", dest="h0", type=float, required=True); ap.add_argument("--to", dest="h1", type=float, required=True)
a = ap.parse_args()
S = a.h1 / a.h0
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
for p in sorted(Path(a.src).glob("*.npz")):
    z = dict(np.load(p))
    z["v"] = np.asarray(z["v"], float) * S
    np.savez(out / p.name, **z)
    v = z["v"]
    print(f"{p.name}: {len(z['f']):,} faces, {np.ptp(v[:, 0]):.2f} x {np.ptp(v[:, 1]):.2f} x {np.ptp(v[:, 2]):.2f} mm, "
          f"z {v[:, 2].min():.3f}..{v[:, 2].max():.3f}")
