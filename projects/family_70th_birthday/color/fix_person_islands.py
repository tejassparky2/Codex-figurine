"""Family 70th: stray person islands (a few faces of one person inside another, e.g. bits of grandma's kurta inside the
girl's hair) go to the person around them; they printed as specks of the wrong colour and the wrong part.
Writes person.npy (backup person_before_islands.npy)."""
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
import meshops  # noqa: E402

AMAX = 8.0
z = np.load(H / "printable.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64)
P = np.load(H / "person.npy").astype(int)
if not (H / "person_before_islands.npy").exists():
    np.save(H / "person_before_islands.npy", P)
_, A = meshops.face_normals_areas(V, F)
c = V[F].mean(1)
fa, fb, _ = meshops.face_adjacency(F, len(V))
for it in range(3):
    same = P[fa] == P[fb]
    n, cc = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F))),
                                 directed=False)
    ca = np.bincount(cc, weights=A, minlength=n)
    cp = np.zeros(n, int); cp[cc] = P
    main = np.zeros(n, bool)
    for p in range(6):
        ks = np.flatnonzero(cp == p)
        if len(ks):
            main[ks[np.argmax(ca[ks])]] = True
    d = ~same
    a_, b_ = np.r_[cc[fa[d]], cc[fb[d]]], np.r_[P[fb[d]], P[fa[d]]]
    small = ~main & (ca < AMAX)
    keep = small[a_]
    votes = coo_matrix((np.ones(keep.sum()), (a_[keep], b_[keep])), shape=(n, 6)).toarray()
    ch = small & (votes.sum(1) > 0)
    if not ch.any():
        break
    mf = ch[cc]
    for k in np.flatnonzero(ch)[:12]:
        m = cc == k
        print(f"  island of person {cp[k]} ({ca[k]:.2f} mm2) at {np.round(c[m].mean(0), 1)} -> person {votes[k].argmax()}")
    P[mf] = votes.argmax(1)[cc[mf]]
    print(f"pass {it + 1}: {int(ch.sum())} islands, {A[mf].sum():.1f} mm2 moved")
np.save(H / "person.npy", P.astype(np.int8))
