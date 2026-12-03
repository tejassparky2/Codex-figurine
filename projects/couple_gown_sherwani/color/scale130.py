"""Couple gown + sherwani: the owner prints this couple at 130 mm (2026-12-03); it was modelled and coloured at 150.
Scales every parts/*.npz by 130/150 about the origin (soles stay on z = 0, the two parts keep their relative place),
every other key unchanged.  in: parts/*.npz -> out: parts130/*.npz
"""
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
S = 130.0 / 150.0
src = H / (sys.argv[1] if len(sys.argv) > 1 else "parts")
out = H / (sys.argv[2] if len(sys.argv) > 2 else "parts130"); out.mkdir(exist_ok=True)
for p in sorted(src.glob("*.npz")):
    z = dict(np.load(p))
    z["v"] = np.asarray(z["v"], float) * S
    np.savez(out / p.name, **z)
    v = z["v"]
    print(f"{p.name}: {len(z['f']):,} faces, W x D x H {np.ptp(v[:, 0]):.1f} x {np.ptp(v[:, 1]):.1f} x {np.ptp(v[:, 2]):.1f} mm,"
          f" z {v[:, 2].min():.2f}..{v[:, 2].max():.2f}")
