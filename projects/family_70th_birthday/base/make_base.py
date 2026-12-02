"""Family 70th base, as in the original art (input/render_with_base.png): black wedge, sloped front with a plaque
"HAPPY 70TH BIRTHDAY MAA!" in white capitals.  The top carries a LOCATING POCKET for all 12 shoes, cut from the six
parts standing together exactly as in the model, so every person drops in at the right place, the right facing angle
and the same height (owner 2026-12-02: "each and everyone to glue correctly ... correct angles correct height").
Pocket 0.8 mm deep, 0.5 mm clearance round each shoe (feet outline up to 1.5 mm above the sole).
usage: python make_base.py [out_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from pipeline import basekit as BK  # noqa: E402

NAMES = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
out = Path(sys.argv[1]) if len(sys.argv) > 1 else H / "out"
out.mkdir(parents=True, exist_ok=True)
Vs, Fs, n = [], [], 0
for nm in NAMES:
    z = np.load(H.parent / "color" / "parts" / f"{nm}.npz")
    Vs.append(z["v"].astype(float)); Fs.append(z["f"].astype(np.int64) + n); n += len(z["v"])
V, F = np.vstack(Vs), np.vstack(Fs)
fit = BK.measure_fit(V, F)
(out / "fit.json").write_text(json.dumps(fit))
spec = dict(text=["HAPPY 70TH BIRTHDAY MAA!"], ordinal_superscript=False, pocket_depth_mm=0.8, pocket_clear_mm=0.5,
            colours=["Black", "Pure White", "Red"])
built = BK.build(fit, spec)
info = built["info"]
name = "Family70-base"
path = out / f"{name}-U1.3mf"
rb = BK.write_3mf(path, built, name=name)
info["file"], info["readback"] = str(path), rb
np.savez(out / "assembled.npz", bv=built["base"][0], bf=built["base"][1], pv=built["plaque_installed"],
         pf=built["plaque"][1], pl=built["plaque"][2], fig_off=np.array(info["figure_offset_mm"]))
(out / f"{name}.base.json").write_text(json.dumps(info, indent=1, ensure_ascii=False), encoding="utf-8")
(out / f"{name}.print-notes.txt").write_text(BK.notes(info, "Family 70th"), encoding="utf-8")
print(json.dumps({k: info[k] for k in info if k not in ("readback",)}, indent=1, ensure_ascii=False)[:2500])
print("read-back", rb)
