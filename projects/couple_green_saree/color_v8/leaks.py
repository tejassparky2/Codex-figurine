"""autocheck (the gate's settings: kinds island,strand,jaggy,contact; protect from the npz) on one part npz, then the
leaks >= 0.5 mm2 (the gate's fail size) listed in the WORKING frame (turn undone, +1 mm z for the soled parts), with
the region they fall in, so a fix can be aimed.  usage: leaks.py part.npz TURN_DEG out_dir [--skip-run]"""
import sys, json, subprocess
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
ROOT = H.parents[2]
PY = r"C:\Users\tejas\.venvs\e3d\Scripts\python.exe"
N = ["skin", "black", "white", "gold", "green", "red"]
npz, turn, out = sys.argv[1], float(sys.argv[2]), Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
rep = out / "autocheck.json"
if "--skip-run" not in sys.argv:
    pal = out / "palette.json"
    pal.write_text(json.dumps({"palette": ["#E6BAA8", "#0E0E10", "#FFFFFF", "#FFCC33", "#00B51B", "#BB1D11"]}))
    z = np.load(npz); extra = []
    if "protect" in z.files:
        np.save(out / "protect.npy", np.asarray(z["protect"], bool)); extra = ["--protect", str(out / "protect.npy")]
    rep.unlink(missing_ok=True)
    subprocess.run([PY, str(ROOT / "scripts/autocheck.py"), npz, "--palette", str(pal), "--report", str(rep),
                    "--sheet", str(out / "sheet"), "--kinds", "island,strand,jaggy,contact"] + extra, check=False)
found = json.loads(rep.read_text())["rounds"][0]
c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
fr = json.load(open(H / "work/frames.json"))
big = [f for f in found if f["kind"] in ("island", "strand", "contact") and f["area_mm2"] >= 0.5]
rows = []
for f in big:
    w = np.asarray(f["at"], float) @ R.T + np.array([0, 0, 1.0])
    reg = f"z{w[2]:.0f}"
    for who, h in fr.items():
        q = w - np.asarray(h["origin"]); a, b = q @ np.asarray(h["right"]), q @ np.asarray(h["up"])
        if abs(a) < 12 and -12 < b < 8 and abs(q @ np.asarray(h["normal"])) < 12:
            reg = f"{who} face a{a:+.1f} b{b:+.1f}"
    rows.append(dict(kind=f["kind"], frm=N[f["from"]], to=N[f["to"]], mm2=round(f["area_mm2"], 2), note=f["note"],
                     view=f["view"], working=np.round(w, 1).tolist(), region=reg))
rows.sort(key=lambda r: -r["working"][2])
print(f"{len(found)} findings, {len(big)} leaks >= 0.5 mm2 (kinds island/strand/contact)")
for r in rows:
    print(f"  {r['kind']:6s} {r['frm']:>5s}->{r['to']:<5s} {r['mm2']:5.2f} {r['note'][:24]:24s} {r['working']} {r['region']}")
json.dump(rows, open(out / "leaks.json", "w"), indent=1)
