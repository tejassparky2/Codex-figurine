"""color_v8 stage 1 (port of color_r1/s1_label.py to the new mesh; prototypes + new texture centroids)
color_r1 stage 1 (F1 fast pass): finish-colour labels on the 1.9 M-face mesh = alpha-expansion graph cut on the
Lab texture distance to per-colour prototypes (measured on this texture, see work/face_lab stats) + per-person rules.
Pairwise cost cheap on concave creases, so label edges settle in the sculpt's creases (couple f1/chain/label.py).
Labels: 0 skin 1 black 2 white 3 gold 4 green 5 red.  person: 0 him, 1 her (seg/person.npy).
Rules (BRIEF palette):
  - him: never red; Tripo painted his LEFT (back) sleeve red: red texture on him costs as white (kurta);
  - her: never white here (eye whites are designed later);
  - black: only on heads (hair, brows, glasses, irises): him z > 163, her z > 160 (no black clothes, shoes are gold);
  - skin: no skin below z 18 (shoes) for either (ankles checked later on the sculpt).
out: work/labels_s1.npy (int8)"""
import sys, time
sys.path.insert(0, "projects/couple_green_saree/color_v8")
import numpy as np, maxflow, v8 as job
import colorspace
import meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

t0 = time.time()
V, F, L0 = job.base(); P = np.load(job.H / "seg/person.npy").astype(np.int8); n = len(F)
# v8: per-face texture colour of the NEW mesh (intake vertex rgb, mean per face) -> Lab
rgbf = job.tex_rgb(); np.save(job.H / "work/face_rgb.npy", rgbf.astype(np.uint8))
lab = colorspace.srgb_to_lab(np.clip(rgbf, 0, 255).astype(np.uint8)).astype(float); np.save(job.H / "work/face_lab.npy", lab.astype(np.float32))
nrm, area = meshops.face_normals_areas(V, F)
c = V[F].mean(1); x, y, zz = c.T
K = 6
PROTO = {0: [(55, 12, 34), (66, 18, 40), (72, 22, 47), (60, 16, 38)],
         1: [(5, -1, 0), (7, 0, 1), (10, 0, 3), (16, 1, 4)],
         2: [(73, -8, 1), (89, -1, 3), (95, 0, 7), (82, -4, 4)],
         3: [(67, 2, 65), (73, 7, 73), (78, 12, 76), (60, 4, 55)],
         4: [(24, -30, 15), (29, -29, 19), (36, -21, 20), (40, -18, 18)],
         5: [(44, 58, 54), (48, 66, 59), (49, 68, 60), (40, 50, 45)]}
# v8 texture centroids (color_v8/scan/scan.log): white 90,0,11 green 33,-36,32 gold 78,5,78 red 53,62,63 skin 68,21,40
# black 8,1,4
for k_, p_ in {0: (68, 21, 40), 1: (8, 1, 4), 2: (90, 0, 11), 3: (78, 5, 78), 4: (33, -36, 32), 5: (53, 62, 63)}.items():
    PROTO[k_].append(p_)
LUMA = 0.5
feat = lab.copy(); feat[:, 0] *= LUMA
U = np.zeros((n, K))
for k, pts in PROTO.items():
    Pp = np.array(pts, float); Pp[:, 0] *= LUMA
    U[:, k] = np.min(np.linalg.norm(feat[:, None] - Pp[None], axis=2), 1)
him, her = P == 0, P == 1
U[him, 2] = np.minimum(U[him, 2], U[him, 5])          # his red back sleeve -> white kurta
allowed = np.ones((n, K), bool)
allowed[him, 5] = False
allowed[her, 2] = False
allowed[him & (zz < 163), 1] = False
allowed[her & (zz < 157), 1] = False   # v8: her eyes 175.3 (r1 177)
allowed[zz < 18, 0] = False
U = U * area[:, None]
U[~allowed] = 1e9

fa, fb, ev = meshops.face_adjacency(F, len(V))
EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)))
convex = np.einsum("ij,ij->i", c[fb] - c[fa], nrm[fa]) < 0
lam = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0
w = lam * EL * np.where(convex, np.exp(-(ang / 60.0) ** 2), np.exp(-(ang / 25.0) ** 2))
w[P[fa] != P[fb]] = 0.0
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
    for p, nm in ((0, "him"), (1, "her")):
        s = (lab_ == k) & (P == p)
        if s.any():
            print(f"{nm:4s} {job.NAMES[k]:<6} {area[s].sum():8.0f} mm2  z {zz[s].min():5.1f}..{zz[s].max():5.1f}")
print(f"done {time.time() - t0:.0f} s")
