"""r1i i3: smooth the black/skin edge of the moustache tips (owner 2026-12-10 on the right tip: "This side jagged").
3D area-weighted majority filter: a face near a mouth corner is black when > 50 % of the face area within R mm
(neighbours with normals within 60 deg) is moustache black. Only skin <-> moustache black (kind 3) changes.
usage: i3_smooth_tips.py in.npz out.npz   env R (0.45) PASSES (2) RAD (4.5)"""
import sys, json, os
from pathlib import Path
HE = Path(__file__).resolve().parent
sys.path.insert(0, str(HE.parent / "color_r1"))
import numpy as np, job  # noqa
from scipy.spatial import cKDTree
src, dst = sys.argv[1], sys.argv[2]
R = float(os.environ.get("R", "0.45")); NP = int(os.environ.get("PASSES", "2")); RAD = float(os.environ.get("RAD", "4.5"))
NDOT = float(os.environ.get("NDOT", "0.5")); INW = float(os.environ.get("INW", "1.5")); BLO = float(os.environ.get("BLO", "3.0"))
z = dict(np.load(src)); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); K = z["kind"].astype(np.int64).copy()
h = job.head(); o, eu, ev = h["origin"], h["right"], h["up"]
SC = job.s0()["scale"]; mi = json.load(open(job.JOBD / "intake/measure.json"))["heads"]["person1"]
C = V[F].mean(1); q = C - o; a, b = q @ eu, q @ ev
N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = 0.5 * np.linalg.norm(N, axis=1); N /= 2 * A[:, None] + 1e-12
out = {}
for nm, key, sg in [t for t in (("img_left", "left_uv", -1), ("img_right", "right_uv", 1)) if t[0] in os.environ.get("SIDES", "img_left,img_right")]:
    cn = np.array(mi["mouth"][key]) * SC
    reg = (np.hypot(a - cn[0], b - cn[1]) < RAD) & (sg * (a - cn[0]) > -INW) & (b > cn[1] - BLO)
    pool = np.flatnonzero(np.hypot(a - cn[0], b - cn[1]) < RAD + 1.0)
    T = cKDTree(C[pool]); ri = np.flatnonzero(reg & ((L == 0) | ((L == 1) & (K == 3))))
    nb = T.query_ball_point(C[ri], R)
    ch_b = ch_s = 0.0
    for _ in range(NP):
        blk = (L == 1)
        newb = np.zeros(len(ri), bool)
        for j, (f, n) in enumerate(zip(ri, nb)):
            g = pool[n]; g = g[(N[g] @ N[f]) > NDOT]
            w = A[g]; newb[j] = (w * blk[g]).sum() > 0.5 * w.sum()
        tob = ri[newb & (L[ri] == 0)]; tos = ri[~newb & (L[ri] == 1)]
        L[tob] = 1; K[tob] = 3; L[tos] = 0; K[tos] = 0
        ch_b += A[tob].sum(); ch_s += A[tos].sum()
    out[nm] = {"faces": int(len(ri)), "to_black_mm2": round(float(ch_b), 3), "to_skin_mm2": round(float(ch_s), 3)}
z["l"] = L.astype(z["l"].dtype); z["kind"] = K.astype(z["kind"].dtype)
np.savez_compressed(dst, **z); print(json.dumps(out))
