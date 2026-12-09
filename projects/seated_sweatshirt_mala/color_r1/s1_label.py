"""color_r1 s1: finish-colour labels on work/base.npz = alpha-expansion graph cut on the Lab texture distance to
per-colour prototypes measured on THIS texture (work/face_lab.npy) + region rules (couple_green_saree s1_label.py).
Pairwise cost cheap on concave creases, so label edges settle in the sculpt's creases.
Labels: 0 skin 1 black 2 white 3 red.
Rules (BRIEF palette; the texture is evidence only, RULES 4.7):
  - black only on the head (z > 62): hair, brows, moustache (no black clothes);
  - red only below the face (z < 72) and outside the face box (mala; the bindi is designed later, flat);
  - white only below the chin (z < 66) (sweatshirt); eye whites are designed later;
  - skin only above z 38 (no skin on the sweatshirt body);
  - mouth box (head frame, D = interocular): lips stay skin (RULES 4.3).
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
h = job.head(); D = h["interocular_mm"]
rel = c - h["origin"]; u, v, w = rel @ h["right"] / D, rel @ h["up"] / D, rel @ h["normal"]
K = 4
PROTO = {0: [(45, 24, 40), (60, 25, 46), (64, 25, 47), (68, 26, 48), (54, 32, 38), (40, 17, 33)],
         1: [(5, 0, 3.5), (8, 0, 5.5), (10, 1, 7), (16, 2, 8), (24, 6, 12)],
         2: [(80, 0, 5), (88, 0, 6), (92, 1, 7), (96, 2, 8), (77, 4, 9)],
         3: [(30, 40, 30), (35, 48, 40), (39, 58, 48), (42, 60, 51)]}
LUMA = 0.5
feat = lab.copy(); feat[:, 0] *= LUMA
U = np.zeros((n, K))
for k, pts in PROTO.items():
    Pp = np.array(pts, float); Pp[:, 0] *= LUMA
    U[:, k] = np.min(np.linalg.norm(feat[:, None] - Pp[None], axis=2), 1)
face_box = (np.abs(u) < 1.6) & (v > -2.6) & (v < 2.2) & (w > -6)
mouth = (np.abs(u) < 0.62) & (v > -1.35) & (v < -0.82) & (w > -3)
allowed = np.ones((n, K), bool)
allowed[zz < 62, 1] = False
allowed[(zz > 72) | face_box, 3] = False
allowed[zz > 66, 2] = False
allowed[zz < 38, 0] = False
allowed[mouth & (v < -1.02), 1] = False                # lips (below the moustache) stay skin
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
for _ in range(5):                                    # merge specks < 0.3 mm2 into the longest-border neighbour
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
np.save(job.W / "labels_s1.npy", lab_.astype(np.int8))
for k in range(K):
    s = lab_ == k
    if s.any():
        print(f"{job.NAMES[k]:<6} {area[s].sum():8.0f} mm2  z {zz[s].min():5.1f}..{zz[s].max():5.1f}")
print(f"done {time.time() - t0:.0f} s")
