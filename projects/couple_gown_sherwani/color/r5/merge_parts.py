"""merge the two 130 mm part npz into one whole-frame (150 mm) npz for view.py: v = (v - [0,0,DZ]) / (130/150)
usage: merge_parts.py parts_dir out.npz"""
import sys, numpy as np
from pathlib import Path
vs, fs, ls = [], [], []; n = 0
for nm in ("bride", "groom"):
    z = np.load(Path(sys.argv[1]) / (nm + ".npz")); vs.append((z["v"].astype(float) + [0, 0, 0.8667]) / (130 / 150))
    fs.append(z["f"].astype(np.int64) + n); ls.append(z["l"].astype(np.int16)); n += len(z["v"])
np.savez(sys.argv[2], v=np.concatenate(vs), f=np.concatenate(fs), l=np.concatenate(ls))
