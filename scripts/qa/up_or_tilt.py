"""Upright or tilted?  Slices the same model both ways with the owner's settings and prints one table: real hours, stops,
purge included grams, and how many mm2 of each head's FRONT the supports touch.  Owner 2026-12-18: "Always check upstairs
or tilted and report me".  Run it on EVERY model before its READY file; give him the table + the picture.
  up_or_tilt.py JOB.yaml MODEL.npz OUTDIR [--tilt -45] [--tilted plate_1.gcode] [--face NAME=x0,x1,y0,y1,z0,z1 ...] [--set key=value ...]
--tilted: reuse the slice of an existing tilted READY file.  Default face box = upper 36 % of the height, front half.
That box also catches hair, hands and sleeves and can MISS a leaning head (kick girl: 11 vs 31 mm2, but the picture showed supports
on her chin, nose and lip only when upright): always look at the pictures, or pass --face.  A 190 mm wide figure can fail to slice
until the wipe tower is moved (projects/martial_girl_kick/ready/set_tower.py), then rerun: an existing plate_1.gcode is reused."""
import argparse, json, re, subprocess, sys, zipfile
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / "scripts")); PY = sys.executable
from pause_time import read, real
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("job"); p.add_argument("model"); p.add_argument("out"); p.add_argument("--tilt", type=float, default=-45); p.add_argument("--tilted")
p.add_argument("--face", action="append", default=[]); p.add_argument("--set", action="append", default=[]); p.add_argument("--only", choices=("upright", "tilted"), help="one way only (a model with no pause plan the other way)"); a = p.parse_args()
out = Path(a.out); out.mkdir(parents=True, exist_ok=True); z = np.load(a.model); V = z["v"]; lo, hi = V.min(0), V.max(0)
box = a.face or ["faces=%.1f,%.1f,%.1f,%.1f,%.1f,%.1f" % (lo[0], hi[0], lo[1], (lo[1] + hi[1]) / 2, hi[2] - .36 * (hi[2] - lo[2]), hi[2])]
def run(*c):
    r = subprocess.run([str(x) for x in c], cwd=R, capture_output=True, text=True, encoding="utf8", errors="replace")
    if r.returncode: print(r.stdout[-1500:], r.stderr[-1500:]); sys.exit("FAILED: " + str(c[1]))
    return r.stdout
def build(t, d):
    if (d / "plate_1.gcode").exists(): print("reusing", d / "plate_1.gcode"); return d / "plate_1.gcode"
    d.mkdir(exist_ok=True); m = d / "m.npz"; np.savez(m, **{k: z[k] for k in z.files}); o = run(PY, "scripts/fig.py", "export", a.job, d, m, "--tilt", t, "--no-gate", "--prefix", "c")
    f = d / "c-m-U1.3mf"; pa = ["%.2f:%d" % (q, h) for q, h in json.load(open(str(f) + ".placement.json"))["pauses"]]
    run(PY, "projects/family_70th_birthday/color/tools_ac/tilt_project.py", f, "projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf", d / "t1.3mf", "--tilt-x", t, *(["--pause", *pa] if pa else []))
    run(PY, "projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py", d / "t1.3mf", d / "t2.3mf"); S = dict(s.split("=") for s in a.set); zi = zipfile.ZipFile(d / "t2.3mf")
    with zipfile.ZipFile(d / "f.3mf", "w", zipfile.ZIP_DEFLATED) as zo:
        for i in zi.infolist():
            b = zi.read(i.filename)
            if S and i.filename == "Metadata/project_settings.config": c = json.loads(b); c.update(S); k = c["different_settings_to_system"]; k[0] = ";".join(sorted(set(filter(None, k[0].split(";"))) | set(S))); b = json.dumps(c, indent=4).encode()
            zo.writestr(i, b)
    subprocess.run([r"C:\Program Files\Snapmaker_Orca\snapmaker-orca.exe", "--slice", "0", "--outputdir", str(d), str(d / "f.3mf")], capture_output=True); return d / "plate_1.gcode"
rows = []
for n, t, g in (("UPRIGHT", 0., None), ("TILTED", a.tilt, a.tilted)):
    if a.only and n.lower() != a.only: continue
    g = Path(g) if g else build(t, out / n.lower()); at, stops, tot = read(g); ch = max(v[1] for v in at.values())
    s = run(PY, "scripts/qa/support_touch.py", a.model, g, t, "--png", out / (n.lower() + ".png"), *sum((["--box", b] for b in box), []))
    w = re.search(r"filament used \[g\] = ([\d., ]+)", open(g, errors="ignore").read()); grams = sum(map(float, w[1].split(","))) if w else 0
    touch = [(l.split()[0], float(l.split()[2])) for l in s.splitlines() if l.startswith("  ")]; assert touch, s
    rows.append(dict(way=n, tilt=t, real_h=round(real(tot, ch)[0] / 60, 2), slicer_h=round(tot / 60, 2), stops=[(l, round(real(*at[l])[0] / 60, 2)) for l in stops], changes=ch, grams=round(grams, 1), support_on_front_mm2=dict(touch)))
    print(rows[-1], flush=True)
if a.only: json.dump(rows, open(out / "up_or_tilt.json", "w"), indent=1); sys.exit()
d = rows[1]["real_h"] - rows[0]["real_h"]; f = sum(rows[0]["support_on_front_mm2"].values()), sum(rows[1]["support_on_front_mm2"].values())
print("UPRIGHT saves %.1f h" % d if d > 0 else "TILTED saves %.1f h" % -d, "| supports on the faces: upright %.0f mm2, tilted %.0f mm2" % f)
json.dump(rows, open(out / "up_or_tilt.json", "w"), indent=1)
