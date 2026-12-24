"""ready_checks.py READY.3mf --npz MESH.npz --out DIR [--expect Z:HEAD ...] [--tilt T] [--heads "..." --as 6=4] [--fragile-box ...] [--touch-box name=x0,x1,y0,y1,z0,z1 ...]

Every check a READY file needs, run side by side instead of one after another (owner 2026-12-18: speed up like our own render engine):
  round 1 (together): verify_3mf (opens the file two independent ways)  |  check_ready (slices in Orca: pauses, layers, times)
  round 2 (together, on that slice): fragile_gate (supports on thin parts)  |  support_touch (supports on faces)  |  readback (colours that really print)
  SPLIT (glued) parts, in round 1 (owner 2026-12-18: "please include both glue test on print ready module for figuring which we split and glue"):
     glue_fit (at rest: overlap, glue gap)  |  joint_path per partner (the WAY IN: can it slide into its seat?)
     --glue-with PARTNER.npz ...  the parts this one is glued to, all in the SAME working frame as --npz (before tilt).
     A part whose npz has glue caps above the floor IS a split part: without --glue-with it FAILS ("glue: not tested");
     --not-split only for a one-piece model whose caps are not glue (say why in the print notes).
Same scripts, same answers; one table at the end with the time of each.  Exit 1 if any check fails."""
import argparse, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
PY, S = sys.executable, Path(__file__).resolve().parent


def run(name, cmd, out):
    t = time.time(); r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace")
    txt = r.stdout + r.stderr; (out / f"{name}.log").write_text(txt, encoding="utf-8")
    ok = r.returncode == 0 and "FAIL" not in txt.split("RESULT")[-1].upper().replace("FAILING", "").replace("0 FAIL", "") if not name.startswith(("support_touch", "glue_fit", "joint_path")) else r.returncode == 0
    if "STOPPED: free memory" in txt: txt += "\nRESULT: NOT TESTED (memory guard stopped it; close other programs and run again)"
    return name, ok, time.time() - t, txt


def split_part(npz):
    """glue caps above the floor = faces cut for a glue joint (sole caps sit on the floor)"""
    import numpy as np
    d = np.load(npz)
    if "cap" not in d.files: return False
    v, f, c = d["v"], d["f"], d["cap"].astype(bool)
    return int((c & (v[f].mean(1)[:, 2] > v[:, 2].min() + 1.0)).sum()) > 100


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("ready"); p.add_argument("--npz", required=True); p.add_argument("--out", required=True); p.add_argument("--expect", nargs="*", default=None, help="Z:HEAD ...; give it EMPTY to say: this file must have no pause"); p.add_argument("--tilt", type=float, default=0)
    p.add_argument("--heads"); p.add_argument("--as", dest="al", default=""); p.add_argument("--fragile-box", nargs="*", default=[]); p.add_argument("--touch-box", action="append", default=[])
    p.add_argument("--glue-with", nargs="*", default=[], help="partner part npz files (same frame as --npz)"); p.add_argument("--clearance", type=float, default=0.45, help="designed glue gap p95 limit, mm (family of 6 glued smoothly with 0.27-0.81)")
    p.add_argument("--not-split", action="store_true"); p.add_argument("--faces", help="as check_ready.py --faces"); p.add_argument("--ship", help="as check_ready.py --ship"); a = p.parse_args()
    out = Path(a.out); sl = out / "slice"; sl.mkdir(parents=True, exist_ok=True); t0 = time.time(); res = []
    first = [("verify_3mf", [PY, S / "verify_3mf.py", a.ready]),
             ("check_ready", [PY, S / "check_ready.py", a.ready, *(["--expect", *a.expect] if a.expect is not None else []), *(["--faces", a.faces] if a.faces else []), "--tilt", a.tilt, *(["--ship", a.ship] if a.ship else []), "--out", sl])]
    # the partner stays, this part is moved out of its seat in every direction; run ONE AT A TIME after the slice (2026-12-18: two of them
    # beside the Orca slice took the PC under 1.5 GB free and the memory guard stopped both)
    last = [(f"joint_path {Path(q).stem}", [PY, S / "qa/joint_path.py", q, a.npz, "--max-gb", 3, "--out", out / f"joint_{Path(q).stem}"]) for q in a.glue_with]
    if a.glue_with:
        first.append(("glue_fit", [PY, S / "qa/glue_fit.py", a.npz, *a.glue_with, "--pairs", "--clearance", a.clearance, "--json", out / "glue_fit.json"]))
    elif not a.not_split and split_part(a.npz):
        res.append(("glue", False, 0.0, "FAIL glue: not tested. This part has glue faces (a split model): give --glue-with PARTNER.npz ... "
                                         "(RULES 5.14 / 5.14c), or --not-split with the reason in the print notes."))
    with ThreadPoolExecutor(3) as ex:
        res += list(ex.map(lambda c: run(*c, out), first))
        shutil.copy(a.ready, sl / "sliced.3mf"); g = sl / "plate_1.gcode"; jobs = []
        if g.is_file():
            jobs.append(("fragile_gate", [PY, S / "fragile_gate.py", a.ready, "-o", out / "fg", "--gcode-dir", sl, "--tilt-x", a.tilt, "--vox", .15, *(["--box", *a.fragile_box] if a.fragile_box else [])]))
            jobs.append(("support_touch", [PY, S / "qa/support_touch.py", a.npz, g, a.tilt, *sum((["--box", b] for b in a.touch_box), [])]))
            if a.heads: jobs.append(("readback", [PY, S / "qa/readback.py", a.ready, a.npz, "--tilt", a.tilt, "--heads", a.heads, "--as", a.al]))
        res += list(ex.map(lambda c: run(*c, out), jobs))
    for c in last: res.append(run(*c, out))
    keep = ("RESULT", "PASS", "FAIL", "pause", "PAUSE", "printing time", "filament used", "face mm2", "touched", "wrong colour", "supports:", "layers ", "way out", "free directions", "NOT TESTED", "overlap", "p95", "result")
    for n, ok, dt, txt in res:
        print(f"== {n:14s} {'PASS' if ok else 'FAIL'}  {dt:5.0f} s")
        for ln in txt.splitlines():
            if any(k in ln for k in keep): print("    " + ln.strip()[:220])
    bad = [n for n, ok, *_ in res if not ok]
    print(f"ALL {'PASS' if not bad else 'FAIL: ' + ', '.join(bad)}  in {time.time() - t0:.0f} s (one after another it was {sum(r[2] for r in res):.0f} s)")
    return 1 if bad else 0


if __name__ == "__main__": sys.exit(main())
