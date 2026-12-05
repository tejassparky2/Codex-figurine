#!/usr/bin/env python3
"""Insert a filament change into a sliced G-code at a given height.

Use this when a model needs one more colour than the machine has toolheads and
the two can be separated by height. The slicer's own "Pause" is the wrong tool:
it stops the machine without putting it into filament-change state, so the
load/unload and extrude controls stay greyed out and you cannot purge. M600 is
Snapmaker's filament-change routine -- it parks the head, ejects the old
filament, waits for you, then loads and primes before resuming.

The insertion point is chosen by HEIGHT, not by layer index, because
`;LAYER_CHANGE` markers are not one per layer: a multi-material file emits one
per object plus the prime tower, so a 600-layer print showed 1,877 of them.
Height is unambiguous.

The change is placed immediately after the layer-change block for the first
layer at or above --z, which is before that layer lays any plastic down.

On a TOOLCHANGER (Snapmaker U1, 4 independent toolheads) M600 acts on whichever
tool is currently mounted, so the change must be made while the tool you want to
reload is the active one.  A layer boundary is the WRONG place: the slicer picks
whichever tool starts that layer, which is rarely the one you mean -- and the
slicer's own "add pause" button can only insert at a layer boundary, which is
why it cannot be used here.  --tool N places the change at the end of tool N's
block inside that layer: after its last extrusion and wipe, but BEFORE the
toolchange cools that nozzle to standby (it cannot eject at 70 C).  Everything
tool N printed at that layer and below comes out in the old filament; everything
from the next layer up comes out in the new one.

Dark-to-light is the worst direction for contamination, so --purge adds extra
extrusion after the automatic prime. Note that it extrudes wherever the head is
parked; on a machine with a prime tower, leave --purge at 0 and instead purge by
hand at the M600 prompt, where the controls ARE live.
"""
import argparse
import re
import sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("gcode")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--z", type=float, required=True,
                    help="height in mm at which to change filament")
    ap.add_argument("--purge", type=float, default=0.0,
                    help="extra filament in mm to extrude after the change "
                         "(default 0; prefer purging by hand at the prompt)")
    ap.add_argument("--tool", type=int, default=None,
                    help="toolchanger: index of the tool whose filament is "
                         "being swapped. The change is placed at the end of "
                         "that tool's block in the target layer, while it is "
                         "still mounted and hot. Omit on a single nozzle.")
    ap.add_argument("--note", default="",
                    help="text to put in the G-code as a comment")
    a = ap.parse_args()

    zre = re.compile(r"^;Z:\s*([0-9.]+)")
    lines = []
    # utf-8 + surrogateescape, never errors="ignore": Snapmaker G-code
    # carries UTF-8 Chinese comments, and decoding those in the Windows
    # default codepage while ignoring errors DROPS bytes -- it silently
    # corrupted the file on the way through.
    with open(a.gcode, encoding="utf-8", errors="surrogateescape") as fh:
        for line in fh:
            lines.append(line.rstrip("\n"))
    print(f"  {len(lines):,} lines")

    # every layer height in the file, in order
    heights = [(i, float(zre.match(s.strip()).group(1)))
               for i, s in enumerate(lines) if zre.match(s.strip())]
    if not heights:
        raise SystemExit("no ;Z: markers found -- is this a sliced G-code?")
    print(f"  {len(heights):,} layer markers, Z {heights[0][1]:.2f} "
          f"to {heights[-1][1]:.2f} mm")

    hit = next((h for h in heights if h[1] >= a.z), None)
    if hit is None:
        raise SystemExit(f"--z {a.z} is above the top of this print")
    idx, z = hit
    print(f"  inserting at Z {z:.2f} mm (line {idx})")

    block = ["", f"; ==== FILAMENT CHANGE inserted at Z {z:.2f} mm ===="]
    if a.note:
        block.append(f"; {a.note}")
    block += [
        "; M600 parks the head, ejects the filament, waits for the new one,",
        "; then loads and primes. Purge by hand at the prompt until clean.",
        "M400",
        "M600",
    ]
    if a.purge > 0:
        block += [
            f"; extra purge of {a.purge:.0f} mm after the automatic prime",
            "G92 E0",
            f"G1 E{a.purge:.1f} F180",
            "G92 E0",
        ]
    block += [f"; ==== end filament change ====", ""]

    # Place it AFTER the layer change has completed -- past ;AFTER_LAYER_CHANGE
    # and past the Z move -- so the machine is at the new height and position
    # before the head parks. Inserting inside the BEFORE_LAYER_CHANGE block
    # leaves the change straddling a Z move.
    ins = None
    if a.tool is not None:
        nxt_layer = next((i for i, _ in heights if i > idx), len(lines))
        tsel = re.compile(r"^T%d\s*$" % a.tool)
        tline = next((i for i in range(idx, nxt_layer)
                      if tsel.match(lines[i].strip())), None)
        if tline is None:
            # the tool may already be mounted when the layer starts (carried over
            # from the layer below, so no T line inside this layer) -- 2026-11-18,
            # the U1 garland couple's T0 at 37.85 mm
            anyt = re.compile(r"^T\d\s*$")
            prev = next((i for i in range(idx, -1, -1)
                         if anyt.match(lines[i].strip())), None)
            if prev is not None and tsel.match(lines[prev].strip()) and any(
                    re.match(r"^;\s*Change Tool%d\s*->" % a.tool, lines[i].strip())
                    for i in range(idx, nxt_layer)):
                tline = idx
        if tline is None:
            raise SystemExit("tool T%d does not print at Z %.2f -- pick a "
                             "height where it does" % (a.tool, z))
        chg = re.compile(r"^;\s*Change Tool%d\s*->" % a.tool)
        away = next((i for i in range(tline + 1, len(lines))
                     if chg.match(lines[i].strip())), None)
        if away is None:
            raise SystemExit("no toolchange away from T%d after line %d"
                             % (a.tool, tline))
        # back up over the standby cooldown -- M600 cannot eject a cold nozzle
        cool = re.compile(r"^M10[49] S\d+ T%d(\s|;|$)" % a.tool)
        ins = away
        for k in range(away - 1, max(away - 8, tline), -1):
            if cool.match(lines[k].strip()):
                ins = k
                break
        print("  T%d prints at line %s, changes away at line %s"
              % (a.tool, format(tline, ","), format(away, ",")))
        print("  inserting at line %s -- T%d still mounted and hot"
              % (format(ins, ","), a.tool))
    if ins is None:
        ins = idx + 1
    seen_after = False
    zmove = re.compile(r"^G[01]\b.*\bZ[-+]?[0-9.]+")
    while a.tool is None and ins < len(lines):
        t = lines[ins].strip()
        if t.startswith(";AFTER_LAYER_CHANGE"):
            seen_after = True
        if seen_after and zmove.match(t):
            ins += 1
            break
        if seen_after and t.startswith(";TYPE:"):
            break                      # no Z move found; stop before printing
        ins += 1
        if ins - idx > 400:
            break
    # report the slicer's own layer number so it can be cross-checked
    lay = None
    for k in range(idx, min(idx + 60, len(lines))):
        m2 = re.search(r"CURRENT_LAYER=(\d+)", lines[k])
        if m2:
            lay = int(m2.group(1))
            break
    if lay is not None:
        print(f"  that is CURRENT_LAYER={lay} (matches the slicer preview)")

    out = lines[:ins] + block + lines[ins:]
    # Preserve the source file line endings byte for byte. Text mode on
    # Windows silently rewrites LF to CRLF, which grew a 59 MB G-code by
    # 2.3 MB and changed every line of the file for no reason.
    with open(a.gcode, "rb") as fh:
        eol = "\r\n" if b"\r\n" in fh.read(65536) else "\n"
    with open(a.out, "w", encoding="utf-8", errors="surrogateescape", newline="") as fh:
        fh.write(eol.join(out) + eol)
    print(f"  added {len(block)} line(s)")
    print(f"\n  -> {a.out}")
    print("\n  context around the insertion:")
    for s in out[max(ins - 3, 0): ins + len(block) + 2]:
        print(f"      {s[:70]}")


if __name__ == "__main__":
    main()
