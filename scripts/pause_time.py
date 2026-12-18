"""Clock time of each pause on the U1, corrected with the real times in docs/pause_times_real.json.

The slicer is a little slow: the saint's pause came 10 min early over 5 h (308 min sliced, 298 real).
Two ways to spread that error: over all minutes, or over the head changes. The answer is the middle of the two; the
range is printed. Best use: the layer on the printer's screen + the clock (--at), 1-3 h before the pause.

  python scripts/pause_time.py plate_1.gcode                    # minutes after the start (for the website: h)
  python scripts/pause_time.py plate_1.gcode --start 07:30
  python scripts/pause_time.py plate_1.gcode --at 177 18:17     # layer on the screen, clock
"""
import argparse, json, pathlib, re
REAL = pathlib.Path(__file__).resolve().parent.parent / "docs" / "pause_times_real.json"


def read(path):
    """{layer: (slicer minute, head changes so far)}, [layer of each M600], total slicer minutes"""
    lay, left, tot, ch, head, at, stops = 0, None, None, 0, None, {}, []
    for s in open(path, errors="ignore"):
        if s.startswith(";LAYER_CHANGE"):
            lay += 1
            at[lay] = ((tot or 0) - (left or 0), ch)
        elif s.startswith("M73 P") and (m := re.match(r"M73 P\d+ R(\d+)", s)):
            left = int(m[1])
            tot = tot or left
        elif re.match(r"T[0-3]\s*(;.*)?$", s):
            ch += s[:2] != head
            head = s[:2]
        elif s.startswith("M600"):
            stops.append(lay)
    return at, stops, tot


def real(minutes, changes):
    """(best, early, late) real minutes for a stretch of the print"""
    R = json.loads(REAL.read_text(encoding="utf8"))
    S = sum(r["slicer_min"] for r in R); gain = S - sum(r["real_min"] for r in R)
    a, b = minutes * (1 - gain / S), minutes - changes * gain / sum(r["changes"] for r in R)
    return (a + b) / 2, min(a, b), max(a, b)


STARTUP_MIN = 5     # heating + checks before layer 1, not in the slicer time


def from_start(minutes, changes):
    """real minutes after the START button, for alarms.  NEVER earlier than the slicer (owner 2026-12-18: "the pause alarm came
    before it was on 205 the pause alarm should come on 219"): family-4 boy rang 9 min early when it used real() (the saint's
    mid-print gain, 298/308) from the start: the boy ran at slicer speed + ~4 min start-up (layer 205 at real 142, slicer 138)."""
    v = real(minutes, changes)
    return tuple(max(x, minutes) + STARTUP_MIN for x in v)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("gcode"); p.add_argument("--start"); p.add_argument("--at", nargs=2, metavar=("LAYER", "HH:MM"))
    a = p.parse_args(); at, stops, tot = read(a.gcode)
    l0, clock = (int(a.at[0]), a.at[1]) if a.at else (0, a.start)
    m0, c0 = at[l0] if l0 else (0, 0)
    for s in stops:
        if s <= l0:
            continue
        v = real(at[s][0] - m0, at[s][1] - c0) if l0 else from_start(at[s][0], at[s][1])
        t = ""
        if clock:
            h, m = map(int, clock.split(":"))
            t = "  clock %02d:%02d (%02d:%02d to %02d:%02d)" % sum(((int(x // 60) % 24, int(x % 60)) for x in (h * 60 + m + round(q) for q in v)), ())
        print("layer %d: slicer %d min, corrected %.0f min (%.0f to %.0f) = %.2f h%s" % (s, at[s][0] - m0, *v, v[0] / 60, t))
    print("note: measured on %d print(s); time lost while the printer waits at an earlier pause is not in here" % len(json.loads(REAL.read_text(encoding="utf8"))))


if __name__ == "__main__":
    main()
