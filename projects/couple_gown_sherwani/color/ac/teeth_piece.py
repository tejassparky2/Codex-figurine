"""Bride's teeth surface as one fold-bounded piece: sizes for several fold angles (seed = middle of the white teeth).
in: ac/r3b.npz, person_r2.npy"""
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

H = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(H.parents[2] / "scripts"))
import meshops  # noqa: E402

z = np.load(H / "ac" / "r3b.npz")
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), np.asarray(z["l"]).astype(int)
P = np.load(H / "person_r2.npy").astype(int)[np.asarray(z["parent"])]
nrm, area = meshops.face_normals_areas(V, F)
c = V[F].mean(1)
box = (c[:, 0] > -14) & (c[:, 0] < -2.5) & (c[:, 2] > 95) & (c[:, 2] < 101) & (c[:, 1] < -5) & (P == 0)
w = box & (L == 2)
seed = np.median(c[w], 0)
j = np.flatnonzero(box)[np.argmin(np.linalg.norm(c[box] - seed, axis=1))]
print("white teeth faces", w.sum(), f"{area[w].sum():.1f} mm2; seed {np.round(c[j], 2)} label {L[j]}")
fa, fb, _ = meshops.face_adjacency(F, len(V))
ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)))
sel = box & np.isin(L, [0, 2])
n = len(F)
for deg in (20, 25, 30, 35, 40, 50):
    keep = sel[fa] & sel[fb] & (ang < deg)
    _, comp = connected_components(coo_matrix((np.ones(keep.sum()), (fa[keep], fb[keep])), shape=(n, n)), directed=False)
    m = sel & (comp == comp[j])
    lo, hi = c[m].min(0), c[m].max(0)
    print(f"fold {deg}: piece {area[m].sum():6.1f} mm2 ({area[m & (L == 0)].sum():.1f} skin), x {lo[0]:.1f}..{hi[0]:.1f} "
          f"z {lo[2]:.1f}..{hi[2]:.1f} y {lo[1]:.1f}..{hi[1]:.1f}")
    np.save(H / "ac" / f"teeth_piece_{deg}.npy", m)
