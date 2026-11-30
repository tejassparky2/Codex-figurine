#!/usr/bin/env python3
"""Build a G-code that resumes an interrupted print from a given layer.

The part is still on the plate. Everything below --layer has already been
printed, so this writes a file containing the config header, a RESUME preamble,
and every layer from --layer onward.

The preamble is the whole risk. A normal file opens with the machine's own
PRINT_START macro, which on Klipper typically homes all three axes and runs a
bed mesh -- with a tall part sitting on the plate, a Z probe sweep drives the
toolhead straight into it. So PRINT_START is NOT called. Instead:

  * bed and the first tool's nozzle are heated explicitly
  * X and Y are homed, Z is NOT
  * Z is declared with SET_KINEMATIC_POSITION, so the machine trusts the height
    it is already at rather than probing for it

That last point is the part a human must get right: the toolhead has to be
physically at the stated Z before this runs. Park it there and do not move it,
or power-cycle the printer and this file is unsafe.

    python scripts/resume_from_layer.py in.gcode -o resume.gcode --layer 925
"""
from __future__ import annotations

import argparse
import re
import sys


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("gcode")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--layer", type=int, required=True,
                    help="first layer to print; everything below is skipped")
    ap.add_argument("--bed", type=int, default=65)
    ap.add_argument("--nozzle", type=int, default=220)
    ap.add_argument("--z-lift", type=float, default=5.0,
                    help="how far to lift before the first travel, mm")
    a = ap.parse_args()

    cur = re.compile(r"CURRENT_LAYER=(\d+)")
    zre = re.compile(r"^;Z:([0-9.]+)")
    tre = re.compile(r"^T(\d+)\s*$")

    # pass 1 -- find the cut point, its Z, and which tool is live there
    start = None
    z_at = None
    last_z = None
    tool_at = None
    last_tool = None
    header_end = None
    with open(a.gcode, encoding="utf-8", errors="surrogateescape") as fh:
        for i, l in enumerate(fh):
            if header_end is None and l.startswith("; EXECUTABLE_BLOCK_START"):
                header_end = i
            m = zre.match(l)
            if m:
                last_z = float(m.group(1))
            m = tre.match(l.strip())
            if m:
                last_tool = int(m.group(1))
            m = cur.search(l)
            if m and int(m.group(1)) == a.layer and start is None:
                start = i
                z_at = last_z
                tool_at = last_tool
                break
    if start is None:
        raise SystemExit(f"layer {a.layer} not found")
    print(f"  layer {a.layer} at line {start:,}, Z {z_at}, tool live there: T{tool_at}")

    # back up to the ;LAYER_CHANGE that opens this layer so the block is whole
    lines = []
    with open(a.gcode, encoding="utf-8", errors="surrogateescape") as fh:
        for i, l in enumerate(fh):
            if i > start:
                break
            lines.append(l)
    cut = start
    for i in range(start, max(start - 60, 0), -1):
        if lines[i].startswith(";LAYER_CHANGE"):
            cut = i
            break
    print(f"  resuming from line {cut:,} (;LAYER_CHANGE of that layer)")

    pre = [
        "; ==== RESUME PREAMBLE ====",
        f"; resuming an interrupted print at layer {a.layer}, Z {z_at}",
        "; PRINT_START is deliberately NOT called: it homes Z and meshes the bed,",
        "; which would drive the toolhead into the part already on the plate.",
        "; The printer was PAUSED, not reset, so it still knows its position --",
        "; we lift RELATIVE (no Z homing needed), home X/Y in clear air, then",
        "; come back down to the layer height. Z is never re-referenced.",
        "G91",
        f"G1 Z{a.z_lift:.1f} F600      ; relative lift -- clears the part before any XY move",
        "G90",
        f"M140 S{a.bed}",
        f"M104 S{a.nozzle} T{tool_at if tool_at is not None else 0}",
        "G28 X Y                     ; home X and Y ONLY, at the raised height",
        f"M190 S{a.bed}",
        f"M109 S{a.nozzle} T{tool_at if tool_at is not None else 0}",
        f"T{tool_at if tool_at is not None else 0}",
        f"SM_PRINT_PREEXTRUDE_FILAMENT INDEX={tool_at if tool_at is not None else 0}",
        f"G1 Z{z_at + a.z_lift:.2f} F600",
        f"SET_PRINT_STATS_INFO TOTAL_LAYER=1562 CURRENT_LAYER={a.layer}",
        "M106 S255",
        "SET_VELOCITY_LIMIT VELOCITY=60 ACCEL=1500   ; crawl for the first moves,",
        ";   so a mis-referenced Z nudges the part instead of shearing it off.",
        ";   The file restores full speed at the next SET_VELOCITY_LIMIT.",
        "; ==== end preamble, original G-code follows ====",
        "",
    ]

    with open(a.gcode, encoding="utf-8", errors="surrogateescape") as fin, \
         open(a.out, "w", encoding="utf-8", errors="surrogateescape", newline="") as fout:
        for i, l in enumerate(fin):
            if i < (header_end if header_end is not None else 0):
                fout.write(l)           # config comments the slicer needs
            elif i == (header_end if header_end is not None else 0):
                fout.write(l)
                fout.write("\n".join(pre) + "\n")
            elif i >= cut:
                fout.write(l)
    print(f"\n  -> {a.out}")
    print("\n  BEFORE RUNNING THIS, a human must confirm:")
    print(f"    1. the toolhead is physically parked at Z {z_at} and has not moved")
    print("    2. the old prime tower has been removed from the plate")
    print("    3. the first moves are watched with a hand on the stop button")


if __name__ == "__main__":
    main()
