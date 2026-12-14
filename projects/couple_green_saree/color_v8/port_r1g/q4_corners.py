"""q4: eye corners from q_measure's crease maps: the eyeball interior = the low-crease component (cr < T) round each
eye centre (frames.json eye_*_3d), inside the inner crease ring (lid margins); corners = interior tips + PAD mm along a,
corner b = interior centreline b at the tip, lo = interior lowest b.  usage: q4_corners.py maps.npz who [T PAD]"""
import sys, json
import numpy as np
from scipy import ndimage as ndi
from pathlib import Path
V8 = Path(__file__).resolve().parents[1]
m = np.load(sys.argv[1]); who = sys.argv[2]; T = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
PAD = float(sys.argv[4]) if len(sys.argv) > 4 else 0.2
fr = json.load(open(V8 / "work" / "frames.json"))[who]
o, R, U = (np.asarray(fr[k], float) for k in ("origin", "right", "up"))
A2, B2, cr, fid = m["A2"], m["B2"], m["cr"], m["fid"]
low = (cr < T) & (fid >= 0)
lb, n = ndi.label(low)
out = {}
for k, key in (("l", "eye_l_3d"), ("r", "eye_r_3d")):
    p = np.asarray(fr[key]) - o; a0, b0 = p @ R, p @ U
    i, j = np.unravel_index(np.argmin((A2 - a0) ** 2 + (B2 - b0) ** 2), A2.shape)
    c = lb == lb[i, j]
    a, b = A2[c], B2[c]
    ai, ao = (a.max(), a.min()) if a0 < 0 else (a.min(), a.max())       # inner = toward the nose (|a| small)
    sg = np.sign(ao - ai)
    bi = float(np.median(b[np.abs(a - ai) < 0.08])); bo = float(np.median(b[np.abs(a - ao) < 0.08]))
    out[k] = [round(float(ai - sg * PAD), 2), round(bi, 2), round(float(ao + sg * PAD), 2), round(bo, 2), round(float(b.min()), 2)]
    print(k, "centre a %.2f b %.2f | interior %.2f mm2, a %.2f..%.2f, b %.2f..%.2f" % (a0, b0, c.sum() / 6400, a.min(), a.max(), b.min(), b.max()))
print(json.dumps(out))
