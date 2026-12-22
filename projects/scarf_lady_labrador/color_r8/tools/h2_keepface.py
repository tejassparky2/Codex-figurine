"""h2_keepface.py BEFORE.npz AFTER.npz OUT.npz : keep AFTER's labels only outside the face-feature box (her face frame: -9.5 < u < 10.6 and
v < 5.8 = eyes, lids, brows, nose, mouth): inside it the BEFORE labels come back (same triangles required).  Prints what was kept / reverted."""
import sys, numpy as np, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fgrid
a = np.load(sys.argv[1]); b = dict(np.load(sys.argv[2])); assert len(a["f"]) == len(b["f"]) and np.array_equal(a["f"], b["f"])
o, eu, ev, en = fgrid.frame(); C = b["v"][b["f"]].mean(1) - o; u = C @ eu; v = C @ ev
face = (u > -9.5) & (u < 10.6) & (v < 5.8)
ch = a["l"] != b["l"]; A = 0.5 * np.linalg.norm(np.cross(b["v"][b["f"][:, 1]] - b["v"][b["f"][:, 0]], b["v"][b["f"][:, 2]] - b["v"][b["f"][:, 0]]), axis=1)
rv = ch & face; b["l"] = np.where(rv, a["l"], b["l"])
print(f"changed {ch.sum()} faces {A[ch].sum():.3f} mm2; reverted in the face box {rv.sum()} faces {A[rv].sum():.3f} mm2; kept {A[ch & ~face].sum():.3f} mm2")
np.savez(sys.argv[3], **b)
