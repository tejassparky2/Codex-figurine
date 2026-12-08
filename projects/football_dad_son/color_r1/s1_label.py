"""color_r1 stage 1: finish-colour labels from the texture = alpha-expansion graph cut on the Lab distance to per-colour
prototypes (k-means of this texture, work/face_lab.npy) + rules; pairwise cost cheap on concave creases (couple
f1/chain/label.py, couple_green_saree s1_label.py adapted).  Labels 0 skin 1 black 2 white 3 blue 4 orange.
Rules (JOB.yaml / owner): neon-yellow boots -> white; red watch -> orange; black only on the heads (z > 100) and on the
dad's watch box (left wrist, x -50..-30, z 70..88).
out: work/labels_s1.npy (int8)"""
import sys, time
sys.path.insert(0, "projects/football_dad_son/color_r1")
import numpy as np, maxflow, job
import meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

t0 = time.time()
V, F, rgb = job.base(); n = len(F)
lab = np.load(job.H / "work/face_lab.npy").astype(float)
nrm, area = meshops.face_normals_areas(V, F)
c = V[F].mean(1); x, y, zz = c.T
K = 5
PROTO = {0: [(55, 14, 33), (46, 13, 27), (37, 7, 13), (62, 16, 30)],
         1: [(10, 0, 1), (16, 0, 2.5), (22, 1, 4)],
         2: [(82, 0, 3.5), (90, 0, 2), (70, 0, 4), (83, -22, 81), (88, -18, 70)],     # + neon yellow boots
         3: [(36, 20, -58), (33, 12, -43), (41, 4, -19), (28, 15, -45)],
         4: [(61, 33, 64), (66, 28, 60), (55, 35, 55), (39, 46, 27), (45, 55, 35)]}   # + red watch
LUMA = 0.5
feat = lab.copy(); feat[:, 0] *= LUMA
U = np.zeros((n, K))
for k, pts in PROTO.items():
    Pp = np.array(pts, float); Pp[:, 0] *= LUMA
    U[:, k] = np.min(np.linalg.norm(feat[:, None] - Pp[None], axis=2), 1)
allowed = np.ones((n, K), bool)
watch = (x > -50) & (x < -30) & (zz > 70) & (zz < 88)
allowed[(zz < 100) & ~watch, 1] = False
U = U * area[:, None]
U[~allowed] = 1e9
fa, fb, ev = meshops.face_adjacency(F, len(V))
EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)))
convex = np.einsum("ij,ij->i", c[fb] - c[fa], nrm[fa]) < 0
lam = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0
w = lam * EL * np.where(convex, np.exp(-(ang / 60.0) ** 2), np.exp(-(ang / 25.0) ** 2))
lab_ = np.where(allowed, U, np.inf).argmin(1)
energy = lambda lb: U[np.arange(n), lb].sum() + w[lb[fa] != lb[fb]].sum()
print(f"start E={energy(lab_):.0f}  ({time.time() - t0:.0f} s)", flush=True)
for it in range(4):
    changed = 0
    for a in range(K):
        li, lj = lab_[fa], lab_[fb]
        A = w * (li != lj); Bc = w * (li != a); Cc = w * (lj != a)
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
np.save(job.H / "work/labels_s1.npy", lab_.astype(np.int8))
for k in range(K):
    s = lab_ == k
    print(f"{job.NAMES[k]:<7} {area[s].sum():8.0f} mm2  z {zz[s].min():5.1f}..{zz[s].max():5.1f}")
print(f"done {time.time() - t0:.0f} s")
