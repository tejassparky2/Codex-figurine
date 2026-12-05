"""Couple gown + sherwani: one part per person (owner rule: several people -> split, glue on the base).
Graph cut on printable.npz: the bride stands left (x < 3), the groom right (x > 28, head x > 15 above z 95);
they touch at the held hands (x 5..25, z 68..88) and maybe where the gown hem meets his shoe (z < 12).
Anchors by position + texture (purple = his sherwani); the contact zones are free and the cut is cheap along
concave creases, expensive on smooth skin.  out: person.npy (0 bride, 1 groom), seg_front.png
"""
import sys
from pathlib import Path

import numpy as np
import maxflow
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts"))
import meshops  # noqa: E402
from colorspace import srgb_to_lab  # noqa: E402

H = Path(__file__).resolve().parent
z = np.load(H / "printable.npz")
V, F = z["v"], z["f"].astype(np.int64)
lab_t = np.asarray(srgb_to_lab(z["rgb"] / 255.0))
c = V[F].mean(1)
x, y, zz = c.T
nrm, area = meshops.face_normals_areas(V, F)
fa, fb, ev = meshops.face_adjacency(F, len(V))
L = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)))
convex = np.einsum("ij,ij->i", c[fb] - c[fa], nrm[fa]) < 0
w = 3.0 * L * np.where(convex, np.exp(-(ang / 60.0) ** 2), np.exp(-(ang / 18.0) ** 2))

purple = (lab_t[:, 1] > 12) & (lab_t[:, 2] < -3) & (lab_t[:, 0] < 45)
gownish = (lab_t[:, 2] > 12) & (lab_t[:, 0] > 45)
bride = (x < 3) | ((x < 12) & (zz < 66)) | (gownish & (zz < 60) & (x < 26) & ~purple)
groom = (x > 28) | ((x > 17) & (zz > 95)) | (purple & (x > 12)) | ((x > 20) & (zz > 12) & (zz < 66))
both = bride & groom
bride &= ~both
groom &= ~both
print(f"anchors: bride {area[bride].sum():.0f} mm2, groom {area[groom].sum():.0f} mm2, free {area[~(bride | groom)].sum():.0f} mm2")

n = len(F)
BIG = 50.0
U = np.zeros((n, 2))
U[groom, 0] = BIG * area[groom]
U[bride, 1] = BIG * area[bride]
g = maxflow.Graph[float](n, len(fa))
g.add_nodes(n)
g.add_edges(fa, fb, w, w)
g.add_grid_tedges(np.arange(n), U[:, 1], U[:, 0])      # source side = bride (cost of groom), sink = groom
g.maxflow()
person = g.get_grid_segments(np.arange(n)).astype(np.int8)  # True = sink side = groom

for _ in range(3):
    same = person[fa] == person[fb]
    nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False)
    ca = np.bincount(comp, weights=area, minlength=nc)
    main = np.zeros(nc, bool)
    for p in range(2):
        cs = np.unique(comp[person == p]); main[cs[np.argmax(ca[cs])]] = True
    if main[comp].all():
        break
    isl = ~main[comp]
    print(f"islands flipped: {len(np.unique(comp[isl]))} patches, {area[isl].sum():.1f} mm2")
    person = np.where(isl, 1 - person, person).astype(np.int8)
np.save(H / "person.npy", person)
for p, nm in enumerate(["bride", "groom"]):
    s = person == p
    print(f"{nm}: {s.sum():,} faces {area[s].sum():.0f} mm2  x {x[s].min():.1f}..{x[s].max():.1f}  z {zz[s].min():.1f}..{zz[s].max():.1f}")
m = person[fa] != person[fb]
print(f"seam {L[m].sum():.1f} mm; seam faces at z {np.round(np.percentile(c[fa[m]][:, 2], [0, 50, 100]), 1).tolist()}")
