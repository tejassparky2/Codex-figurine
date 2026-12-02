"""Family 70th: grandma's hair tips at her neck were split onto dad (his arm runs behind her), so they printed in his
shirt white.  Dad faces next to her neck whose TEXTURE colour is nearer her hair (dark grey) than his local shirt/hand,
in pieces touching grandma, go to grandma.  Writes person.npy (backup person_before_hairtips.npy)."""
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
import meshops  # noqa: E402

z = np.load(H / "printable.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); rgb = z["rgb"].astype(float)
P = np.load(H / "person.npy").astype(int)
if not (H / "person_before_hairtips.npy").exists():
    np.save(H / "person_before_hairtips.npy", P)
Lf = np.load(H / "labels_final.npy").astype(int)
_, A = meshops.face_normals_areas(V, F); c = V[F].mean(1)
fa, fb, _ = meshops.face_adjacency(F, len(V))
move = np.zeros(len(F), bool)
for xa, xb, za, zb in [(-12, -2, 92.5, 99), (-39, -34.5, 92.5, 97)]:
    reg = (P == 2) & (c[:, 0] > xa) & (c[:, 0] < xb) & (c[:, 2] > za) & (c[:, 2] < zb)
    hair = (P == 1) & (Lf == 4) & (c[:, 0] > xa - 3) & (c[:, 0] < xb + 3) & (c[:, 2] > za) & (c[:, 2] < zb + 8)
    other = (P == 2) & (c[:, 0] > xa - 4) & (c[:, 0] < xb + 4) & (c[:, 2] > za - 12) & (c[:, 2] < za)
    ph, po = np.median(rgb[hair], 0), np.median(rgb[other], 0)
    move |= reg & (np.linalg.norm(rgb - ph, axis=1) < np.linalg.norm(rgb - po, axis=1))
for _ in range(3):                                     # only pieces that touch grandma
    s = move[fa] & move[fb]
    n, cc = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(len(F), len(F))), directed=False)
    t = np.zeros(n, bool)
    e = (move[fa] & (P[fb] == 1)); t[cc[fa[e]]] = True
    e = (move[fb] & (P[fa] == 1)); t[cc[fb[e]]] = True
    move &= t[cc]
    P[move] = 1
    print(f"hair tips -> grandma: {int(move.sum())} faces, {A[move].sum():.1f} mm2")
    move = np.zeros(len(F), bool)
    break
np.save(H / "person.npy", P.astype(np.int8) if P.max() < 127 else P)
