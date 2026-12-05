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
Places the part at the U1 plate centre (135, 135), as the owner's files are, and writes
<out>.placement.json (the offset, the slot plan, glue-face points); keep it next to the file while checking it.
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


DEFAULT_BED = (135., 135.)


def placed_vertices(vertices, bed=DEFAULT_BED):
    """Centre native model vertices on the build plate for 3MF export."""
    placed = np.asarray(vertices, np.float64).copy()
    placed[:, :2] += np.asarray(bed) - (placed[:, :2].min(0) + placed[:, :2].max(0)) / 2
    placed[:, 2] -= placed[:, 2].min()
    return placed

def slots_for(V, F, lab, to_slot=None, swaps=(), tilt_x=0.0, quiet=False):
    """Printer slot per face from finish labels: --to-slot, then every --swap, then the per-slot overlap
    check.  Also used to check an exported file against its plan sidecar (pipeline/model.py)."""
    say = (lambda *_: None) if quiet else print
    slot = lab.copy()
    if to_slot is not None:
        slot = np.asarray(to_slot)[lab]
    if swaps:
        Vt = pause_plan.tilt(V, tilt_x)
        zf = Vt[F][:, :, 2]
        lo, hi = zf.min(1), zf.max(1)
        # apply EVERY swap first, then check: a head may carry several swapped segments in a row (family 70th grandma:
        # T0 silver shoes -> gold trim -> white eyes, while the silver hair moves to T2).  Checking each swap before the
        # later ones were applied rejected valid plans (2026-12-02).  Rule: on one slot, the faces a swap moves must
        # not overlap in height (0.25 mm margin) with any other face that slot prints.
        groups = []
        for sw in swaps:
            ls, rest = sw.split(":")
            s, zs = rest.split("@")
            L, S, Z = int(ls), int(s), float(zs)
            moved = (lab == L) & (lo >= Z)
            slot[moved] = S
            groups.append((sw, L, S, Z, moved))
        for sw, L, S, Z, moved in groups:
            moved = moved & (slot == S)        # a later swap of the same label took the faces above its own Z
            seg_hi = hi[moved].max() if moved.any() else Z
            others = (slot == S) & ~moved
            clash = others & (hi > Z - 0.25) & (lo < seg_hi + 0.25)
            below = hi[others & (lo < Z)].max() if (others & (lo < Z)).any() else float("nan")
            say(f"  swap: label {L} above {Z} mm -> slot {S + 1} ({moved.sum()} faces, up to {seg_hi:.2f} mm); "
                  f"slot {S + 1} below it ends {below:.2f} mm")
            if clash.any():
                raise SystemExit(f"swap {sw}: slot {S + 1} prints {clash.sum()} other faces between "
                                 f"{Z - 0.25:.2f} and {seg_hi + 0.25:.2f} mm")
            left = (lab == L) & ~moved & (slot == L)
            if left.any():
                say(f"  note: {left.sum()} faces of label {L} lie below {Z} mm and keep slot {L + 1}")
    return slot


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mesh", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--palette", required=True)
    ap.add_argument("--to-slot", default="")
    ap.add_argument("--swap", action="append", default=[])
    ap.add_argument("--tilt-x", type=float, default=-34.5)
    ap.add_argument("--turn", type=float, default=0.0, help="rigid Z rotation before X tilt")
    ap.add_argument("--layer", type=float, default=0.16)
    ap.add_argument("--pause", action="append", default=[], metavar="Z:HEAD")
    ap.add_argument("--intact", action="store_true", help="caps, if present, are sole faces")
    ap.add_argument("--bed", type=float, nargs=2, default=DEFAULT_BED)
    ap.add_argument("--name", default="figurine")
    ap.add_argument("--finish-palette", default="",
                    help="hex per FINISH label; stored in the sidecar so previews and fixtures of a file with "
                         "swaps show the finished colours, not the first spool of each head")
    ap.add_argument("--no-gate", action="store_true")
    ap.add_argument("--gate-args", default="", help="extra print_gate.py arguments")
    a = ap.parse_args(argv)

    z = np.load(a.mesh)
    V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
    if a.turn:
        from group_orientation import turn
        V = turn(V, a.turn)
    lab = np.asarray(z["l"]).astype(np.int64)
    pal = [c.strip() for c in a.palette.split(",") if c.strip()]
    slot = slots_for(V, F, lab, [int(x) for x in a.to_slot.split(",")] if a.to_slot else None, a.swap, a.tilt_x)
    if slot.max() >= len(pal):
        raise SystemExit(f"labels need {slot.max() + 1} slots, palette has {len(pal)}")
    V2 = placed_vertices(V, a.bed)
    pauses = [(float(z), int(head)) for z, head in (p.split(":") for p in a.pause)]
    if any(not np.isfinite(z) or z <= 0 or not 1 <= head <= len(pal) for z, head in pauses):
        ap.error("every pause needs a positive height and a loaded head")
    codes = [mesh3mf.PAINT_CODES[s] if s > 0 else "" for s in slot.tolist()]
    mesh3mf.write_bambu_project(a.out, [(V2, F, codes)], pal, name=a.name, layer=a.layer, pauses=pauses)
    # sidecar: where the part was moved to on the plate and how finish labels became slots, so fixtures (model mm)
    # and previews still work on the exported file (circles.py / object_score.py / preview_sheets.py via model.load)
    import json
    side = {"offset": [float(x) for x in (V2[0] - V[0])], "tilt_x": a.tilt_x, "faces": int(len(F)),
            "turn_deg": a.turn, "layer_mm": a.layer,
            "pauses": pauses,
            "to_slot": [int(x) for x in a.to_slot.split(",")] if a.to_slot else None, "swaps": list(a.swap),
            "finish_hexes": [c.strip() for c in a.finish_palette.split(",") if c.strip()] or None}
    if not a.intact and "cap" in z.files and np.asarray(z["cap"]).any():
        gc = np.asarray(z["v"])[F[np.asarray(z["cap"], bool)]].mean(1)
        side["glue_points"] = np.round(gc[:: max(1, len(gc) // 400)], 2).tolist()
        side["glue_radius"] = 1.5
    if side["finish_hexes"]:
        np.save(str(a.out) + ".finish.npy", lab.astype(np.int8))
        side["finish_labels"] = Path(str(a.out) + ".finish.npy").name
    Path(str(a.out) + ".placement.json").write_text(json.dumps(side))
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
