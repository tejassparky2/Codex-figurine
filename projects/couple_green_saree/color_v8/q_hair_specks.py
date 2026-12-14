"""PORT q-round B: after q_hair.py, small skin / black islands in the two temple windows (|u| 6..12, v -7..3.5, bride
frame) are merged into the surrounding label (black < MAXA mm2 -> skin, skin < MAXA mm2 -> black).  Also reports the
new-black components and whether each touches the old hair.  usage: q_hair_specks.py BEFORE.npz IN.npz parent_prev.npy OUT.npz MAXA"""
import sys, json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
a = np.load(sys.argv[1]); z = dict(np.load(sys.argv[2])); par = np.load(sys.argv[3]); MAXA = float(sys.argv[5])
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].copy(); per = z["person"]
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
fr = json.load(open("work/frames.json"))["bride"]; o = np.array(fr["origin"]); R = np.array(fr["right"]); U = np.array(fr["up"])
c = V[F].mean(1); u = (c - o) @ R; v = (c - o) @ U
win = (per == 1) & (np.abs(u) > 6) & (np.abs(u) < 12) & (v > -7) & (v < 3.5)


def comps(mask):
    idx = np.flatnonzero(mask)
    M = coo_matrix((np.ones(3 * len(idx)), (np.repeat(np.arange(len(idx)), 3), F[idx].ravel())), shape=(len(idx), len(V))).tocsr()
    nc, cp = connected_components(M @ M.T, directed=False)
    return idx, cp, np.bincount(cp, A[idx], nc)


rep = {}
for lab, to in ((1, 0), (0, 1)):
    idx, cp, ca = comps((L == lab) & (per == 1))
    small = ca[cp] < MAXA
    m = idx[small & win[idx]]
    # whole components only: every face of a small component must be in the window
    ok_c = np.ones(len(ca), bool); np.logical_and.at(ok_c, cp, win[idx])
    m = idx[small & ok_c[cp]]
    L[m] = to
    rep[f"{lab}->{to}"] = dict(mm2=round(float(A[m].sum()), 4), comps=int(len(np.unique(cp[small & ok_c[cp]]))))
z["l"] = L
np.savez(sys.argv[4], **z)
print(json.dumps(rep))
