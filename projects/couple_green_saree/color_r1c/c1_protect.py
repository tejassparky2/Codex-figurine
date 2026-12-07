"""r1c step 1: NARROW protect masks (designed faces only) for the r1b parts, per part, in the part's face order.
Designed = the soled model's protect (eye whites, irises, lash, brows, bindi, sindoor: carried by `src`) + his glasses'
fuse fill (new black faces, src < 0, not caps) + her nath (gold faces within 1.4 mm of the nath v2 bead centres).
NOT the whole heads (r1b s8 locked both heads, so no face leak could be fixed).
usage: c1_protect.py part.npz TURN_DEG out_protect.npy"""
import sys, json
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
R1 = H.parent / "color_r1"
src_npz, turn, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
z = np.load(src_npz); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]; s = z["src"]; cap = z["cap"]
pr = np.load(R1 / "work/soled.npz")["protect"].astype(bool)
m = np.zeros(len(F), bool); m[s >= 0] = pr[s[s >= 0]]
gl = (s < 0) & (L == 1) & ~cap
m |= gl
c_, s_ = np.cos(np.radians(turn)), np.sin(np.radians(turn))
R = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
cw = V[F].mean(1) @ R.T + np.array([0, 0, 1.0])
nc = np.asarray(json.load(open(R1 / "work/nath_v2.json"))["centres"], float)
d = np.min(np.linalg.norm(cw[:, None, :] - nc[None], axis=2), axis=1) if len(F) < 0 else None
from scipy.spatial import cKDTree
dd, _ = cKDTree(nc).query(cw, k=1)
nath = (dd < 1.4) & (L == 3)
m |= nath
np.save(out, m)
T = V[F]; A = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
print(json.dumps({"part": src_npz, "protect_faces": int(m.sum()), "protect_mm2": round(float(A[m].sum()), 2),
                  "glasses_fill": int(gl.sum()), "nath_faces": int(nath.sum()), "nath_mm2": round(float(A[nath].sum()), 2),
                  "by_label": np.bincount(L[m], minlength=6).tolist()}))
