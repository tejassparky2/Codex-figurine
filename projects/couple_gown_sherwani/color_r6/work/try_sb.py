"""try the surface sideburn widening on a crop: try_sb.py in_dir out_dir g z0 z1 [X,Y,Z] [side x,y,z]"""
import sys; sys.path.insert(0, ".")
import time, shutil
from pathlib import Path
import numpy as np
import r6, crop, sideburn
ind, outd = Path(sys.argv[1]), Path(sys.argv[2]); outd.mkdir(parents=True, exist_ok=True)
g = float(sys.argv[3]); z0, z1 = float(sys.argv[4]), float(sys.argv[5])
seed = tuple(float(x) for x in sys.argv[6].split(",")) if len(sys.argv) > 6 else (15.02, -2.39, 100.08)
side = tuple(float(x) for x in sys.argv[7].split(",")) if len(sys.argv) > 7 else (1, -1, 0)
d = r6.load(ind / "groom.npz"); t = time.time(); box = {}
w0 = sideburn.front_widths(d, seed, 0, (z0, z1))
def fn(sub):
    s2, box["i"] = sideburn.widen(sub, seed, g, (z0, z1), side=side)
    return s2
d, _ = crop.on_crop(d, seed, 6.5, fn)
t1 = time.time() - t
w1 = sideburn.front_widths(d, seed, 0, (z0, z1))
for n, w in (("before", w0), ("after", w1)):
    m = w > 0
    print(f"front width {n}: median {np.median(w[m]):.3f} p10 {np.percentile(w[m], 10):.3f} min {w[m].min():.3f} "
          f"rows<0.44 {(w[m] < 0.44).mean() * 100:.0f}%")
r6.save(outd / "groom.npz", d); shutil.copy(ind / "bride.npz", outd / "bride.npz")
print("edges", r6.edge_stats(d["f"]), "faces", len(d["f"]), f"widen {t1:.1f} s")
