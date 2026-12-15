"""r2: owner r1 circles (change ONLY these). in final_saint.npz / final_serpent.npz -> r2_saint.npz / r2_serpent.npz
 1 lap hands: 2-label skin|orange graph cut in the lap box; skin faces keep skin (strong), orange within 4 mm of the
   hand skin get a weak orange prior (0.15 / mm2), farther orange fixed; pairwise cheap on concave creases (finger|robe).
 2 eyes: white ONLY on the eyeball = sphere fitted to the pupil + grown on |d| < 0.06 mm; eyeball edge = d 0.08 mm
   (where the lid rims rise off the ball); namam = white minus eyeball, opened 0.4 mm (drops the thin lid rims), kept
   >= 0.7 mm from the eyeball (owner: skin gap >= 0.6 mm at the nose bridge). One scalar field (max/min of the three)
   and pipeline/conforming_cut.split -> smooth edges on the field's zero line. Pupils unchanged. Zone: <= 2.0 mm from
   the eyeballs; only white|skin faces change.
 3 hood crescents (all 7 rows): 3-label black|orange|white crease snap (unary = area if the label changes, pairwise
   lam * edge * crease weight) in a box round each crescent row: removes notches, puts the white|orange edge in the
   groove between the two sculpted crescents."""
import sys, json, time
import numpy as np, maxflow
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path[:0] = ["../../../../scripts", "../../../.."]
import meshops, pal
from pipeline import conforming_cut
t0 = time.time(); rep = {}

def adj(V, F):
    nrm, area = meshops.face_normals_areas(V, F); c = V[F].mean(1)
    fa, fb, ev = meshops.face_adjacency(F, len(V)); EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
    ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)))
    convex = np.einsum("ij,ij->i", c[fb] - c[fa], nrm[fa]) < 0
    w = EL * np.where(convex, np.exp(-(ang / 60.0) ** 2), np.exp(-(ang / 25.0) ** 2))
    return c, area, fa, fb, w

def expansion(lab, U, free, fa, fb, wgt, labels, iters=3):
    """alpha expansion over `labels` on the faces `free` (others fixed). U (n,K) unary."""
    n = len(lab); lab = lab.copy()
    for it in range(iters):
        ch = 0
        for a in labels:
            li, lj = lab[fa], lab[fb]
            A = wgt * (li != lj); Bc = wgt * (li != a); Cc = wgt * (lj != a)
            lin = U[:, a] - U[np.arange(n), lab]
            np.add.at(lin, fa, Cc - A); np.add.at(lin, fb, -Cc)
            lin[~free] = 1e9 * (lab[~free] != a) + lin[~free] * 0   # fixed faces: never switch
            lin[~free & (lab == a)] = 0
            g = maxflow.Graph[float](n, len(fa)); g.add_nodes(n)
            g.add_edges(fa, fb, np.maximum(Bc + Cc - A, 0), np.zeros(len(fa)))
            g.add_grid_tedges(np.arange(n), np.maximum(lin, 0), np.maximum(-lin, 0)); g.maxflow()
            new = np.where(g.get_grid_segments(np.arange(n)) & free, a, lab)
            ch += int((new != lab).sum()); lab = new
        if ch == 0: break
    return lab

# ---------------- saint ----------------
z = np.load("final_saint.npz"); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
cap = np.load("lab_saint.npz")["cap"].astype(bool)
L0 = L.copy()
c, area, fa, fb, w = adj(V, F)
# 1 lap hands
box = (np.abs(c[:, 0]) < 16) & (c[:, 2] > 46) & (c[:, 2] < 62) & (c[:, 1] < -6) & ~cap
sk = box & (L == pal.SKIN)
d_sk = cKDTree(c[sk]).query(c, distance_upper_bound=4.5, workers=-1)[0]
free = box & ((L == pal.SKIN) | ((L == pal.ORANGE) & (d_sk < 4.0)))
U = np.zeros((len(F), 7)); U[:, :] = 1e6
U[:, pal.SKIN] = np.where(L == pal.SKIN, 0, 0.15 * area); U[:, pal.ORANGE] = np.where(L == pal.SKIN, 5.0 * area, 0)
Lh = expansion(L, U, free, fa, fb, 3.0 * w, [pal.SKIN, pal.ORANGE])
chg = Lh != L
rep["lap"] = {"orange_to_skin_mm2": round(float(area[chg & (Lh == pal.SKIN)].sum()), 2), "skin_to_orange_mm2": round(float(area[chg & (Lh == pal.ORANGE)].sum()), 2)}
L = Lh; print("lap", rep["lap"], f"{time.time()-t0:.0f}s", flush=True)

# 2 eyes: done in r2_eyes.py (clay-traced). The sphere-fit try here FAILED: the lid rims sit on the same sphere
# within 0.08 mm at the corners, so white stayed on the rims (look/r2e_eyes.jpg of the first run).
V2, F2, L2, cap2 = V, F, L, cap
np.savez("r2_saint.npz", v=V2, f=F2.astype(np.int32), l=L2.astype(np.int8), cap=cap2)

# ---------------- serpent hoods ----------------
z = np.load("final_serpent.npz"); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
capS = np.load("lab_serpent.npz")["cap"].astype(bool)
c, area, fa, fb, w = adj(V, F)
H = [(-40, 112.0), (-30, 122.5), (-19, 132.5), (0, 138.5), (19, 132.5), (30, 122.5), (40, 112.0)]
free = np.zeros(len(F), bool)
for x, zc in H:
    free |= (np.abs(c[:, 0] - x) < 7.5) & (c[:, 2] > zc - 11.5) & (c[:, 2] < zc + 6.5) & (c[:, 1] < 23)   # crescent row + the stripe tips below it (the junction)
free &= ~capS
U = np.full((len(F), 7), 1e6)
for k in (pal.BLACK, pal.ORANGE, pal.WHITE):
    U[:, k] = np.where(L == k, 0.0, 1.0 * area)
Ls = expansion(L, U, free, fa, fb, 1.5 * w, [pal.BLACK, pal.ORANGE, pal.WHITE])
chg = Ls != L
rep["hoods"] = {"changed_mm2": round(float(area[chg].sum()), 2),
                "per_hood_mm2": [round(float(area[chg & (np.abs(c[:, 0] - x) < 7.5) & (np.abs(c[:, 2] - zc) < 6.5)].sum()), 2) for x, zc in H]}
print("hoods", rep["hoods"], f"{time.time()-t0:.0f}s", flush=True)
np.savez("r2_serpent_pre.npz", v=V, f=F.astype(np.int32), l=Ls.astype(np.int8), cap=capS)
json.dump(rep, open("r2_fix.json", "w"), indent=1)
