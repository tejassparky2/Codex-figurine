"""Fail-closed check of a READY print file (Snapmaker Orca project): slice it headless and compare the G-code with what
the file asks for.  Exit 1 on any mismatch, so a file is never sent on a tool's word alone.

Checks:
  - every pause in Metadata/custom_gcode_per_layer.xml appears as exactly one M600 in the G-code, at the layer whose
    top is the first at or above the pause height (within --tol mm); no extra M600s; optional --expect Z:HEAD list
    must equal the file's pauses (catches a pause that was never written: Dot, 2026-12-05)
  - every layer is --layer mm (owner 2026-12-05: 0.16 mm for the whole print); the first layer is allowed to differ
  - reports print time, filament per head, the minute into the print of each pause, and Orca's tree-support
    "Potentially lost branch" warnings (warn only: the owner checks supports in the GUI)

usage: check_ready.py READY.3mf [--expect 85.65:3 ...] [--layer 0.16] [--gcode plate_1.gcode] [--out DIR]
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ORCA = os.environ.get("ORCA_EXE", r"C:\Program Files\Snapmaker_Orca\snapmaker-orca.exe")


def file_pauses(path):
    z = zipfile.ZipFile(path)
    n = "Metadata/custom_gcode_per_layer.xml"
    if n not in z.namelist():
        return []
    xml = z.read(n).decode()
    return [(float(t), int(h)) for t, h in re.findall(r'<layer top_z="([^"]+)" type="1" extruder="(\d+)"', xml)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ready")
    ap.add_argument("--expect", nargs="*", default=None, help="Z:HEAD pauses the plan asked for")
    ap.add_argument("--layer", type=float, default=0.16)
    ap.add_argument("--tol", type=float, default=0.25)
    ap.add_argument("--gcode", help="use an existing slice instead of slicing")
    ap.add_argument("--out", help="slice output folder (default: a temp folder)")
    ap.add_argument("--soles", help="why a foot may stay uneven (kneeling knee, paws): the sole FAIL becomes a note. Shoes: never, fill them with pipeline/solecut.py flat_soles()")
    ap.add_argument("--faces", help="REPORT.json of scripts/qa/face_lines.py with every row answered, or 'none: why there is no face on this part' (owner 2026-12-24, eight circles on a face that had passed every check)")
    ap.add_argument("--tilt", type=float, help="tilt of the file about X, degrees (-45); default: read from the name (tilt45 = -45, else upright)")
    ap.add_argument("--late", help="the owner's own reason why a swap may come later than the colours need (a clock time he chose)")
    ap.add_argument("--ship", help="'none: why' when the ankles need no parcel check (arm, mug, a figure glued between others); owner 2026-12-24: the kurta boy arrived with a leg off")
    ap.add_argument("--rules", help="ANSWERS.json for docs/OWNER_PRINT_RULES.json (scripts/owner_rules.py say ...): the rows a program cannot see (owner 2026-12-27: add everything I say to your checker)")
    ap.add_argument("--kind", default="", help="extra kinds for the owner rules: split (glued parts), text (letters on it)")
    ap.add_argument("--failed-print", help="his words that the running print failed: only then may a file marked printing be replaced")
    a = ap.parse_args(argv)
    bad = []
    fp = file_pauses(a.ready)
    print(f"{Path(a.ready).name}: pauses in the file {fp or 'none'}")
    if a.expect is None and fp:
        print("  NOTE: the file has pauses and no --expect was given: nobody compared them with the plan")
    if a.expect is not None:
        want = sorted((round(float(z), 2), int(h)) for z, h in (e.split(":") for e in a.expect))
        if sorted((round(z, 2), h) for z, h in fp) != want:
            bad.append(f"file pauses {fp} != expected {want}")
    log = ""
    if a.gcode:
        g = Path(a.gcode)
    else:
        out = Path(a.out or tempfile.mkdtemp(prefix="check_ready_"))
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob("plate_*.gcode"):
            old.unlink()                                        # a slice left from an earlier run must never be judged as this one (2026-12-22)
        r = subprocess.run([ORCA, "--slice", "0", "--outputdir", str(out), a.ready], capture_output=True, text=True)
        log = (r.stdout or "") + (r.stderr or "")
        g = out / "plate_1.gcode"
        if r.returncode:
            bad.append(f"Orca ended with code {r.returncode}")
        if not g.is_file():
            print("\n".join(log.strip().splitlines()[-8:]))
            print("FAIL: Orca wrote no G-code")
            return 1
    zs, m600, cur, total_min, remain, extr = [], [], None, None, None, 0
    with open(g, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            if ln.startswith("G1 ") and " E" in ln and cur is not None:
                m = re.search(r" E(-?[0-9.]+)", ln)
                if m and float(m.group(1)) > 0:
                    extr += 1
            if ln.startswith(";Z:"):
                cur = float(ln[3:]); zs.append(cur)
            elif ln.startswith("M73 P"):
                m = re.match(r"M73 P(\d+) R(\d+)", ln)
                if m:
                    remain = int(m.group(2))
                    if total_min is None:
                        total_min = remain
            elif ln.startswith("M600"):
                m600.append((cur, remain))
            elif ln.startswith("; estimated printing time (normal mode)"):
                print(" ", ln.strip("; \n"))
            elif ln.startswith("; filament used [g]"):
                print(" ", ln.strip("; \n"))
    # fail closed: an empty or broken slice must never pass (ChatGPT review 2026-12-05: an empty G-code passed)
    if len(zs) < 10 or extr < 1000:
        bad.append(f"slice looks empty or broken: {len(zs)} layers, {extr} extruding moves")
    steps = [round(b - a_, 3) for a_, b in zip(zs[:-1], zs[1:])]
    off = [s for s in steps if abs(s - a.layer) > 0.011]
    print(f"  layers {len(zs)}, top {zs[-1] if zs else 0:.2f} mm, not {a.layer} mm after the first: {len(off)}")
    if off:
        bad.append(f"{len(off)} layers are not {a.layer} mm (e.g. {sorted(set(off))[:5]})")
    print(f"  extruding moves {extr:,}; M600 in the G-code: {len(m600)}")
    if len(m600) != len(fp):
        bad.append(f"{len(m600)} M600 in the G-code, {len(fp)} pauses in the file")
    for (z, h), (gz, rem) in zip(sorted(fp), sorted(m600, key=lambda t: t[0] or 0)):
        at = f"{(total_min - rem) // 60} h {(total_min - rem) % 60:02d} min into the print" if total_min and rem is not None else "?"
        print(f"  pause T{h} asked at {z:.2f} mm -> M600 on layer Z {gz:.2f} ({at})")
        if gz is None or abs(gz - z) > a.tol:
            bad.append(f"pause at {z} mm sliced at Z {gz}")
    if m600:
        import pause_time as PT    # real minutes: the slicer is about 3 % slow (docs/pause_times_real.json)
        lay, stops, _ = PT.read(g)
        for s in stops:
            v = PT.from_start(*lay[s])    # never earlier than the slicer + start-up (alarm rang early, 2026-12-18)
            print(f"  pause at layer {s}: REAL TIME {int(v[0] // 60)} h {int(v[0] % 60):02d} min after the start = h {v[0] / 60:.2f} (tell the owner and the website this one)")
        try:        # as early as the colours allow (owner 2026-12-26: white ended at layer 92, the swap stood at 176 = 1 h 25 of his night)
            sys.path.insert(0, str(Path(__file__).resolve().parent / "qa")); import swap_window as SW
            for ok, t in SW.judge(str(g), [(l, h - 1) for l, (z, h) in zip(sorted(stops), sorted(fp))]):
                if ok: print("  swap", t)
                elif a.late: print("  note swap", t, "| allowed:", a.late)
                else: bad.append(f"swap too late or not free: {t} (move the pause up; only when the owner chose the later clock time: --late 'why')")
        except Exception as e: bad.append(f"swap layers not checked: {type(e).__name__} {e}")  # noqa: BLE001
    lost = log.count("Potentially lost branch")
    if lost:
        print(f"  WARN {lost} 'Potentially lost branch' tree-support warning(s): look at the supports in Orca")
    try:        # every shoe ONE flat sole (owner 2026-12-19 and, after mom of the family of 4 was printed with a hollow heel, again 2026-12-23)
        sys.path.insert(0, str(Path(__file__).resolve().parent / "qa")); import sole_flat as SF
        VF = SF.load(str(a.ready)); feet = SF.measure(*VF)[0]; up = SF.lifted(*VF, feet); off = [(f, w) for f in feet for w in [SF.uneven(f)] if w]
        for f, w in off:
            t = f"the bottom at {[round(q) for q in f['bounds']]} is not one flat plane: {w}"
            if a.soles: print("  note", t, "| allowed:", a.soles)
            else: bad.append(t)
        for ar, h, b in up:        # a shoe that does not reach the base (owner 2026-12-25)
            t = f"{ar} mm2 of flat underside at {b} hangs {h} mm over the floor: a shoe that will not touch the base"
            if a.soles: print("  note", t, "| allowed:", a.soles)
            else: bad.append(t + " (pose really like that, e.g. crossed legs: --soles 'why')")
        if feet and not off and not up: print(f"  gluing bottoms: {sum(f['on'].area() >= 8 for f in feet)} on one level, flat")
    except Exception as e:  # noqa: BLE001
        (print if a.soles else bad.append)(f"soles not checked: {type(e).__name__} {e}")
    if not a.faces: bad.append("faces not looked at: run scripts/qa/face_lines.py on every face (--report R.json --sheet S.jpg), look at each row, answer it, then --faces R.json; no face on this part: --faces 'none: why'")
    elif not a.faces.startswith("none"):
        import json
        try:
            sys.path.insert(0, str(Path(__file__).resolve().parent / "qa")); import sole_flat as SF
            R = json.loads(Path(a.faces).read_text(encoding="utf-8")); op = [r["no"] for r in R["rows"] if not r.get("answer")]; n = len(SF.load(str(a.ready))[1])
            if R["stamp"][0] != n: bad.append(f"the face report is of another paint ({R['stamp'][0]} faces, this file {n}): run face_lines.py again")
            elif op: bad.append(f"face report: {len(op)} rows not answered: {op[:12]}")
            else: print(f"  faces: {len(R['rows'])} places looked at and answered")
        except Exception as e: bad.append(f"face report not readable: {type(e).__name__} {e}")
    else: print("  faces:", a.faces)
    if a.ship and a.ship.startswith("none"): print("  parcel strength:", a.ship)
    else:
        try:
            sys.path.insert(0, str(Path(__file__).resolve().parent / "qa")); import ship_strength as SH
            m = re.search(r"tilt(\d+)", Path(a.ready).name); t = a.tilt if a.tilt is not None else (-float(m.group(1)) if m else 0.0); r = SH.weakest(a.ready, t)
            if r is None: print("  parcel strength: part under 60 mm high, not a standing figure")
            else:
                s = f"ankles / legs snap at about {r['g']:.0f} g (weakest {r['z']} mm up, {r['area']} mm2; limit {SH.MIN_G:.0f}, the kurta boy broke at 61)"; print("  parcel strength:", s)
                if r["g"] < SH.MIN_G: bad.append(s + ": run scripts/auto/strong_ankles.py")
        except (Exception, SystemExit) as e: bad.append(f"parcel strength not checked: {type(e).__name__} {e}")
    try:                              # what his Orca puts back when it opens the file: our slice must be the slice he prints (2026-12-23, supports in the dog's mouth)
        sys.path.insert(0, str(Path(__file__).resolve().parent / "qa")); import unlisted_settings as US
        for k, was, ours in US.unlisted(str(a.ready if hasattr(a, "ready") else a.file))[1] or []: bad.append(f"setting {k}: our file {ours}, but it is not listed as changed, so his slicer uses {was} (run scripts/qa/unlisted_settings.py --fix)")
    except Exception as e: print("  settings check not run:", e)
    try:        # every rule he gave for a print file, one row each; a PASS leaves the file's fingerprint, without it publish_file.py sends nothing (owner 2026-12-27)
        import owner_rules as OR
        f, rows = OR.judge(a.ready, g, a.rules, [k for k in a.kind.split(",") if k], a.failed_print, ready=not bad)
        bad += [f"owner rule {i}: {t}" for i, s_, t in OR.show(rows) if not (s_ == "FAIL" and t == "tested by check_ready")]
        if not bad: OR.stamp(a.ready, f)
    except Exception as e: bad.append(f"owner rules not tested: {type(e).__name__} {e}")  # noqa: BLE001
    for b in bad:
        print("FAIL:", b)
    print("RESULT:", "FAIL" if bad else "PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
