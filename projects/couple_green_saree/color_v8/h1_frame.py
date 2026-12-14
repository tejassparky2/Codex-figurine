"""color_v8 h1 (stage 2, row 1e): his glasses frame clean-up.
  specks : non-black islands < SPECK mm2 whose whole border (>= 90 % by length) is his frame (GL) -> black
           (skin dots on the rim / hinges, renders y-90);
  spill  : black that is NOT frame, within SPILL mm of the TEMPLE ARMS (GL beyond |u| > 0.75 D), in a black-not-frame
           piece smaller than PIECE mm2 (a strip along the arm, never the hair mass) -> skin (clay_check 'spill'
           1.59 + 0.99 mm2 on top of the arm at yaw 45).
GL = s4's thickness mask (work/glasses.npz + glasses_glasses.npy) mapped by nearest centroid (< 0.03 mm, black).
usage: h1_frame.py in.npz out.npz   -> work/h1.json"""
import sys, json
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[2] / "scripts"))
import numpy as np, v8, meshops
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

SPECK, SPILL, PIECE = 0.25, 0.35, 3.0
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
per = z["person"].astype(np.int64)
g = np.load(H / "work/glasses.npz"); Gm = np.load(H / "work/glasses_glasses.npy")
gc = g["v"][g["f"]].mean(1)
c = V[F].mean(1)
d, _ = cKDTree(gc[Gm]).query(c, k=1)
GL = (d < 0.03) & (L == v8.BLACK) & (per == 0)
o, R, U, N, D = v8.frame("groom")
u = (c - o) @ R
fa, fb, ev = meshops.face_adjacency(F, len(V)); EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
_, ar = meshops.face_normals_areas(V, F)
near = (per == 0) & (np.linalg.norm(c - o, axis=1) < 22)


def comps(mask):
    e = mask[fa] & mask[fb] & (L[fa] == L[fb])
    n, cp = connected_components(coo_matrix((np.ones(e.sum()), (fa[e], fb[e])), shape=(len(F),) * 2), directed=False)
    return n, cp


# specks on the frame
nb = near & (L != v8.BLACK)
n, cp = comps(nb)
area = np.bincount(cp[nb], ar[nb], n)
bd = (nb[fa] != nb[fb])
x = np.where(nb[fa[bd]], fa[bd], fb[bd]); y = np.where(nb[fa[bd]], fb[bd], fa[bd])
tot = np.bincount(cp[x], EL[bd], n); glb = np.bincount(cp[x], EL[bd] * GL[y], n)
blb = np.bincount(cp[x], EL[bd] * (L[y] == v8.BLACK), n)
dg, _ = cKDTree(c[GL]).query(c, k=1, distance_upper_bound=0.3)
ngl = np.bincount(cp[nb], np.isfinite(dg[nb]).astype(float), n) > 0
# r2: the GL map misses frame faces after later cuts -> border >= 90 % ANY black and the island within 0.3 mm of GL
sp = np.flatnonzero((area < SPECK) & (area > 0) & (blb >= 0.9 * np.maximum(tot, 1e-12)) & ngl)
spm = nb & np.isin(cp, sp)
L[spm] = v8.BLACK
# spill along the temple arms
arm = GL & (np.abs(u) > 0.75 * D)
bn = near & (L == v8.BLACK) & ~GL
n2, cp2 = comps(bn)
a2 = np.bincount(cp2[bn], ar[bn], n2)
da, _ = cKDTree(c[arm]).query(c, k=1, distance_upper_bound=SPILL) if arm.any() else (np.full(len(F), np.inf), None)
small = np.zeros(len(F), bool); small[bn] = a2[cp2[bn]] < PIECE
spl = bn & small & np.isfinite(da)
L[spl] = v8.SKIN
rep = {"frame_faces": int(GL.sum()), "speck_islands": int(len(sp)), "speck_mm2": round(float(ar[spm].sum()), 4),
       "arm_faces": int(arm.sum()), "spill_faces": int(spl.sum()), "spill_mm2": round(float(ar[spl].sum()), 4)}
print(rep)
z["l"] = L.astype(z["l"].dtype)
np.savez(sys.argv[2], **z)
json.dump(rep, open(H / "work/h1.json", "w"), indent=1)
