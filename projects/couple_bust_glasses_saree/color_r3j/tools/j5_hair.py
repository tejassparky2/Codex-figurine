"""r3j hairline circle 3 (bride): the hair / forehead edge on the OUTER edge of the sculpted temple strands, so no strand is skin.
r3i drew a line across the strands (face_gate hair_wall_rim 1.004 + 0.5 mm2 = the pale strands left of it) and ended it in a
0.5 mm notch; here one spline from the parting to the temple, cut into the triangles.  Camera yaw 40 (between hero and face).
usage: j5_hair.py IN.npz OUT.npz"""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); import j1_probe as j
import beard_outline as bo
LINE = [(21.75, 106.15), (22.3, 105.7), (23.1, 105.28), (23.9, 104.95), (24.55, 104.55), (24.95, 103.95), (25.02, 103.2), (25.05, 102.4), (25.22, 101.6), (25.65, 100.85), (26.3, 100.2), (27.1, 99.72),
        (27.9, 99.28), (28.5, 98.75), (28.85, 98.05), (29.1, 97.3), (29.5, 96.55), (30.05, 95.85), (30.7, 95.2), (31.3, 94.62)]
# the r3i line below that (0.4 mm off the strands, ending in a notch at the sideburn) -> the strand edge, camera yaw 20
LOW = [(25.75, 95.42), (26.4, 95.0), (27.2, 94.5), (28.2, 93.8), (29.1, 93.15), (29.9, 92.65), (30.6, 92.15), (31.1, 91.5), (31.38, 90.8), (31.5, 90.1), (31.7, 89.3), (32.05, 88.6), (32.35, 88.05)]


def bands(line, w_hair, w_skin, n_end=60):
    e = bo.spline(line); t = np.gradient(e, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); nl = np.stack([-t[:, 1], t[:, 0]], 1)   # left of travel = hair side
    f = lambda w: np.r_[np.linspace(.4, w, n_end), np.full(len(e) - 2 * n_end, w), np.linspace(w, .4, n_end)][:, None]
    return np.vstack([e, (e + nl * f(w_hair))[::-1]]).tolist(), np.vstack([e, (e - nl * f(w_skin))[::-1]]).tolist()


z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64)
arr = {k: z[k] for k in ("l", "cap", "brush_gold")}; info = {}; V2, F2 = V, F
for nm, cam, win, line, wh, ws in (("c3", "40,0", [18, 36, 91, 109], LINE, 3.4, 0.7), ("c3_low", "20,0", [22, 37, 84, 99], LOW, 0.9, 0.7)):
    h, s = bands(line, wh, ws)
    spec = {"camera": j.cam_of(cam), "window": win, "ppm": 60, "reach": 0.5, "regions": [
        {"name": nm + "_hair", "from": 0, "to": 1, "reach": 0.35, "polygon": h, "cut": True, "cut_band": 0.6},
        {"name": nm + "_skin", "from": 1, "to": 0, "reach": 0.08, "polygon": s}]}
    V2, F2, arr, info[nm], regs, ras = bo.apply_cut(V2, F2, arr, spec)
z.update(arr); z["v"] = V2; z["f"] = F2.astype(np.int32); np.savez(sys.argv[2], **z)
ed = np.sort(np.vstack([F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]]), 1); _, n = np.unique(ed[:, 0].astype(np.int64) * (len(V2) + 1) + ed[:, 1], return_counts=True)
info["bad_edges"] = int((n != 2).sum()); json.dump(info, open(sys.argv[2] + ".json", "w"), indent=1); print("faces", len(F2), "bad edges", info["bad_edges"])
