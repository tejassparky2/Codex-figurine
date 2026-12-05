"""Bride + groom as ONE npz on one plate (owner 2026-12-05: pause and swap before split).
Groom moved along +X (GAP mm between bounding boxes) and along Y so both have the same lowest point at the print tilt
(both stand on the plate); upright soles stay at z=0 so tilt_project's base enforcer finds both.
usage: one_plate_npz.py SRC_DIR OUT.npz [--tilt -45] [--gap 8]"""
import argparse, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--tilt", type=float, default=-45.0); ap.add_argument("--gap", type=float, default=8.0)
a = ap.parse_args()
B, G = np.load(f"{a.src}/bride.npz"), np.load(f"{a.src}/groom.npz")
s, c = np.sin(np.radians(a.tilt)), np.cos(np.radians(a.tilt))
tz = lambda V: V[:, 1] * s + V[:, 2] * c                      # pause_plan.tilt's z before the shift
vb, vg = np.asarray(B["v"], float), np.asarray(G["v"], float).copy()
dx = vb[:, 0].max() + a.gap - vg[:, 0].min()
dy = (tz(vb).min() - tz(vg).min()) / s                        # move along Y only: upright z unchanged
vg[:, 0] += dx; vg[:, 1] += dy
print(f"groom moved dx {dx:.2f} dy {dy:.2f} mm; tilted lowest bride {tz(vb).min():.3f} groom {tz(vg).min():.3f}; "
      f"upright z min bride {vb[:,2].min():.3f} groom {vg[:,2].min():.3f}")
out = {"v": np.vstack([vb, vg]), "f": np.vstack([B["f"].astype(np.int64), G["f"].astype(np.int64) + len(vb)]),
       "l": np.concatenate([B["l"], G["l"]]).astype(np.int16)}
for k in ("cap", "protect"):
    out[k] = np.concatenate([B[k], G[k]])
out["person"] = np.concatenate([np.zeros(len(B["f"]), np.int8), np.ones(len(G["f"]), np.int8)])
np.savez(a.out, **out)
print(f"wrote {a.out}: {len(out['f']):,} faces, size {np.ptp(out['v'], 0).round(1)} mm")
