"""Groom glasses mask: the black connected piece holding the bridge seed (deepen_frame seed), inside the front box
(x -45..12, y -28..-3, z 90..110).  usage: d0_glasses_mask.py GROOM.npz OUT.npy"""
import sys
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "projects/couple_gown_sherwani/color_r6"))
import r6  # noqa
z = np.load(sys.argv[1]); V = z["v"]; F = z["f"].astype(np.int64); L = z["l"]; C = V[F].mean(1)
box = (C[:, 0] > -45) & (C[:, 0] < 12) & (C[:, 1] > -28) & (C[:, 1] < -3) & (C[:, 2] > 90) & (C[:, 2] < 110)
sel = box & (L == 1)
fa, fb = r6.adjacency(F); m = sel[fa] & sel[fb]
g = coo_matrix((np.ones(m.sum(), bool), (fa[m], fb[m])), shape=(len(F), len(F)))
_, comp = connected_components(g, directed=False)
seed = np.flatnonzero(sel)[np.argmin(np.linalg.norm(C[sel] - np.array([-16.333, -14.591, 101.639]), axis=1))]
mask = sel & (comp == comp[seed])
A = r6.normals(V, F)[1]
print("glasses faces", int(mask.sum()), "area mm2", round(float(A[mask].sum()), 1), "bbox", C[mask].min(0).round(1), C[mask].max(0).round(1))
np.save(sys.argv[2], mask)
