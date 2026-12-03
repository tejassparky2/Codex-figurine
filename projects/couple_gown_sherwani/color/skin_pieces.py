"""Bride's skin below the neckline, cut into pieces at sharp folds (dihedral > ANG): which piece is arm/hand (keeps
skin) and which is cape lining (art: cape colour inside).  Prints each piece >= 2 mm2 with its box; saves the face ids.
usage: skin_pieces.py [ANG]   in: whole/final_r2s.npz, person_r2.npy"""
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
import meshops  # noqa: E402

ANG = float(sys.argv[1]) if len(sys.argv) > 1 else 40.0
z = np.load(H / "whole" / "final_r2s.npz")
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), np.asarray(z["l"]).astype(int)
P = np.load(H / "person_r2.npy").astype(int)[np.asarray(z["parent"])]
nrm, area = meshops.face_normals_areas(V, F)
c = V[F].mean(1)
n = len(F)
fa, fb, _ = meshops.face_adjacency(F, len(V))
ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)))
sel = (P == 0) & (L == 0) & (c[:, 2] < 86.5) & (c[:, 2] > 30)
keep = sel[fa] & sel[fb] & (ang < ANG)
nc, comp = connected_components(coo_matrix((np.ones(keep.sum()), (fa[keep], fb[keep])), shape=(n, n)), directed=False)
ca = np.bincount(comp[sel], weights=area[sel], minlength=nc)
order = np.argsort(-ca)
rows = []
for k in order:
    if ca[k] < 2:
        break
    m = sel & (comp == k)
    lo, hi = c[m].min(0), c[m].max(0)
    rows.append((k, ca[k]))
    print(f"piece {k:8d} {ca[k]:7.1f} mm2  x {lo[0]:6.1f}..{hi[0]:6.1f}  y {lo[1]:6.1f}..{hi[1]:6.1f}  "
          f"z {lo[2]:5.1f}..{hi[2]:5.1f}  mean normal {np.round(nrm[m].mean(0), 2)}")
np.save(H / "ac" / "skin_pieces.npy", np.where(sel, comp, -1))
