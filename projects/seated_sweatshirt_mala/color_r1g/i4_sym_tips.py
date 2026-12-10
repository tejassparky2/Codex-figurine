"""r1i i4: symmetric, smooth moustache tips (owner 2026-12-10: "Still color jagged just follow opposite side").
Black indicator on vertices -> Gaussian smoothing in 3D (SIG mm) -> mirrored across the mouth centre in the head frame
(a' = 2*a_c - a) and averaged with the other side -> conforming cut on the 0.5 level -> faces in the tip regions are
labelled from the cut (smooth edge, same shape both sides). Only skin <-> moustache black (kind 3) changes.
usage: i4_sym_tips.py in.npz out.npz   env SIG (0.35) RAD (4.2) INW (1.5) BLO (3.0) LEV (0.5)"""
import sys, json, os
from pathlib import Path
HE = Path(__file__).resolve().parent
sys.path.insert(0, str(HE.parent / "color_r1"))
import numpy as np, job  # noqa
sys.path.insert(0, str(job.H.parent.parent.parent))
from pipeline import conforming_cut as CC  # noqa
from scipy.spatial import cKDTree
src, dst = sys.argv[1], sys.argv[2]
SIG = float(os.environ.get("SIG", "0.35")); RAD = float(os.environ.get("RAD", "4.2")); INW = float(os.environ.get("INW", "1.5"))
BLO = float(os.environ.get("BLO", "3.0")); LEV = float(os.environ.get("LEV", "0.5"))
z = dict(np.load(src)); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); K = z["kind"].astype(np.int64)
h = job.head(); o, eu, ev, en = h["origin"], h["right"], h["up"], h["normal"]
SC = job.s0()["scale"]; mi = json.load(open(job.JOBD / "intake/measure.json"))["heads"]["person1"]
mL = np.array(mi["mouth"]["left_uv"]) * SC; mR = np.array(mi["mouth"]["right_uv"]) * SC
ac = 0.5 * (mL[0] + mR[0])


def regmask(P):
    q = P - o; a, b = q @ eu, q @ ev; m = np.zeros(len(P), bool)
    for cn, sg in ((mL, -1), (mR, 1)):
        m |= (np.hypot(a - cn[0], b - cn[1]) < RAD) & (sg * (a - cn[0]) > -INW) & (b > cn[1] - BLO)
    return m


def near(P, extra):
    q = P - o; a, b = q @ eu, q @ ev; m = np.zeros(len(P), bool)
    for cn in (mL, mR):
        m |= np.hypot(a - cn[0], b - cn[1]) < RAD + extra
    return m


A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
C = V[F].mean(1)
pf = np.flatnonzero(near(C, 1.5)); blk = (L[pf] == 1).astype(float)
Tf = cKDTree(C[pf])
pv = np.flatnonzero(near(V, 1.0))
# smoothed black fraction at each vertex (area-weighted Gaussian)
nb = Tf.query_ball_point(V[pv], 2.5 * SIG)
b = np.empty(len(pv))
for j, n in enumerate(nb):
    n = np.asarray(n); d2 = ((C[pf[n]] - V[pv[j]]) ** 2).sum(1); w = A[pf[n]] * np.exp(-d2 / (2 * SIG ** 2))
    b[j] = (w * blk[n]).sum() / max(w.sum(), 1e-12)
# mirror
q = V[pv] - o; a_, b_, n_ = q @ eu, q @ ev, q @ en
Pm = o + (2 * ac - a_)[:, None] * eu + b_[:, None] * ev + n_[:, None] * en
Tv = cKDTree(V[pv]); dm, im = Tv.query(Pm)
COPY = os.environ.get("COPY", "")   # "left": image-right end = mirror of the image-left end (owner: "just follow opposite side")
bs = np.where(a_ > ac, b[im], b) if COPY == "left" else 0.5 * (b + b[im])
SIG2 = float(os.environ.get("SIG2", "0"))   # second smoothing of the (mirrored) field over the surface vertices
if SIG2 > 0:
    for _ in range(int(os.environ.get("NS2", "1"))):
        nb2 = Tv.query_ball_point(V[pv], 2.5 * SIG2); bs2 = np.empty(len(pv))
        for j, n in enumerate(nb2):
            n = np.asarray(n); w = np.exp(-((V[pv[n]] - V[pv[j]]) ** 2).sum(1) / (2 * SIG2 ** 2)); bs2[j] = (w * bs[n]).sum() / w.sum()
        bs = bs2
s = np.full(len(V), np.nan); s[pv] = LEV - bs
act = regmask(V); s[~act] = np.nan
fk = [k for k in z if k not in ("v", "f") and np.ndim(z[k]) >= 1 and len(z[k]) == len(F)]
V2, F2, arrs, ncut = CC.split(V, F, s, [z[k] for k in fk])
for k, arr in zip(fk, arrs): z[k] = arr
L2 = z["l"].astype(np.int64); K2 = z["kind"].astype(np.int64)
s2 = np.zeros(len(V2)); s2[:len(V)] = np.where(np.isfinite(s), s, 0.0)
fin = np.zeros(len(V2), bool); fin[:len(V)] = np.isfinite(s); fin[len(V):] = True
fm = s2[F2].mean(1); ok = fin[F2].all(1) & regmask(V2[F2].mean(1))
mine = (L2 == 0) | ((L2 == 1) & (K2 == 3))
tob = ok & mine & (fm < 0) & (L2 == 0); tos = ok & mine & (fm > 0) & (L2 == 1)
A2 = 0.5 * np.linalg.norm(np.cross(V2[F2[:, 1]] - V2[F2[:, 0]], V2[F2[:, 2]] - V2[F2[:, 0]]), axis=1)
L2[tob] = 1; K2[tob] = 3; L2[tos] = 0; K2[tos] = 0
z["l"] = L2.astype(z["l"].dtype); z["kind"] = K2.astype(z["kind"].dtype); z["v"] = V2.astype(z["v"].dtype); z["f"] = F2.astype(z["f"].dtype)
np.savez_compressed(dst, **z)
print(json.dumps({"mirror_dist_p50_p95": [round(float(np.percentile(dm, p)), 3) for p in (50, 95)], "cut_faces": int(ncut),
                  "faces": int(len(F2)), "to_black_mm2": round(float(A2[tob].sum()), 3), "to_skin_mm2": round(float(A2[tos].sum()), 3)}))
