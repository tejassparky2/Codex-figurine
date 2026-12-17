"""base_show.py OUT_PREFIX BASE_DIR --pal FIGURE_PALETTE(hex list or JOB.yaml) FIGURE.npz [more parts] [--base-pal "#0E0E10,#FFFFFF,#EFC13A"]
Picture of the figure standing on its base (fig.py base output: assembled.npz + figure_offset), front and 3/4, with quick_render.
The base and plaque labels come after the figure's colours.  2026-12-18."""
import argparse, subprocess, sys, numpy as np
from pathlib import Path
S = Path(__file__).resolve().parent; sys.path.insert(0, str(S)); import quick_render as Q
a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("out"); a.add_argument("base"); a.add_argument("figure", nargs="+"); a.add_argument("--pal", required=True); a.add_argument("--base-pal", default="#0E0E10,#FFFFFF,#EFC13A"); a.add_argument("--gold", type=int, default=6); a = a.parse_args()
pal = Q.palette(a.pal); n = len(pal); z = np.load(Path(a.base) / "assembled.npz"); off = z["fig_off"]; out = Path(a.out); tmp = []
bl = z["bl"] if "bl" in z.files else np.zeros(len(z["bf"]), int)
V, F, L = [z["bv"]], [z["bf"]], [bl + n]
if "pv" in z.files: V.append(z["pv"]); F.append(z["pf"] + len(z["bv"])); L.append(z["pl"] + n)
np.savez(str(out) + "_base.npz", v=np.vstack(V), f=np.vstack(F), l=np.concatenate(L).astype(np.int16)); tmp.append(str(out) + "_base.npz")
for i, p in enumerate(a.figure):
    q = dict(np.load(p)); keep = {k: q[k] for k in ("f", "l", "brush_gold") if k in q}; keep["v"] = q["v"] + off; np.savez(f"{out}_fig{i}.npz", **keep); tmp.append(f"{out}_fig{i}.npz")
r = subprocess.run([sys.executable, str(S / "quick_render.py"), str(out), *tmp, "--pal", ",".join(pal + a.base_pal.split(",")), "--gold", str(a.gold), "--shot", "front:0", "--shot", "three_q:-35", "--size", "1400x1600"])
for t in tmp: Path(t).unlink()
from PIL import Image
im = [Image.open(f"{out}_{k}.png").convert("RGB") for k in ("front", "three_q")]; W = Image.new("RGB", (sum(i.width for i in im), max(i.height for i in im)), "white"); x = 0
for i in im: W.paste(i, (x, 0)); x += i.width
W.save(f"{out}.jpg", quality=92); print("wrote", f"{out}.jpg")
