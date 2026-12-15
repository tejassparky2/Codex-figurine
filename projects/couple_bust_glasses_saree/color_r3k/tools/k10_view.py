"""k10_view.py GROOM.npz BRIDE.npz OUT.jpg CX CY CZ HALF: the assembled couple at yaw 0/30/60/90 (lit), with a 1 mm tick frame."""
import sys
from pathlib import Path
import numpy as np
J = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(J / "color_r1" / "tools"))
import rv  # noqa: E402
g, z = np.load(sys.argv[1]), np.load(sys.argv[2]); lb = z["l"].astype(np.int64).copy(); lb[z["brush_gold"].astype(bool)] = 6; lg = g["l"].astype(np.int64).copy()
if "brush_gold" in g.files: lg[g["brush_gold"].astype(bool)] = 6
k = rv.Look(np.vstack([g["v"], z["v"]]).astype(np.float32), np.vstack([g["f"].astype(np.int64), z["f"].astype(np.int64) + len(g["v"])]), np.concatenate([lg, lb]))
c = np.array([float(v) for v in sys.argv[4:7]]); h = float(sys.argv[7])
rv.grid([rv.label(k.shot(c, h, y, e, 560, mode="lit")[0].convert("RGB"), f"yaw {y:+d} el {e:+d}") for y, e in ((0, 0), (30, 0), (60, 0), (90, 0), (30, 20), (60, 20), (30, -20), (60, -20))], 4).save(sys.argv[3], quality=90)
