import sys, numpy as np, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))
import r6, speed
d = r6.load("out/bride.npz"); V, F, L, P = d["v"], d["f"], d["l"], d["protect"]
cen, nrm, ar = speed.face_geometry(V, F)
m = P & (L == r6.WHITE) & (cen[:, 2] > 88)
comp, n = r6.components(F, m); idx = np.flatnonzero(m)
sz = np.bincount(comp[idx], ar[idx], n)
for k in np.argsort(-sz)[:10]:
    q = idx[comp[idx] == k]
    nn = (nrm[q] * ar[q, None]).sum(0); nn /= np.linalg.norm(nn)
    print(k, round(sz[k], 2), "c", cen[q].mean(0).round(2), "n", nn.round(3))
