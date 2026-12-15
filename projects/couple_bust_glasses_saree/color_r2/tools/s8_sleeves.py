"""Her sleeve ends (orange | skin): no sculpted hem there, so the r1 edge was the texture's sawtooth (turnaround yaw
180 / 270).  Designed edge: each sleeve-end run of orange|skin edges is fitted with a plane (a sleeve end is a ring
round the arm) and the faces within 1.2 mm of the run are relabelled by side of that plane: a straight, clean hem.
Run: back arm only (z < 29.6, y > 8: below the blouse-back hem crease at z 30.3).
usage: s8_sleeves.py PART_bride.npz OUT.npz"""
import sys; sys.path.insert(0, "scripts")
import numpy as np, meshops
from scipy.spatial import cKDTree
z = dict(np.load(sys.argv[1])); V = z["v"]; F = z["f"].astype(np.int64); L = z["l"].copy(); cap = z["cap"].astype(bool)
c = V[F].mean(1); _, area = meshops.face_normals_areas(V, F); fa, fb, ev = meshops.face_adjacency(F, len(V))
e = (((L[fa] == 0) & (L[fb] == 5)) | ((L[fa] == 5) & (L[fb] == 0))) & ~cap[fa] & ~cap[fb]
mid = (V[ev[:, 0]] + V[ev[:, 1]]) / 2
RUNS = {"back arm": lambda p: (p[:, 2] < 29.6) & (p[:, 2] > 18) & (p[:, 1] > 8) & (p[:, 0] > 27),
        }   # "front arm" (y < -37, z < 23) REJECTED: plane rms 1.36 mm, max 5.9 (not one ring); its edge already looks clean from the front
for nm, sel in RUNS.items():
    P = mid[e][sel(mid[e])]
    if len(P) < 20: print(nm, "no run"); continue
    o = P.mean(0); w, U = np.linalg.eigh(np.cov((P - o).T)); n = U[:, 0]
    d0 = np.abs((P - o) @ n)
    near = (cKDTree(P).query(c, distance_upper_bound=1.2)[0] < 1.2) & np.isin(L, [0, 5]) & ~cap
    d = (c - o) @ n
    s = np.sign((d[near & (L == 5)]).mean()) if (near & (L == 5)).any() else 1.0
    new = np.where(d * s > 0, 5, 0); ch = near & (new != L); L[near] = new[near]
    print(f"{nm}: run {len(P)} edges, plane rms {np.sqrt((d0**2).mean()):.2f} mm (max {d0.max():.2f}), normal {n.round(2)}; relabelled {area[ch].sum():.2f} mm2")
z["l"] = L; np.savez(sys.argv[2], **z)
