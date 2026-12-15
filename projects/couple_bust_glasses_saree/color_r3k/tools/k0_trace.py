"""k0_trace.py IN.npz WHO OUT.pkl [exclude.npy]: cache the eye_opening traces (both eyes) for exploration."""
import sys, json, pickle
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "scripts"))
import eye_opening as EO
J = Path(__file__).resolve().parents[2]
V, F, L, z = EO.load_mesh(sys.argv[1]); fr = json.load(open(J / "color_r1/work/frames.json"))[sys.argv[2]]
keep = None
if len(sys.argv) > 4: keep = ~np.load(sys.argv[4]).astype(bool)
tr = EO.trace_person(V, F, fr, keep=keep, log=print)
pickle.dump(dict(tr=tr, L=L), open(sys.argv[3], "wb"))
for k, t in tr.items(): print(k, t["W"], t["H"], t["ppm"], t["s"], t["O"].shape, t["frame"]["eye"])
