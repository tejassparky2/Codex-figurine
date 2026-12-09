"""r1i (copy of color_r1h/h3_undeclared.py, as is): autocheck findings (color_r1/leaks.py run = the gate's autocheck settings) vs the job's declarations, the
way fig.py gate counts them.  usage: h3_undeclared.py"""
import sys, json
from pathlib import Path
H = Path(__file__).resolve().parent; ROOT = H.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import fig
DECL = {"groom": ROOT / "projects/couple_green_saree/color_r1e/declared_autocheck_groom.json",
        "bride": ROOT / "projects/couple_green_saree/color_r1f/declared_autocheck_bride.json"}
out = {}
for who, df in DECL.items():
    regs = json.loads(df.read_text()).get("designed", [])
    found = json.loads((H / "check" / f"leaks_{who}" / "autocheck.json").read_text())["rounds"][0]
    big = [f for f in found if f["kind"] in fig.AUTOCHECK_FAIL_KINDS and f["area_mm2"] >= fig.AUTOCHECK_FAIL_MM2]
    dec, und = [], []
    for f in big:
        m = next((rg.get("id", "designed") for rg in regs if fig.matches_autocheck_declaration(f, rg)), None)
        (dec if m else und).append(m or {k: f[k] for k in ("kind", "area_mm2", "at") if k in f})
    out[who] = dict(findings=len(found), big=len(big), declared=dec, undeclared=und)
json.dump(out, open(H / "check" / "undeclared.json", "w"), indent=1)
print(json.dumps(out, indent=1))
