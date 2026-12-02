"""List colour islands per person (label, area, location, the colour around them) on printable labels."""
import sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, "../../../scripts")
import meshops
N = ["skin", "black", "white", "lblue", "silver", "brown", "red", "gold", "tan", "pink"]
P = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
lab_f = sys.argv[1] if len(sys.argv) > 1 else "labels.npy"
AMAX = float(sys.argv[2]) if len(sys.argv) > 2 else 80
z = np.load("printable.npz"); V = z["v"]; F = z["f"].astype(np.int64)
lab = np.load(lab_f).astype(int); person = np.load("person.npy"); c = V[F].mean(1)
nrm, area = meshops.face_normals_areas(V, F)
fa, fb, ev = meshops.face_adjacency(F, len(V)); EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
same = (lab[fa] == lab[fb]) & (person[fa] == person[fb])
n, cc = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F),) * 2), directed=False)
ca = np.bincount(cc, weights=area, minlength=n)
d = ~same & (person[fa] == person[fb])
B = coo_matrix((np.r_[EL[d], EL[d]], (np.r_[cc[fa[d]], cc[fb[d]]], np.r_[lab[fb[d]], lab[fa[d]]])), shape=(n, 10)).toarray()
first = np.full(n, -1); first[cc[::-1]] = np.arange(len(F))[::-1]
rows = []
for k in np.flatnonzero(ca < AMAX):
    i = first[k]
    if B[k].sum() == 0:
        continue
    nb = B[k].argmax(); share = B[k, nb] / B[k].sum()
    m = cc == k if ca[k] > 2 else None
    ctr = c[m].mean(0) if m is not None else c[i]
    rows.append((P[person[i]], N[lab[i]], ca[k], N[nb], share, ctr, nrm[i, 1]))
rows.sort(key=lambda r: (r[0], -r[2]))
tot = {}
for r in rows:
    tot.setdefault((r[0], r[1], r[3]), [0, 0.0]); tot[(r[0], r[1], r[3])][0] += 1; tot[(r[0], r[1], r[3])][1] += r[2]
print("islands < %.0f mm2 by person / colour / surrounded by:" % AMAX)
for (p, l, nb), (k, a) in sorted(tot.items(), key=lambda t: -t[1][1]):
    if a > 1:
        print(f"  {p:8s} {l:6s} in {nb:6s}: {k:4d} islands, {a:7.1f} mm2")
print("\nlargest islands (>= 3 mm2):")
for r in sorted(rows, key=lambda r: -r[2]):
    if r[2] >= 3:
        print(f"  {r[0]:8s} {r[1]:6s} {r[2]:6.1f} mm2 in {r[3]:6s} ({r[4]*100:3.0f}%) at x {r[5][0]:6.1f} y {r[5][1]:6.1f} z {r[5][2]:6.1f}")
