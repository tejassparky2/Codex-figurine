"""krishna color_r1 s1: base labels = alpha-expansion graph cut on the Lab texture distance to prototypes measured on
THIS texture (k-means, work/_lab.py) + region rules.  Copied from seated_sweatshirt_mala/color_r1/s1_label.py (A),
prototypes / rules changed.  Classes in the cut: 0 skin 1 black 4 Y (yellow+gold, same texture hue) 5 green.
Gold is split from Y later by SHAPE (s2_gold.py, PROVEN C6); white (eyes) and the tilak are designed (s4).
Rules: black only z > 58 (hair, beard, brows); mouth stays skin.
out: work/labels_s1.npy (int8)"""
import sys, time
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, maxflow, job
import meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

t0 = time.time()
z = job.load("base.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); n = len(F)
lab = np.load(job.W / "face_lab.npy").astype(float)
nrm, area = meshops.face_normals_areas(V, F)
c = V[F].mean(1); zz = c[:, 2]
CL = [0, 1, 4, 5]
PROTO = {0: [(57.7, 13.0, 46.7), (67.3, 12.0, 48.7), (48.0, 8.4, 45.0), (62, 13, 44)],
         1: [(9.4, -0.3, 1.9), (18.4, -0.7, 3.3), (24.3, 0.1, 13.7), (32, 3, 22)],
         4: [(55.7, 12.0, 57.5), (61.4, 10.3, 63.4), (65.9, 9.9, 67.3), (69.8, 8.8, 70.3), (73.7, 6.7, 72.5)],
         5: [(40.7, -24.5, 12.2), (48.0, -11.6, 35.7), (34, -22, 8)]}
LUMA = 0.5
feat = lab.copy(); feat[:, 0] *= LUMA
K = len(CL)
U = np.zeros((n, K))
for j, k in enumerate(CL):
    Pp = np.array(PROTO[k], float); Pp[:, 0] *= LUMA
    U[:, j] = np.min(np.linalg.norm(feat[:, None] - Pp[None], axis=2), 1)
h = job.head(); D = h["interocular_mm"]
rel = c - h["origin"]; u, v, w = rel @ h["right"] / D, rel @ h["up"] / D, rel @ h["normal"]
allowed = np.ones((n, K), bool)
allowed[zz < 58, 1] = False
U = U * area[:, None]
U[~allowed] = 1e9
fa, fb, ev = meshops.face_adjacency(F, len(V))
EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)))
convex = np.einsum("ij,ij->i", c[fb] - c[fa], nrm[fa]) < 0
lam = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0
wgt = lam * EL * np.where(convex, np.exp(-(ang / 60.0) ** 2), np.exp(-(ang / 25.0) ** 2))
lab_ = np.where(allowed, U, np.inf).argmin(1)
energy = lambda lb: U[np.arange(n), lb].sum() + wgt[lb[fa] != lb[fb]].sum()
print(f"start E={energy(lab_):.0f}  ({time.time() - t0:.0f} s)", flush=True)
for it in range(4):
    changed = 0
    for a in range(K):
        li, lj = lab_[fa], lab_[fb]
        A = wgt * (li != lj); Bc = wgt * (li != a); Cc = wgt * (lj != a)
        lin = U[:, a] - U[np.arange(n), lab_]
        np.add.at(lin, fa, Cc - A); np.add.at(lin, fb, -Cc)
        g = maxflow.Graph[float](n, len(fa)); g.add_nodes(n)
        g.add_edges(fa, fb, Bc + Cc - A, np.zeros(len(fa)))
        g.add_grid_tedges(np.arange(n), np.maximum(lin, 0), np.maximum(-lin, 0)); g.maxflow()
        new = np.where(g.get_grid_segments(np.arange(n)), a, lab_)
        new = np.where(allowed[np.arange(n), new], new, lab_)
        changed += int((new != lab_).sum()); lab_ = new
    print(f"pass {it + 1} E={energy(lab_):.0f} changed {changed}  ({time.time() - t0:.0f} s)", flush=True)
    if not changed:
        break
for _ in range(5):
    same = lab_[fa] == lab_[fb]
    nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False)
    small = np.bincount(comp, weights=area, minlength=nc)[comp] < 0.3
    d = ~same; a_, b_ = fa[d], fb[d]
    rows = np.r_[comp[a_], comp[b_]]; nb = np.r_[lab_[b_], lab_[a_]]; ln = np.r_[EL[d], EL[d]]; k = small[np.r_[a_, b_]]
    M = coo_matrix((ln[k], (rows[k], nb[k])), shape=(nc, K)).toarray()
    new = np.where(small & (M[comp].sum(1) > 0), M.argmax(1)[comp], lab_)
    new = np.where(allowed[np.arange(n), new], new, lab_)
    step = int((new != lab_).sum()); lab_ = new
    if not step:
        break
L = np.array(CL)[lab_]
np.save(job.W / "labels_s1.npy", L.astype(np.int8))
for k in CL:
    s = L == k
    if s.any():
        print(f"{job.NAMES[k]:<6} {area[s].sum():8.0f} mm2  z {zz[s].min():5.1f}..{zz[s].max():5.1f}")
print(f"done {time.time() - t0:.0f} s")
