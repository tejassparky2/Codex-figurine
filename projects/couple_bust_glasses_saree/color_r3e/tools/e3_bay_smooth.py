"""r3e: proven csmooth.smooth_line on ONE crop round the filled chin bay (only the new black|skin edge there).
usage: e3_bay_smooth.py IN.npz GLASSES.npy OUT.npz X,Y,Z [R]"""
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "projects/couple_gown_sherwani/color_r6")); sys.path.insert(0, str(ROOT / "projects/couple_gown_sherwani/color_r8"))
import r6, crop, csmooth  # noqa: E402
z = dict(np.load(sys.argv[1])); gl = np.load(sys.argv[2]).astype(bool)
c = np.array([float(t) for t in sys.argv[4].split(",")]); r = float(sys.argv[5]) if len(sys.argv) > 5 else 2.5
d = {"v": z["v"].astype(np.float64), "f": z["f"].astype(np.int64), "l": z["l"].astype(np.int16),
     "cap": z["cap"].astype(bool), "src": np.arange(len(z["f"]), dtype=np.int64)}
d["protect"] = d["cap"] | gl | (d["l"] == 2)
def fn(sub):
    may = r6.ball(sub["v"], sub["f"], c, r)
    out, info = csmooth.smooth_line(sub, may, 1, 0, sigma=0.3, band=0.45, min_len=1.0, max_dev=0.35, artefact=0.05,
                                    name="bay", log=print)
    return out
d, _ = crop.on_crop(d, c, r + 2.5, fn)
sm = d["src"]
out = {k: z[k] for k in z if k not in ("v", "f", "l", "cap", "src")}
out.update(v=d["v"].astype(z["v"].dtype), f=d["f"].astype(z["f"].dtype), l=d["l"].astype(z["l"].dtype), cap=d["cap"], src=z["src"][sm])
np.savez(sys.argv[3], **out); np.save(sys.argv[3].replace(".npz", "_src.npy"), sm); print("faces", len(z["f"]), "->", len(d["f"]))
