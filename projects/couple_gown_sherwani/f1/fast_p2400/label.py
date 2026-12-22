"""Couple gown + sherwani: finish-colour labels on printable.npz (graph cut on Lab texture distance + per-person rules).
Labels = JOB.yaml palette order: 0 skin (Apricot)  1 black  2 white  3 gold (gown, jewellery, buttons)  4 purple
person.npy: 0 bride (left), 1 groom (right).  Front faces -Y, Z up, 150 mm (grid_front.png).
Measured texture (Lab, medians): bride cheek 73/25/44, groom forehead 80/13/36, gown 71/13/35 (skin and gown are
the same tone in the texture: geometry and crease-cheap cuts decide there), trousers 8/20/-14, hair 8-14/1/4.
Rules:
  - purple: groom only, below his collar top (z < 104);
  - gold: the bride's gown, dupatta, bangles, necklace, earrings; on the groom only the front of the sherwani
    (buttons, pocket square, collar border, cuff buttons), never his face, hands or trousers;
  - white: eye windows and the bride's teeth only (eyes are redrawn later, eyes_pixar);
  - black: hair, brows, lashes, beard, his shoes and watch; never on the gown below her hair;
  - skin: the bride's head, neck, chest above the neckline, arms and hands; the groom's head, neck, hands.
out: labels.npy
"""
import sys
from pathlib import Path

import numpy as np
import maxflow
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts"))
import meshops  # noqa: E402
from colorspace import srgb_to_lab  # noqa: E402

HERE = Path(__file__).resolve().parent
z = np.load(HERE / "printable.npz")
V, F, rgb = z["v"], z["f"].astype(np.int64), z["rgb"].astype(float)
n = len(F)
nrm, area = meshops.face_normals_areas(V, F)
c = V[F].mean(1)
x, y, zz = c.T
NAMES = ["skin", "black", "white", "gold", "purple"]
K = len(NAMES)
P = np.load(HERE / "person.npy").astype(int)
bride, groom = P == 0, P == 1
lab = np.asarray(srgb_to_lab(rgb / 255.0), float)
# prototypes in Lab (L, a, b), sampled from this texture
PROTO = {0: [(73, 25, 44), (65, 20, 40), (50, 18, 38), (80, 14, 37), (60, 24, 30)],
         1: [(8, 1, 4), (14, 2, 5), (20, 3, 6), (28, 6, 8)],
         2: [(92, 1, 4), (85, 3, 8), (95, 0, 0)],
         3: [(71, 13, 35), (79, 13, 36), (62, 10, 32), (50, 8, 28), (85, 8, 30)],
         4: [(8, 20, -14), (12, 22, -10), (4, 14, -14), (20, 28, -16)]}
LUMA = 0.5
feat = lab.copy(); feat[:, 0] *= LUMA
U = np.zeros((n, K))
for k, pts in PROTO.items():
    Pp = np.array(pts, float); Pp[:, 0] *= LUMA
    U[:, k] = np.min(np.linalg.norm(feat[:, None] - Pp[None], axis=2), 1)

box = lambda x0, x1, y0, y1, z0, z1: (x > x0) & (x < x1) & (y > y0) & (y < y1) & (zz > z0) & (zz < z1)
allowed = np.ones((n, K), bool)
allowed[bride, 4] = False
allowed[groom & (zz > 104), 4] = False
# groom gold: sherwani front only
allowed[groom & ~box(14, 55, -40, -8, 52, 103.5), 3] = False    # front only (Tripo's back buttons print purple)
allowed[groom & box(20, 48, -40, 0, 95, 102.5), 0] = False      # his collar band: purple / gold border, not skin
# groom skin: head (not the back of the hair) and hands only
g_hands = box(4, 24, -40, 40, 66, 90) | box(36, 58, -40, 40, 46, 66)
allowed[groom & (zz < 99) & ~g_hands, 0] = False
allowed[groom & (zz > 116) & (y > 0) & (np.abs(x - 33) < 14), 0] = False   # back of his head: hair, ears stay
# bride skin: no skin on the back of her head, nor on the bodice below the neckline
allowed[bride & (y > 2) & (zz > 92), 0] = False
allowed[bride & box(-16.5, -0.5, -40, 2, 58, 84), 0] = False
# her two dangling earrings (separate shells in the GLB, pegged on in prep.py): solid gold
ear = box(-28, -23.4, -12.6, -8.8, 96.4, 103.7) | box(-1.6, 2.2, 0.8, 4.2, 92.0, 98.8)
allowed[ear, :3] = False; allowed[ear, 4] = False
allowed[bride & (zz > 93) & ~ear, 3] = False                       # no gold on her face or hair
# white: eye windows + bride teeth (front)
b_face = box(-32, 6, -40, -6, 93, 122)
g_face = box(14, 52, -40, -8, 106, 132)
allowed[~(b_face | g_face), 2] = False
# black never on the gown below her hair, nor on his sherwani front torso except the watch
allowed[bride & (zz < 60), 1] = False
allowed[groom & (zz > 10) & (zz < 100) & ~box(38, 56, -40, 40, 54, 68), 1] = False
# skin never below the bride's hands / on his trousers and shoes
allowed[bride & (zz < 44), 0] = False
allowed[groom & (zz < 50), 0] = False
U = U * area[:, None]
U[~allowed] = 1e9

fa, fb, ev = meshops.face_adjacency(F, len(V))
L = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)))
convex = np.einsum("ij,ij->i", c[fb] - c[fa], nrm[fa]) < 0
lam = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0
w = lam * L * np.where(convex, np.exp(-(ang / 60.0) ** 2), np.exp(-(ang / 25.0) ** 2))
w[P[fa] != P[fb]] = 0.0                                   # people are cut apart later anyway
lab_ = np.where(allowed, U, np.inf).argmin(1)
energy = lambda lb: U[np.arange(n), lb].sum() + w[lb[fa] != lb[fb]].sum()
print(f"start E={energy(lab_):.0f}", flush=True)
for it in range(5):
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
    print(f"pass {it + 1} E={energy(lab_):.0f} changed {changed}", flush=True)
    if not changed:
        break
for _ in range(5):                                    # merge specks < 0.3 mm2 into the longest-border neighbour
    same = lab_[fa] == lab_[fb]
    nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False)
    small = np.bincount(comp, weights=area, minlength=nc)[comp] < 0.3
    d = ~same; a_, b_ = fa[d], fb[d]
    rows = np.r_[comp[a_], comp[b_]]; nb = np.r_[lab_[b_], lab_[a_]]; ln = np.r_[L[d], L[d]]; k = small[np.r_[a_, b_]]
    M = coo_matrix((ln[k], (rows[k], nb[k])), shape=(nc, K)).toarray()
    new = np.where(small & (M[comp].sum(1) > 0), M.argmax(1)[comp], lab_)
    new = np.where(allowed[np.arange(n), new], new, lab_)
    step = int((new != lab_).sum()); lab_ = new
    if not step:
        break
np.save(HERE / "labels.npy", lab_.astype(np.uint8))
for k in range(K):
    for p, nm in ((0, "bride"), (1, "groom")):
        s = (lab_ == k) & (P == p)
        if s.any():
            print(f"{nm:6s} {NAMES[k]:<7} {area[s].sum():8.0f} mm2  z {zz[s].min():5.1f}..{zz[s].max():5.1f}")
