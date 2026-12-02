"""Family 70th: final island pass on the finished model (after thin_lock).  Inside the face/collar windows every colour
island smaller than AMIN mm2 takes the colour that surrounds it (edge-weighted vote of its neighbours, same person):
texture specks on faces the front camera cannot see (under a collar flap, beside a lid, behind a lock) never got the
design colour.  Grandpa: black on the collar is never a button there.
Protected: the eye drawings (eye windows), the glasses frames, grandpa's placket buttons.
usage: python islands.py whole/final_cut.npz whole/final_cut.npz
"""
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
sys.path.insert(0, str(H))
import meshops  # noqa: E402
import eyes_pixar as EP  # noqa: E402
from face_geo import WIN, NAMES  # noqa: E402
from thin_lock import BOX  # noqa: E402

AMIN = 1.5
BLACK = 1
src, dst = sys.argv[1], sys.argv[2]
z = np.load(src)
V, F, L, par = z["v"].astype(float), z["f"].astype(np.int64), np.asarray(z["l"]).astype(int).copy(), np.asarray(z["parent"])
person = np.load(H / "person.npy").astype(int)[par]
_, area = meshops.face_normals_areas(V, F)
c = V[F].mean(1)
inwin = np.zeros(len(F), bool)
for p, (x0, x1, z0, z1) in WIN.items():
    inwin |= (person == p) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
prot = np.zeros(len(F), bool)
for _nm, (ex, ez), (hx, hz), _ in EP.EYES:
    prot |= (np.abs(c[:, 0] - ex) < hx + 0.6) & (np.abs(c[:, 2] - ez) < hz + 0.6)
eyep = prot.copy()
import face_design as FD  # noqa: E402
import mouth_geo as MG  # noqa: E402
for p, (x0, x1, z0, z1) in [(k, v) for k, v in FD.MOUTH.items() if k != 0] + list(MG.MOUTHBOX.items()):   # teeth, lines
    prot |= (person == p) & (c[:, 0] > x0 - 1) & (c[:, 0] < x1 + 1) & (c[:, 2] > z0 - 1) & (c[:, 2] < z1 + 1)
for p, (x0, x1, y0, y1, z0, z1, fc) in BOX.items():
    prot |= (person == p) & (L == fc) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
OWN = {0: [0, 1, 2, 3, 4], 1: [0, 1, 2, 4, 6, 7], 2: [0, 1, 2, 8], 3: [0, 1, 2, 5, 9], 4: [0, 1, 2, 5, 6],
       5: [0, 1, 2, 3, 8]}
ALLOW = np.zeros((6, 10), bool)
for p_, cs_ in OWN.items():
    ALLOW[p_, cs_] = True
fa, fb, _ = meshops.face_adjacency(F, len(V))
samep = person[fa] == person[fb]
for it in range(3):
    same = samep & (L[fa] == L[fb])
    n, cc = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F))),
                                 directed=False)
    ca = np.bincount(cc, weights=area, minlength=n)
    cz = np.bincount(cc, weights=c[:, 2] * area, minlength=n) / np.maximum(ca, 1e-12)
    clab = np.zeros(n, int); clab[cc] = L
    cper = np.zeros(n, int); cper[cc] = person
    cwin = np.bincount(cc, weights=inwin.astype(float), minlength=n) > 0
    cprot = np.bincount(cc, weights=prot.astype(float), minlength=n) > 0
    cprot &= ~((ca < 1.0) & np.isin(clab, [1, 3]) & ~(np.bincount(cc, weights=eyep.astype(float), minlength=n) > 0))
    small = cwin & ~cprot & (ca < AMIN)
    small |= ~ALLOW[cper, clab]                     # a colour this person does not own, anywhere (kurta red in hair)
    gw = np.isin(cper, [0, 1]) & (clab == 2) & (cz > 60.0) & ~(np.bincount(cc, weights=eyep.astype(float), minlength=n) > 0)
    small |= gw                                     # grandparents wear no white above the trousers (hair tips at the neck)
    button = (cper == 0) & (clab == BLACK) & (ca >= 0.3) & (ca < 2.5) & (cz < 92.0)
    small &= ~button
    small |= cwin & (cper == 0) & (clab == BLACK) & (cz > 80.0) & (cz < 104.0) & ~button & ~cprot   # collar black
    if not small.any():
        break
    d = samep & (L[fa] != L[fb])
    a_, b_ = np.r_[cc[fa[d]], cc[fb[d]]], np.r_[L[fb[d]], L[fa[d]]]
    keep = small[a_]
    votes = coo_matrix((np.ones(keep.sum()), (a_[keep], b_[keep])), shape=(n, 10)).toarray()
    newl = votes.argmax(1)
    ch = small & (votes.sum(1) > 0)
    mf = ch[cc]
    print(f"pass {it + 1}: {int(ch.sum())} islands < {AMIN} mm2 (or collar black) merged, "
          f"{area[mf].sum():.1f} mm2 | " + ", ".join(f"{NAMES[p]} {area[mf & (person == p)].sum():.1f}"
                                                  for p in range(6)), flush=True)
    L[mf] = newl[cc[mf]]
np.savez(dst, v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=par)
print("wrote", dst)
