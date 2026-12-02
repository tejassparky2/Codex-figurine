"""write final_r14.npz (v, f, l, parent) + protect_r14.npy (designed faces: eyes, brows, teeth, frames) + sanity."""
import numpy as np, geo
import sys
SRC = sys.argv[1] if len(sys.argv) > 1 else "out/s7.npz"; DST = sys.argv[2] if len(sys.argv) > 2 else "final_r14.npz"; PROT = sys.argv[3] if len(sys.argv) > 3 else "protect_r14.npy"
z = np.load(SRC); V, F, L, par = z["v"], z["f"], z["l"], z["parent"]
per = geo.person_of(par)
from s6_finish import despeck
L = despeck(V, F, L.astype(np.int16), per, np.zeros(len(F), bool), 0.06).astype(np.uint8)
L = despeck(V, F, L.astype(np.int16), per, np.zeros(len(F), bool), 0.35, labels=[0, 1, 2]).astype(np.uint8)   # skin dots between lash teeth etc.   # cut slivers, also inside the drawn features
OWN = {0: [0, 1, 2, 3, 4], 1: [0, 1, 2, 4, 6, 7], 2: [0, 1, 2, 8], 3: [0, 1, 2, 5, 9], 4: [0, 1, 2, 5, 6], 5: [0, 1, 2, 3, 8]}
N, A = geo.normals(V, F)
for p in range(6):
    m = per == p; bad = m & ~np.isin(L, OWN[p])
    print(geo.NAMES[p], "colours", np.unique(L[m]).tolist(), "not owned mm2", round(float(A[bad].sum()), 2), np.unique(L[bad]).tolist())
# watertight check: every edge shared by exactly two faces
e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]).astype(np.int64), axis=1)
k = e[:, 0] * (len(V) + 1) + e[:, 1]; u, c = np.unique(k, return_counts=True)
z0 = np.load(geo.C / "whole" / "final_cut.npz"); F0 = z0["f"]; e0 = np.sort(np.concatenate([F0[:, [0, 1]], F0[:, [1, 2]], F0[:, [2, 0]]]).astype(np.int64), axis=1)
k0 = e0[:, 0] * (len(z0["v"]) + 1) + e0[:, 1]; u0, c0 = np.unique(k0, return_counts=True)
print("edges not shared by exactly 2 faces: r14", int((c != 2).sum()), " r13", int((c0 != 2).sum()))
print("faces", len(F), "(r13", len(F0), ") degenerate (area < 1e-10):", int((A < 1e-10).sum()))
np.savez(DST, v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=par)
np.save(PROT, z["prot"] | z["frm0"])
