#!/usr/bin/env python3
"""A 15-minute diagnostic print that reproduces a specific failure.

A printer's own demo model is the wrong test when something is failing: it takes
hours, it exercises everything at once, and if it fails you still do not know
which part of the machine did it. This writes a deliberately boring plate that
isolates the two things a ribbed, stringing, detaching print actually depends
on, in one colour so the toolchanger is not involved at all:

  PATCH   a wide flat slab, four layers tall. Every line sits next to another
          line, so if the nozzle is too high they stay round and separate and
          you can see daylight between them. This is a first-layer squish test
          and it is unambiguous -- fused or not fused, no judgement needed.

  PILLARS four thin towers on BARE PLATE, away from the slab. These are the
          same shape as the support towers that have been snapping off: small
          footprint, tall, nothing bracing them. If adhesion is marginal these
          go first, exactly as they did on the real print.

Print it in ONE colour with no supports and no prime tower. If the patch is
fused and the pillars survive, the machine is fine and the fault is in the
project profile. If the patch shows gaps, it is nozzle height or bed mesh, and
no slicer setting will fix it.
"""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesh3mf import write_colorgroup_3mf  # noqa: E402


def box(cx, cy, z0, sx, sy, sz):
    hx, hy = sx / 2.0, sy / 2.0
    v = np.array([
        [cx - hx, cy - hy, z0], [cx + hx, cy - hy, z0],
        [cx + hx, cy + hy, z0], [cx - hx, cy + hy, z0],
        [cx - hx, cy - hy, z0 + sz], [cx + hx, cy - hy, z0 + sz],
        [cx + hx, cy + hy, z0 + sz], [cx - hx, cy + hy, z0 + sz]], float)
    f = np.array([
        [0, 2, 1], [0, 3, 2],          # bottom
        [4, 5, 6], [4, 6, 7],          # top
        [0, 1, 5], [0, 5, 4],
        [1, 2, 6], [1, 6, 5],
        [2, 3, 7], [2, 7, 6],
        [3, 0, 4], [3, 4, 7]], int)
    return v, f


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--patch", type=float, default=40.0,
                    help="side of the flat slab in mm (default 40)")
    ap.add_argument("--patch-height", type=float, default=0.8,
                    help="slab height; keep it a few layers (default 0.8)")
    ap.add_argument("--pillar", type=float, default=5.0,
                    help="pillar footprint in mm (default 5)")
    ap.add_argument("--pillar-height", type=float, default=25.0,
                    help="pillar height in mm (default 25)")
    ap.add_argument("--spread", type=float, default=28.0,
                    help="pillar distance from centre (default 28)")
    a = ap.parse_args()

    parts = [box(0, 0, 0, a.patch, a.patch, a.patch_height)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(box(sx * a.spread, sy * a.spread, 0,
                             a.pillar, a.pillar, a.pillar_height))
    V, F, off = [], [], 0
    for v, f in parts:
        V.append(v)
        F.append(f + off)
        off += len(v)
    V = np.vstack(V)
    F = np.vstack(F)
    write_colorgroup_3mf(a.out, V, F, np.zeros(len(F), int), ["#4A90D9"])
    foot = a.patch ** 2 + 4 * a.pillar ** 2
    print(f"  {len(V)} vertices, {len(F)} faces, 5 separate bodies")
    print(f"  patch {a.patch:.0f} x {a.patch:.0f} x {a.patch_height} mm")
    print(f"  4 pillars {a.pillar:.0f} x {a.pillar:.0f} x {a.pillar_height:.0f} mm "
          f"at {a.spread:.0f} mm from centre, on bare plate")
    print(f"  total footprint {foot:.0f} mm^2")
    print(f"\n  -> {a.out}")
    print("\nSlice it with: ONE filament, NO supports, NO prime tower, NO brim.")
    print("Then read it:")
    print("  patch lines fused, pillars standing -> machine OK, blame the profile")
    print("  patch shows gaps between lines      -> nozzle height / bed mesh")
    print("  patch fine but pillars fell off     -> adhesion only")


if __name__ == "__main__":
    main()
