"""Dad's arm that wraps behind grandma goes to grandma's part, cut by a plane square to the dad(+girl) -> grandma
slide direction D through P0; leftover fragments join their neighbour.  usage: python resplit_dad_arm.py x0"""
import sys
import numpy as np
from pathlib import Path
H = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(H.parents[2] / "scripts"))
import meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
x0 = float(sys.argv[1])
z = np.load(H / "whole/final_cut.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = np.asarray(z["l"]).astype(int)
c = V[F].mean(1); _, area = meshops.face_normals_areas(V, F)
fa, fb = meshops.face_adjacency(F, len(V))[:2]; n = len(F)
person = np.load(H / "whole/person_final_A.npy").astype(int)
orig = np.load(H / "person.npy").astype(int)[z["parent"]]
person[(orig == 2) & (person == 1)] = 2                     # undo earlier arm moves
d = np.array([-0.84, 0.38, 0.40]); d /= np.linalg.norm(d)
P0 = np.array([x0, 8.0, 88.0])
arm = (person == 2) & (c[:, 0] < x0 + 6) & (c[:, 2] > 76) & (c[:, 2] < 101) & (c[:, 1] > 0) & (((c - P0) @ d) > 0)
print(f"cut at x {x0}: {arm.sum()} faces, {area[arm].sum():.0f} mm2", {int(k): int(v) for k, v in zip(*np.unique(L[arm], return_counts=True))})
person[arm] = 1
for it in range(5):
    same = person[fa] == person[fb]
    _, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False)
    ca = np.bincount(comp, weights=area); moved = 0
    for p in range(6):
        cs = np.unique(comp[person == p])
        if len(cs) < 2: continue
        main = cs[np.argmax(ca[cs])]
        for k in cs:
            if k == main: continue
            fs = np.flatnonzero(comp == k); m = np.zeros(n, bool); m[fs] = True
            nb = np.r_[person[fb[m[fa] & ~same]], person[fa[m[fb] & ~same]]]
            if len(nb): person[fs] = np.bincount(nb, minlength=6).argmax(); moved += len(fs)
    if not moved: break
np.save(H / "whole/person_final_A.npy", person.astype(np.int8))
