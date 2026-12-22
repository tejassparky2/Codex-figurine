import sys, numpy as np, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))
import r6, speed
t = time.time()
d = r6.load("out/bride.npz"); V, F, L, P = d["v"], d["f"], d["l"], d["protect"]
cen, nrm, ar = speed.face_geometry(V, F)
print("geom", round(time.time() - t, 2))
pi = np.flatnonzero(P)
comp, n = r6.components(F, P)
sz = np.bincount(comp[pi], ar[pi], n)
for k in np.argsort(-sz)[:6]:
    m = pi[comp[pi] == k]
    print(k, "area", round(sz[k], 1), "faces", len(m), "centre", cen[m].mean(0).round(2), "bbox", cen[m].min(0).round(1), cen[m].max(0).round(1))
    for lb in range(5):
        q = m[L[m] == lb]
        if len(q): print("   lab", lb, round(ar[q].sum(), 2), "mm2", "mean n", (nrm[q] * ar[q, None]).sum(0).round(2))
print("t", round(time.time() - t, 2))
