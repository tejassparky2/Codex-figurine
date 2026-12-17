"""ready_checks.py READY.3mf --npz MESH.npz --out DIR [--expect Z:HEAD ...] [--tilt T] [--heads "..." --as 6=4] [--fragile-box ...] [--touch-box name=x0,x1,y0,y1,z0,z1 ...]

Every check a READY file needs, run side by side instead of one after another (owner 2026-12-18: speed up like our own render engine):
  round 1 (together): verify_3mf (opens the file two independent ways)  |  check_ready (slices in Orca: pauses, layers, times)
  round 2 (together, on that slice): fragile_gate (supports on thin parts)  |  support_touch (supports on faces)  |  readback (colours that really print)
Same scripts, same answers; one table at the end with the time of each.  Exit 1 if any check fails."""
import argparse, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
PY, S = sys.executable, Path(__file__).resolve().parent


def run(name, cmd, out):
    t = time.time(); r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace")
    txt = r.stdout + r.stderr; (out / f"{name}.log").write_text(txt, encoding="utf-8")
    ok = r.returncode == 0 and "FAIL" not in txt.split("RESULT")[-1].upper().replace("FAILING", "").replace("0 FAIL", "") if name != "support_touch" else r.returncode == 0
    return name, ok, time.time() - t, txt


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("ready"); p.add_argument("--npz", required=True); p.add_argument("--out", required=True); p.add_argument("--expect", nargs="*", default=[]); p.add_argument("--tilt", type=float, default=0)
    p.add_argument("--heads"); p.add_argument("--as", dest="al", default=""); p.add_argument("--fragile-box", nargs="*", default=[]); p.add_argument("--touch-box", action="append", default=[]); a = p.parse_args()
    out = Path(a.out); sl = out / "slice"; sl.mkdir(parents=True, exist_ok=True); t0 = time.time(); res = []
    with ThreadPoolExecutor(3) as ex:
        res += list(ex.map(lambda c: run(*c, out), [("verify_3mf", [PY, S / "verify_3mf.py", a.ready]),
                                                    ("check_ready", [PY, S / "check_ready.py", a.ready, *(["--expect", *a.expect] if a.expect else []), "--out", sl])]))
        shutil.copy(a.ready, sl / "sliced.3mf"); g = sl / "plate_1.gcode"; jobs = []
        if g.is_file():
            jobs.append(("fragile_gate", [PY, S / "fragile_gate.py", a.ready, "-o", out / "fg", "--gcode-dir", sl, "--tilt-x", a.tilt, "--vox", .15, *(["--box", *a.fragile_box] if a.fragile_box else [])]))
            jobs.append(("support_touch", [PY, S / "qa/support_touch.py", a.npz, g, a.tilt, *sum((["--box", b] for b in a.touch_box), [])]))
            if a.heads: jobs.append(("readback", [PY, S / "qa/readback.py", a.ready, a.npz, "--tilt", a.tilt, "--heads", a.heads, "--as", a.al]))
        res += list(ex.map(lambda c: run(*c, out), jobs))
    keep = ("RESULT", "PASS", "FAIL", "pause", "PAUSE", "printing time", "filament used", "face mm2", "touched", "wrong colour", "supports:", "layers ")
    for n, ok, dt, txt in res:
        print(f"== {n:14s} {'PASS' if ok else 'FAIL'}  {dt:5.0f} s")
        for ln in txt.splitlines():
            if any(k in ln for k in keep): print("    " + ln.strip()[:220])
    bad = [n for n, ok, *_ in res if not ok]
    print(f"ALL {'PASS' if not bad else 'FAIL: ' + ', '.join(bad)}  in {time.time() - t0:.0f} s (one after another it was {sum(r[2] for r in res):.0f} s)")
    return 1 if bad else 0


if __name__ == "__main__": sys.exit(main())
