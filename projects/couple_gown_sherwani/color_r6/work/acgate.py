"""The gate's autocheck step on a working npz (same call and the same declared.json logic as fig.py gate):
autocheck.py part.npz --palette --report --sheet --kinds island,strand,jaggy,contact --protect (npz protect).
usage: acgate.py part.npz outdir  ->  prints the leaks >= 0.5 mm2 (island / contact / strand) and which are declared"""
import json, subprocess, sys, time
from pathlib import Path
import numpy as np

ROOT = Path(r"C:\Users\tejas\Documents\figurines")
PY = r"C:\Users\tejas\.venvs\e3d\Scripts\python.exe"
HEX = ["#E6BAA8", "#0E0E10", "#FFFFFF", "#FFCC33", "#854C83"]
zf, od = Path(sys.argv[1]), Path(sys.argv[2]); od.mkdir(parents=True, exist_ok=True)
name = zf.stem
pal = od / "palette.json"; pal.write_text(json.dumps({"palette": HEX}))
with np.load(zf) as z:
    pp = od / f"{name}_protect.npy"; np.save(pp, np.asarray(z["protect"], bool).ravel())
rep = od / f"{name}_autocheck.json"; rep.unlink(missing_ok=True)
t = time.time()
r = subprocess.run([PY, str(ROOT / "scripts/autocheck.py"), str(zf), "--palette", str(pal), "--report", str(rep),
                    "--sheet", str(od / f"{name}_autocheck"), "--kinds", "island,strand,jaggy,contact",
                    "--protect", str(pp)], capture_output=True, text=True)
found = json.loads(rep.read_text())["rounds"][0]
regs = json.loads((ROOT / "projects/couple_gown_sherwani/declared.json").read_text()).get("designed", [])
big = [f for f in found if f["kind"] in ("island", "contact", "strand") and f["area_mm2"] >= 0.5]
nleak = 0
for f in big:
    for rg in regs:
        if f["kind"] in rg.get("kinds", ["island"]) and \
                sum((p - q) ** 2 for p, q in zip(f["at"], rg["at"])) ** 0.5 <= float(rg["radius"]):
            f["declared"] = rg.get("id", "designed"); break
    nleak += "declared" not in f
    print(("  declared " + f["declared"]) if "declared" in f else "  LEAK", f)
print(f"{name}: {len(found)} findings, {nleak} leaks >= 0.5 mm2, {len(big) - nleak} declared  ({time.time() - t:.0f} s, rc {r.returncode})")
