"""r1d G9: the sweep (edges/sweep_f_groom #15) found his EAR outline ragged seen from behind: g6_revert mapped r1c labels
by the shared Tripo 'src' id, and r1c had cut those triangles along its smooth ear / hairline contour, so one src carried
two labels and the revert painted whole sub-triangles with whichever came last (sawtooth).  Here every head face that
g2's window clean must not touch (behind the eye plane h < DEPTH or lateral |a+0.22| > AOUT, not designed/prot, not
fill) takes r1c's label of the r1c face that CONTAINS its centroid (nearest r1c centroid within 0.05 mm, else the
nearest face's label), for skin/black only -> the r1c ear and hairline come back exactly.
usage: g9_head.py in.npz in_prot.npy r1c_final.npz out.npz"""
import sys, os, json
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1d  # noqa
DEPTH = float(os.environ.get("DEPTH", -2.0)); AOUT = float(os.environ.get("AOUT", 6.6))
z = r1d.load(sys.argv[1], "groom"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
prot = np.load(sys.argv[2]).astype(bool); src = z["src"].astype(np.int64); cap = z["cap"].astype(bool)
r = r1d.load(sys.argv[3], "groom"); RV = r["V"]; RF = r["f"].astype(np.int64); RL = r["l"].astype(np.int64)
o, eu, ev, en, D = r1d.frame("groom")
C = V[F].mean(1); h = (C - o) @ en; a_ = (C - o) @ eu
zc = C[:, 2]
head = zc > 176.0
cand = head & ~prot & ~cap & (src >= 0) & np.isin(L, [0, 1]) & ((h < DEPTH) | (np.abs(a_ + 0.22) > AOUT))
RC = RV[RF].mean(1); rsel = np.flatnonzero(RC[:, 2] > 174.0)
# point-in-triangle by barycentric test over the k nearest r1c faces
tree = cKDTree(RC[rsel]); qi = np.flatnonzero(cand)
dd, jj = tree.query(C[qi], k=8)
lab = RL[rsel[jj[:, 0]]].copy()
best = np.full(len(qi), np.inf)
for k in range(8):
    t = rsel[jj[:, k]]; A0, B0, C0 = RV[RF[t, 0]], RV[RF[t, 1]], RV[RF[t, 2]]
    n = np.cross(B0 - A0, C0 - A0); nn = np.linalg.norm(n, axis=1, keepdims=True); n = n / np.maximum(nn, 1e-12)
    P = C[qi]; dist = np.abs(((P - A0) * n).sum(1)); Pp = P - ((P - A0) * n).sum(1)[:, None] * n
    def bc(P_, A_, B_, C_):
        v0, v1, v2 = B_ - A_, C_ - A_, P_ - A_
        d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
        den = np.maximum(d00 * d11 - d01 * d01, 1e-18); vv = (d11 * d20 - d01 * d21) / den; ww = (d00 * d21 - d01 * d20) / den
        return np.minimum(np.minimum(1 - vv - ww, vv), ww)
    inside = bc(Pp, A0, B0, C0) > -1e-4
    score = np.where(inside, dist, np.inf)
    better = score < best; best[better] = score[better]; lab[better] = RL[t[better]]
lab_ok = np.isin(lab, [0, 1])
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
ch = qi[lab_ok & (lab != L[qi])]
newl = lab[lab_ok & (lab != L[qi])]
L[ch] = newl
info = {"candidates": int(len(qi)), "inside_hit": int(np.isfinite(best).sum()), "changed_faces": int(len(ch)),
        "changed_mm2": round(float(A[ch].sum()), 3), "to_skin_mm2": round(float(A[ch][newl == 0].sum()), 3),
        "to_black_mm2": round(float(A[ch][newl == 1].sum()), 3)}
z["l"] = L.astype(np.int16)
r1d.save(sys.argv[4], z, "groom"); np.save(sys.argv[4].replace(".npz", "_prot.npy"), prot)
json.dump(info, open(sys.argv[4] + ".json", "w")); print(info)
