#!/usr/bin/env python3
"""Where does the print time actually go? Read it out of the G-code.

Slicer panels give one number for the whole plate, which is enough to know a
print is slow and never enough to know why. Two plausible-looking explanations
were argued from those panels alone and both were wrong: mesh density (the
decimated file sliced 5 minutes SLOWER) and cooling slowdown (the layers run
145 s each, far above any cooling minimum). The G-code carries the feedrate of
every move and a ;TYPE: tag on every feature, so it can be measured instead.

Time is summed per move as distance / feedrate. Acceleration is ignored, which
makes short moves look slightly faster than they print -- so if the total here
comes out well under the slicer's own estimate, acceleration is the answer and
the report says so. What the breakdown is for is PROPORTION: which feature type,
which speed band, and how much of the wall clock is toolchange.
"""
import argparse
import io
import re
import zipfile
from collections import defaultdict
from pathlib import Path

NUM = r"[-+]?[0-9]*\.?[0-9]+"


def parse(path, verbose=True):
    x = y = z = 0.0
    f = 1800.0
    mult = 1.0
    kind = "start"
    in_tc = False
    by_type = defaultdict(float)
    by_speed = defaultdict(float)
    dist_by_type = defaultdict(float)
    tc_time = 0.0
    tc_count = 0
    layers = 0
    dwell = 0.0
    claimed = None

    # Bambu-family slicers export .gcode.3mf, which is a zip with the G-code
    # inside. Take whichever member is actually G-code, largest first.
    if zipfile.is_zipfile(path):
        zf = zipfile.ZipFile(path)
        names = [n for n in zf.namelist()
                 if n.lower().endswith((".gcode", ".gco", ".g"))]
        if not names:
            raise SystemExit(f"{path}: a zip, but no .gcode member inside")
        names.sort(key=lambda n: -zf.getinfo(n).file_size)
        fh = io.TextIOWrapper(zf.open(names[0]), errors="ignore")
        if verbose:
            print(f"    (reading {names[0]} from inside the archive)")
    else:
        fh = open(path, errors="ignore")
    with fh:
        for line in fh:
            s = line.strip()
            if not s:
                continue
            if s[0] == ";":
                u = s.upper()
                if u.startswith(";TYPE:"):
                    kind = s[6:].strip() or "unknown"
                elif "LAYER_CHANGE" in u:
                    layers += 1
                elif "TOOLCHANGE START" in u:
                    in_tc = True
                    tc_count += 1
                elif "TOOLCHANGE END" in u:
                    in_tc = False
                elif claimed is None and "ESTIMATED PRINTING TIME" in u:
                    claimed = s.split(":", 1)[-1].strip()
                elif claimed is None and "MODEL PRINTING TIME" in u:
                    claimed = s.split(":", 1)[-1].strip()
                continue

            head = s.split(";", 1)[0].strip()
            if not head:
                continue
            cmd = head.split()[0].upper()

            if cmd == "M220":
                m = re.search(r"S(" + NUM + ")", head, re.I)
                if m:
                    mult = float(m.group(1)) / 100.0
                elif re.search(r"\bR\b", head, re.I):
                    mult = 1.0
                continue
            if cmd == "G4":
                m = re.search(r"[SP](" + NUM + ")", head, re.I)
                if m:
                    v = float(m.group(1))
                    dwell += v if head.upper().find("S") >= 0 else v / 1000.0
                continue
            if cmd not in ("G0", "G1"):
                continue

            nx, ny, nz = x, y, z
            for ax, val in (("X", None), ("Y", None), ("Z", None)):
                m = re.search(ax + "(" + NUM + ")", head, re.I)
                if m:
                    v = float(m.group(1))
                    if ax == "X":
                        nx = v
                    elif ax == "Y":
                        ny = v
                    else:
                        nz = v
            m = re.search(r"F(" + NUM + ")", head, re.I)
            if m:
                f = float(m.group(1))

            d = ((nx - x) ** 2 + (ny - y) ** 2 + (nz - z) ** 2) ** 0.5
            x, y, z = nx, ny, nz
            if d <= 0 or f <= 0:
                continue
            eff = f * max(mult, 1e-6)
            t = d / (eff / 60.0)
            has_e = re.search(r"E(" + NUM + ")", head, re.I) is not None
            k = "TOOLCHANGE" if in_tc else (kind if has_e else "travel")
            by_type[k] += t
            dist_by_type[k] += d
            if in_tc:
                tc_time += t
            mmps = eff / 60.0
            for lo, hi, lab in ((0, 15, "under 15 mm/s"),
                                (15, 30, "15-30 mm/s"),
                                (30, 60, "30-60 mm/s"),
                                (60, 120, "60-120 mm/s"),
                                (120, 1e9, "over 120 mm/s")):
                if lo <= mmps < hi:
                    by_speed[lab] += t
                    break

    return dict(by_type=by_type, by_speed=by_speed, dist=dist_by_type,
                tc_time=tc_time, tc_count=tc_count, layers=layers,
                dwell=dwell, claimed=claimed)


def hms(s):
    return f"{int(s//3600)}h{int(s%3600//60):02d}m{int(s%60):02d}s"


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("gcode", nargs="+")
    ap.add_argument("--top", type=int, default=14)
    a = ap.parse_args()

    for p in a.gcode:
        r = parse(p)
        total = sum(r["by_type"].values()) + r["dwell"]
        print(f"=== {Path(p).name}")
        if r["claimed"]:
            print(f"    slicer says: {r['claimed']}")
        print(f"    moves account for {hms(total)} over {r['layers']:,} layers"
              f"  ({total/max(r['layers'],1):.1f} s per layer)")
        print()
        print("    by feature")
        for k, t in sorted(r["by_type"].items(), key=lambda kv: -kv[1])[:a.top]:
            d = r["dist"][k]
            sp = (d / t) if t > 0 else 0
            print(f"      {k:<26s} {hms(t):>12s}  {100*t/total:5.1f}%   "
                  f"{d/1000:8.1f} m at {sp:6.1f} mm/s")
        if r["dwell"] > 0:
            print(f"      {'(G4 dwell)':<26s} {hms(r['dwell']):>12s}  "
                  f"{100*r['dwell']/total:5.1f}%")
        print()
        print("    by commanded speed")
        for k in ("under 15 mm/s", "15-30 mm/s", "30-60 mm/s",
                  "60-120 mm/s", "over 120 mm/s"):
            t = r["by_speed"].get(k, 0.0)
            if t:
                print(f"      {k:<26s} {hms(t):>12s}  {100*t/total:5.1f}%")
        print()
        if r["tc_count"]:
            print(f"    {r['tc_count']:,} toolchange block(s): "
                  f"{hms(r['tc_time'])} of moves "
                  f"({100*r['tc_time']/total:.1f}%), "
                  f"{r['tc_time']/r['tc_count']:.1f} s each")
        print()


if __name__ == "__main__":
    main()
