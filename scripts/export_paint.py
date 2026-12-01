#!/usr/bin/env python3
"""Labels -> the owner's paint_color 3MF (Snapmaker Orca / U1), then the delivery gate.

    python scripts/export_paint.py final.npz out.3mf --palette "#E6BAA8,#0E0E10,#F1ECE1,#17254F"
    python scripts/export_paint.py final.npz out_U1.3mf --palette ... \
        --to-slot 0,1,2,3,2 --swap "4:3@120.8" --tilt-x -34.5

final.npz: v (mm, Z up, standing on z=0), f, l (finish label per face; 0-based).
--palette     hex per PRINTER slot (filament 1..N); index = slot - 1.
--to-slot     finish label -> printer slot (0-based list; default identity).  Use
              it for the printer file when hand-paint colours print in a base colour.
--swap L:S@Z  faces of finish label L whose lowest point is >= Z (at the print
              tilt) go to printer slot S: the filament on that head is swapped at
              the pause.  Checked: slot S's other faces must end below Z - 0.25 mm.
Places the part at the U1 plate centre (135, 135), as the owner's files are.
Runs print_gate.py on the result unless --no-gate.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mesh3mf  # noqa: E402
import pause_plan  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mesh", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--palette", required=True)
    ap.add_argument("--to-slot", default="")
    ap.add_argument("--swap", action="append", default=[])
    ap.add_argument("--tilt-x", type=float, default=-34.5)
    ap.add_argument("--bed", type=float, nargs=2, default=(135.0, 135.0))
    ap.add_argument("--name", default="figurine")
    ap.add_argument("--no-gate", action="store_true")
    ap.add_argument("--gate-args", default="", help="extra print_gate.py arguments")
    a = ap.parse_args(argv)

    z = np.load(a.mesh)
    V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
    lab = np.asarray(z["l"]).astype(np.int64)
    pal = [c.strip() for c in a.palette.split(",") if c.strip()]
    slot = lab.copy()
    if a.to_slot:
        m = np.array([int(x) for x in a.to_slot.split(",")])
        slot = m[lab]
    if a.swap:
        Vt = pause_plan.tilt(V, a.tilt_x)
        zf = Vt[F][:, :, 2]
        lo, hi = zf.min(1), zf.max(1)
        # apply EVERY swap first, then check: a head may carry several swapped segments in a row (family 70th grandma:
        # T0 silver shoes -> gold trim -> white eyes, while the silver hair moves to T2).  Checking each swap before the
        # later ones were applied rejected valid plans (2026-12-02).  Rule: on one slot, the faces a swap moves must
        # not overlap in height (0.25 mm margin) with any other face that slot prints.
        groups = []
        for sw in a.swap:
            ls, rest = sw.split(":")
            s, zs = rest.split("@")
            L, S, Z = int(ls), int(s), float(zs)
            moved = (lab == L) & (lo >= Z)
            slot[moved] = S
            groups.append((sw, L, S, Z, moved))
        for sw, L, S, Z, moved in groups:
            seg_hi = hi[moved].max() if moved.any() else Z
            others = (slot == S) & ~moved
            clash = others & (hi > Z - 0.25) & (lo < seg_hi + 0.25)
            below = hi[others & (lo < Z)].max() if (others & (lo < Z)).any() else float("nan")
            print(f"  swap: label {L} above {Z} mm -> slot {S + 1} ({moved.sum()} faces, up to {seg_hi:.2f} mm); "
                  f"slot {S + 1} below it ends {below:.2f} mm")
            if clash.any():
                raise SystemExit(f"swap {sw}: slot {S + 1} prints {clash.sum()} other faces between "
                                 f"{Z - 0.25:.2f} and {seg_hi + 0.25:.2f} mm")
            left = (lab == L) & ~moved & (slot == L)
            if left.any():
                print(f"  note: {left.sum()} faces of label {L} lie below {Z} mm and keep slot {L + 1}")
    if slot.max() >= len(pal):
        raise SystemExit(f"labels need {slot.max() + 1} slots, palette has {len(pal)}")
    V2 = V.copy()
    V2[:, :2] += np.array(a.bed) - (V2[:, :2].min(0) + V2[:, :2].max(0)) / 2
    V2[:, 2] -= V2[:, 2].min()
    codes = [mesh3mf.PAINT_CODES[s] if s > 0 else "" for s in slot.tolist()]
    mesh3mf.write_bambu_project(a.out, [(V2, F, codes)], pal, name=a.name)
    used = np.bincount(slot, minlength=len(pal)) / len(slot) * 100
    print(f"wrote {a.out}: {len(F):,} faces, " + ", ".join(
        f"{pal[i]} {used[i]:.2f} %" for i in range(len(pal))))
    if not a.no_gate:
        r = subprocess.run([sys.executable, str(HERE / "print_gate.py"), str(a.out),
                            "--tilt-x", str(a.tilt_x), *a.gate_args.split()])
        return r.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
