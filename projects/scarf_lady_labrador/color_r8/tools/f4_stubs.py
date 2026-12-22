"""f4_stubs.py IN.npz OUT.npz : her RIGHT eye's outer-third upper-lash stubs (sculpted comb teeth that hang down to the lower lid; r6 could not
collapse them) -> black again, as r7b row 3b (r7b_stubblack.py, the coordinator's fallback).  After f3_eyes the teeth outside the design were
skin and those over the almond white, with black slits between them at L35 / L60 (work/zR.jpg).  The r7b stub patch (color_r7/work/u2_patch.npy
on u2.npz, 1731 faces) is moved to this mesh by face centroid (nearest u2 face, within 0.06 mm)."""
import sys, numpy as np
from scipy.spatial import cKDTree
J = "C:/Users/tejas/Documents/figurines/projects/scarf_lady_labrador/color_r7/work/"
z = dict(np.load(sys.argv[1])); V = z["v"]; F = z["f"].astype(np.int64); L = z["l"].copy()
u = np.load(J + "u2.npz"); pt = np.load(J + "u2_patch.npy"); Vu = u["v"]; Fu = u["f"].astype(np.int64)
Cu = Vu[Fu[pt]].mean(1); Cp = V[F].mean(1)
near = np.flatnonzero(np.linalg.norm(Cp - Cu.mean(0), axis=1) < 4)
Call = Vu[Fu].mean(1); selu = np.flatnonzero(np.linalg.norm(Call - Cu.mean(0), axis=1) < 4.5)
d, k = cKDTree(Call[selu]).query(Cp[near]); hit = near[(d < 0.06) & pt[selu[k]]]
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
m = np.zeros(len(F), bool); m[hit] = True; ch = m & (L != 1)
print(f"patch faces here {m.sum()} ({A[m].sum():.2f} mm2), -> black {A[ch].sum():.2f} mm2 (from white {A[ch & (L == 2)].sum():.2f}, skin {A[ch & (L == 0)].sum():.2f})")
L[ch] = 1; z["l"] = L; np.savez(sys.argv[2], **z)
