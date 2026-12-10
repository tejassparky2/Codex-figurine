"""color_r1f f5: the f1 relabel left 4 black slivers (0.0026 mm2 together, 90 faces) where the OLD iris circle met
the lid line (faces whose mean opening field is >= 0 were not relabelled, their neighbours turned white).  Every
eye (KIND 1) piece < 0.01 mm2 of any label takes the majority label of its edge neighbours.  Rewrites final_r1f.npz.
out: work/f5.json"""
import sys, json
from pathlib import Path
HF = Path(__file__).resolve().parent
sys.path.insert(0, str(HF.parent / "color_r1"))
import numpy as np, job, meshops  # noqa: E402,F401
from scipy.sparse import coo_matrix  # noqa: E402
from scipy.sparse.csgraph import connected_components  # noqa: E402

p = HF / "final_r1f.npz"; z = dict(np.load(p)); V = z["v"].astype(float); F = z["f"].astype(np.int64)
L = z["l"].astype(np.int64); K = z["kind"].astype(np.int64)
A = meshops.face_areas(V, F); fa, fb, _ = meshops.face_adjacency(F, len(V))
rep = []
for it in range(3):
    s = L[fa] == L[fb]
    n, comp = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(len(F),) * 2), directed=False)
    ca = np.bincount(comp, A, n); kk = np.bincount(comp, (K == 1).astype(float), n) > 0
    small = np.flatnonzero((ca < 0.01) & kk)
    if not len(small):
        break
    for i in small:
        m = comp == i; e1 = m[fa] & ~m[fb]; e2 = m[fb] & ~m[fa]
        nb = np.r_[L[fb[e1]], L[fa[e2]]]
        if not len(nb):
            continue
        new = int(np.bincount(nb).argmax()); rep.append({"from": int(L[m][0]), "to": new, "mm2": round(float(ca[i]), 5), "faces": int(m.sum())})
        L[m] = new
z["l"] = L.astype(np.uint8)
np.savez(p, **z)
json.dump(rep, open(HF / "work/f5.json", "w"), indent=1)
print(json.dumps(rep))
