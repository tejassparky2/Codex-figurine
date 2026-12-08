"""r1g: colour areas OUTSIDE her eye + brow boxes (the g_2_ball / g_3_specks boxes, face frame) must equal r1f.
Per label mm2 outside the boxes, before vs after, and the max difference.
usage: check_outside.py r1f.npz r1g.npz"""
import sys, os, json
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "color_r1e"))
import r1e  # noqa
o, eu, ev, en, _ = r1e.frame("bride")
out = {}
for tag, p in (("r1f", sys.argv[1]), ("r1g", sys.argv[2])):
    z = r1e.load(p, "bride"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
    C = V[F].mean(1); q = C - o; a, b, h = q @ eu, q @ ev, q @ en
    box = (((np.abs(a) > 1.2) & (np.abs(a) < 7.6) & (b > -1.7) & (b < 3.7)) & (h > -4.0))
    A = r1e.areas(V, F)
    out[tag] = {"outside_mm2": np.round(np.bincount(L[~box], A[~box], 6), 3).tolist(),
                "inside_mm2": np.round(np.bincount(L[box], A[box], 6), 3).tolist(), "faces": int(len(F))}
out["max_outside_diff_mm2"] = float(np.max(np.abs(np.array(out["r1f"]["outside_mm2"]) - np.array(out["r1g"]["outside_mm2"]))))
print(json.dumps(out, indent=1))
