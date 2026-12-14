"""q3 hair: seeds for q_hair.py on the skin-on-hair-clay wedges found by the adopted ChatGPT check (q3_hairlist.py):
hair seed = the flagged face nearest each wedge's centroid (and its two farthest flagged faces from the hair edge),
skin seeds = front-most bride faces at fixed (u, v) on the smooth temple / forehead next to it; view = bride normal
turned YAW deg toward the temple.  usage: q3_seeds.py IN.npz flag.npy OUT.json"""
import sys, json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import j_common as jc
z = np.load(sys.argv[1]); fl = np.load(sys.argv[2]).astype(bool)
V = z["v"].astype(float); F = z["f"].astype(np.int64); per = z["person"]
o, R, U, N, _ = jc._frame("bride")
c = V[F].mean(1); q = c - o; u, v, n = q @ R, q @ U, q @ N
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
sel = np.flatnonzero(fl)
M = coo_matrix((np.ones(3 * len(sel)), (np.repeat(np.arange(len(sel)), 3), F[sel].ravel())), shape=(len(sel), len(V))).tocsr()
nc, cp = connected_components(M @ M.T, directed=False); ca = np.bincount(cp, A[sel], nc)
SKIN_UV = {"l": [(-5.6, 2.6), (-5.4, 4.2), (-6.4, 1.0)], "r": [(5.9, 2.4), (5.6, 4.0), (6.6, 0.9)]}
YAW = 55.0
out = {}
for i in np.argsort(-ca)[:2]:
    k = sel[cp == i]; s = "l" if u[k].mean() < 0 else "r"; sg = -1 if s == "l" else 1
    w = A[k]; p = (c[k] * w[:, None]).sum(0) / w.sum()
    f0 = k[np.argmin(np.linalg.norm(c[k] - p, axis=1))]
    th = np.radians(YAW); nd = np.cos(th) * N + sg * np.sin(th) * R; nd /= np.linalg.norm(nd)
    hair = [c[f0]]
    skin = []
    for su, sv in SKIN_UV[s]:
        for rr in (0.15, 0.3, 0.6, 1.0):     # nearest skin, front-most along the view
            kk = np.flatnonzero((per == 1) & (np.abs(u - su) < rr) & (np.abs(v - sv) < rr) & (z["l"] == 0) & (n > -8))
            if len(kk): break
        skin.append(c[kk[np.argmax(c[kk] @ nd)]])
        print("  skin seed", s, (su, sv), "-> u %.2f v %.2f" % (u[kk].mean(), v[kk].mean()))
    out[s] = {"at": c[f0].round(4).tolist(), "n": nd.round(6).tolist(), "hair": [x.round(4).tolist() for x in hair],
              "skin": [x.round(4).tolist() for x in skin], "wedge_mm2": round(float(ca[i]), 3),
              "wedge_uv": [round(float(u[k] @ w / w.sum()), 2), round(float(v[k] @ w / w.sum()), 2)]}
    print(s, out[s]["wedge_mm2"], out[s]["wedge_uv"], "hair seed u %.2f v %.2f" % (u[f0], v[f0]))
json.dump(out, open(sys.argv[3], "w"), indent=1)
