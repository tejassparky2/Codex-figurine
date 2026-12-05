"""necklace ends (gate autocheck strands N1 / N2): fill the bead band solid on the mesh: a mode filter (gold | skin
majority) then smooth3d (gold vs skin, hair / protect held), on crops.  usage: try_neck.py in_dir out_dir it [r]"""
import sys; sys.path.insert(0, ".")
import time
from pathlib import Path
import numpy as np
import r6, crop, smooth3d
from s_hair import mode_filter

ind, outd = Path(sys.argv[1]), Path(sys.argv[2]); outd.mkdir(parents=True, exist_ok=True)
it = int(sys.argv[3]); R = float(sys.argv[4]) if len(sys.argv) > 4 else 2.0
mode_r = int(sys.argv[5]) if len(sys.argv) > 5 else 3
SP = {"N1": (-14.4, -3.5, 77.8), "N2": (-8.3, 2.1, 77.8)}
d = r6.load(ind / "bride.npz")
for nm, p in SP.items():
    t = time.time()

    def fn(sub, p=p):
        reg = r6.ball(sub["v"], sub["f"], p, R) & np.isin(sub["l"], [r6.GOLD, r6.SKIN])
        if mode_r:
            sub, _ = mode_filter(sub, reg, [r6.GOLD, r6.SKIN], rounds=mode_r)
        s2, info = smooth3d.smooth(sub, r6.ball(sub["v"], sub["f"], p, R), r6.GOLD, r6.SKIN, iters=it)
        V, F, L = s2["v"], s2["f"], s2["l"]
        L2 = r6.clean_specks(V, F, L, r6.ball(V, F, p, R), [r6.GOLD, r6.SKIN], 0.15, keep=s2["protect"] | s2["cap"])
        s2 = dict(s2); s2["l"] = L2
        return s2
    d, _ = crop.on_crop(d, p, R + 2.5, fn)
    print(nm, f"{time.time() - t:.1f} s")
r6.save(outd / "bride.npz", d)
import shutil; shutil.copy(ind / "groom.npz", outd / "groom.npz")
print("edges", r6.edge_stats(d["f"]), "faces", len(d["f"]))
