"""hairline_fix.py IN.npz OUT.npz : her hairline = ONE line on the clay strand foot; skin above it -> hair, hair scraps below it -> skin.
Owner 2026-12-20 "fix girl ... hair edges color leaks why this not getting auto fix?".  Why the auto tools missed it: the r2 hairline
was a DRAWN line (r2_hairline.json, ~0.5 mm under the sculpted strands) and was protected, so clay_snap / bare_apply never touch it,
and nothing covered the parting (a bare skin wedge between the strand groups, seen from above).
Line in her head frame (heads.fr: x right, z up), read off fgrid.py clay pictures: left temple = the r2 curve, top = strand foot
z 15.3-16.0, right temple = the r2 hair_r curve.  Hair = inside the polygon above/right of the line (front half of the head only)."""
import sys, numpy as np
from matplotlib.path import Path as MP
sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0]); from heads import fr
LINE = [(-8.6, 3.8), (-7.7, 6), (-7.4, 8), (-6.9, 9.4), (-5.8, 9.9), (-4.8, 10.9), (-4.1, 12), (-3.7, 13), (-3.35, 14), (-3.0, 14.9),
        (-2.4, 15.3), (-1, 15.35), (0, 15.4), (1, 15.4), (2, 15.5), (3, 15.55), (4, 15.6), (5, 15.65), (6, 15.75), (6.8, 15.9), (7.5, 16.0),
        (8.0, 15.3), (8.5, 14.6), (9.1, 13.8), (9.7, 12.5), (10.0, 11.6), (10.3, 10.5)]
# r4b tried the right temple 0.6 mm further in ('inner foot of a temple strand'): WRONG, that diagonal is the head's edge turning away,
# it painted a black tongue on the forehead.  Kept: the r2 hair_r curve.
POLY = LINE + [(14, 10.5), (14, 30), (-14, 30), (-14, 3.8)]
SKIN, HAIR = 0, 1
z = np.load(sys.argv[1]); D = {k: z[k] for k in z.files}; V = D["v"].astype(float); F = D["f"].astype(np.int64); L = D["l"].astype(int).copy()
o, M = fr("her"); C = (V[F].mean(1) - o) @ M.T
near = (C[:, 1] < 12) & (C[:, 1] > -8) & (np.abs(C[:, 0]) < 16) & (C[:, 2] > 3) & (C[:, 2] < 30)
from qa_az import render as RD                                   # only faces SEEN from the front: the temple wraps round, and the
Vf = (V - o) @ M.T; ids, _ = RD.ortho(RD.EmbreeIds(Vf, F), None, RD.view_dir(0, 0), np.array([1., 0, 14]), 17, 17, 60)   # skin behind
seen = np.zeros(len(F), bool); seen[np.unique(ids[ids >= 0])] = True
for yw, el in ((0, 35), (0, 60), (25, 40), (-25, 40)):                # she looks down: the parting + temple are seen from above
    ids, _ = RD.ortho(RD.EmbreeIds(Vf, F), None, RD.view_dir(yw, el), np.array([1., 0, 14]), 17, 17, 60); seen[np.unique(ids[ids >= 0])] = True
near &= seen                                         # the strand stays
idx = np.flatnonzero(near); inside = np.zeros(len(F), bool); inside[idx] = MP(POLY).contains_points(C[idx][:, [0, 2]])
up = near & inside & (L == SKIN)                                   # skin above the line (parting wedge, temple flecks)
dn = near & ~inside & (L == HAIR) & (C[:, 0] > -2.4) & (C[:, 0] < 10.3) & (C[:, 2] > 10)   # hair scraps on the forehead
A = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
L[up] = HAIR; L[dn] = SKIN; D["l"] = L.astype(D["l"].dtype)
print("skin -> hair %d faces %.2f mm2; hair -> skin %d faces %.2f mm2" % (up.sum(), A[up].sum(), dn.sum(), A[dn].sum()))
np.savez(sys.argv[2], **D)
