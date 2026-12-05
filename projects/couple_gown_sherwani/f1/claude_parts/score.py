"""Fixtures on a parts dir vs the fast_b0 baseline: prints every fixture whose status changed + the totals.
usage: score.py parts_dir [baseline_report.json]"""
import sys, json, subprocess
from pathlib import Path
H = Path(__file__).resolve().parent; ROOT = H.parents[3]; J = H.parents[1]
PY = r"C:\Users\tejas\.venvs\e3d\Scripts\python.exe"
pd = Path(sys.argv[1]).resolve(); base = Path(sys.argv[2]) if len(sys.argv) > 2 else J / "f1" / "fast_b0" / "circles_npz.json"
rep = pd / "circles_npz.json"
subprocess.run([PY, str(ROOT / "scripts" / "circles.py"), "check", str(pd / "bride.npz"), str(pd / "groom.npz"),
                "--palette", str(J / "color" / "palette.json"), "--circles", str(J / "circles.json"), "--report", str(rep)],
               stdout=open(pd / "circles_npz.txt", "w"), cwd=ROOT)
a = {r["id"]: r for r in json.loads(base.read_text())["rows"]}
b = {r["id"]: r for r in json.loads(rep.read_text())["rows"]}
WATCH = ["r5.G9", "r5.B5", "r5.B1 earring", "r5.B3", "r5.N5", "r5.N6", "r5.S6", "r6.B5", "r6.B6", "r6.G7"]
for k in b:
    tag = "*" if any(k.startswith(w) for w in WATCH) else " "
    if a[k]["status"] != b[k]["status"] or tag == "*":
        print(f"{tag} {a[k]['status']:4s} -> {b[k]['status']:4s}  {k:<40s} {b[k]['detail'][:110]}")
na = sum(r["status"] == "PASS" for r in a.values()); nb = sum(r["status"] == "PASS" for r in b.values())
print(f"PASS {na} -> {nb} of {len(b)}")
