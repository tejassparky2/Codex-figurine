"""autocheck both parts of a parts dir exactly like fig.py gate (kinds island,strand,jaggy,contact, protect mask,
declared.json regions); writes DIR/ac_<part>.json + a summary json."""
import sys, json, subprocess, numpy as np
from pathlib import Path
H = Path(__file__).resolve().parent.parent; ROOT = H.parents[3]; J = H.parents[1]
PY = sys.executable
pd = Path(sys.argv[1]).resolve(); outd = Path(sys.argv[2]).resolve(); outd.mkdir(parents=True, exist_ok=True)
regs = json.loads((J / "declared.json").read_text()).get("designed", [])
summ = {}
for part in ("bride", "groom"):
    zf = pd / f"{part}.npz"
    z = np.load(zf); pp = outd / f"{part}_protect.npy"; np.save(pp, np.asarray(z["protect"], bool).ravel())
    rep = outd / f"ac_{part}.json"; rep.unlink(missing_ok=True)
    r = subprocess.run([PY, str(ROOT / "scripts" / "autocheck.py"), str(zf), "--palette", str(J / "color" / "palette.json"),
                        "--report", str(rep), "--kinds", "island,strand,jaggy,contact", "--protect", str(pp)],
                       cwd=str(ROOT), capture_output=True, text=True)
    found = json.loads(rep.read_text())["rounds"][0]
    big = [f for f in found if f["kind"] in ("island", "contact", "strand") and f["area_mm2"] >= 0.5]
    for f in big:
        for rg in regs:
            if f["kind"] in rg.get("kinds", ["island"]) and sum((p - q) ** 2 for p, q in zip(f["at"], rg["at"])) ** 0.5 <= float(rg["radius"]):
                f["declared"] = rg.get("id"); break
    kinds = {}
    for f in found:
        kinds[f["kind"]] = kinds.get(f["kind"], 0) + 1
    summ[part] = dict(findings=len(found), by_kind=kinds, leaks_ge_0p5=len(big),
                      undeclared=[dict(kind=f["kind"], at=[round(x, 2) for x in f["at"]], mm2=round(f["area_mm2"], 3)) for f in big if "declared" not in f],
                      declared=[f["declared"] for f in big if "declared" in f], rc=r.returncode)
    print(part, json.dumps(summ[part]), flush=True)
(outd / "ac_summary.json").write_text(json.dumps(summ, indent=1))
