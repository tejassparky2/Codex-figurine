"""Family 70th: finish-colour labels on printable.npz (graph cut on Lab texture distance + person-region rules).
Labels (finish colours, shelf spools):
  0 skin (Apricot)  1 black  2 white  3 light blue  4 silver  5 dark brown  6 red  7 gold  8 tan  9 pink
Bodies: 0 grandpa | 1 grandma (x<-6) + dad (behind, head x -8..35) + girl (front, x -12..22, z<86)
        | 2 boy (x 30..58, z<97) + mom (x>45).   Front faces -Y, Z up, 150 mm (grid_front.png).
Rules come from the owner's art and spools:
  - grandpa: never brown; the back of his head (Tripo bleed) cannot be black -> silver;
  - red + gold only on grandma's kurta zone and mom's stripes/shoes (red);
  - pink only on the girl; dark brown only for the girl's and mom's hair; tan only dad's shorts / boy's trousers;
  - light blue only grandpa's shirt and the boy's glasses; silver: grandparents' hair, grandma's shoes, belt buckle;
  - eyes: no brown (printed eyes are black irises, designed later).
out: labels.npy
"""
import sys
from pathlib import Path

import numpy as np
import maxflow
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import meshops  # noqa: E402
from colorspace import srgb_to_lab  # noqa: E402

HERE = Path(__file__).resolve().parent
z = np.load(HERE / "printable.npz")
V, F, B, rgb = z["v"], z["f"].astype(np.int64), z["body"], z["rgb"].astype(float)
n = len(F)
nrm, area = meshops.face_normals_areas(V, F)
c = V[F].mean(1)
x, y, zz = c.T
NAMES = ["skin", "black", "white", "lightblue", "silver", "brown", "red", "gold", "tan", "pink"]
K = len(NAMES)
PROTO = {0: ["EE9143", "D87F3A", "EE9346", "DE8232", "EE9240", "CC6747", "F4A868"],
         1: ["1B1612", "1D0F09", "1C100B", "2A1A12", "0E0C0C"],
         2: ["F1DBD0", "F5E3D9", "EBCABC", "EDC3A9", "FAF4EE"],
         3: ["619AE7", "158CB5", "4F86D0"],
         4: ["9C8A84", "82736D", "63514A", "B4A19A", "6E615D", "958581"],
         5: ["3A1B0B", "34190C", "3D2213"],
         6: ["750810", "D61341", "A01020", "8C0C18"],
         7: ["E0A030", "D89028", "ECB050", "E88C1D", "F09728", "B86D18", "B05619"],
         8: ["A16837", "E5A161", "C08050"],
         9: ["F28F98", "E87888", "F4A0B0"]}
LUMA = 0.5
feat = srgb_to_lab(rgb / 255.0) if rgb.max() > 1.5 else srgb_to_lab(rgb)
feat = np.asarray(feat, float); feat[:, 0] *= LUMA
U = np.zeros((n, K))
for k, hexes in PROTO.items():
    P = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in hexes], float) / 255.0
    P = np.asarray(srgb_to_lab(P), float); P[:, 0] *= LUMA
    U[:, k] = np.min(np.linalg.norm(feat[:, None] - P[None], axis=2), 1)

# people come from segment_people.py (graph cut on the geometry); the old box masks put false colour
# edges at x = 58 (mom's hair black behind the boy, the boy's hair brown beside her)
person = np.load(HERE / "person.npy")
gp, grandma, dad, girl, mom, boy = (person == k for k in range(6))
face_zone = (zz > 95) | (girl & (zz > 55)) | (boy & (zz > 62))
eyes = face_zone & (y < -8)

allowed = np.ones((n, K), bool)
allowed[gp, 5] = False
allowed[gp & (zz > 100) & (y > -6), 1] = False                       # back of grandpa's head: silver, not black
allowed[~(grandma | mom), 6] = False                                    # red
allowed[~(grandma & (zz < 96)), 7] = False                             # gold
allowed[~girl, 9] = False                                               # pink: girl only (mom's stripes/shoes print red)
allowed[~(girl & (zz > 25)) & ~(mom & (zz > 70)), 5] = False   # brown hair: girl + mom only
allowed[~((dad & (zz > 18) & (zz < 58)) | (boy & (zz < 52))), 8] = False  # tan
allowed[~((gp & (zz > 50) & (zz < 102)) | (boy & (zz > 70) & (zz < 86))), 3] = False  # light blue
allowed[~((gp & ((zz > 100) | ((zz > 60) & (zz < 68)))) | (grandma & ((zz > 95) | (zz < 14)))), 4] = False  # silver
allowed[gp & (zz < 100) & ~((zz > 60) & (zz < 68)), 4] = False
# hair of mom and girl prints dark brown: black only in their eye windows
girl_eyes = girl & (((x > 1) & (x < 9) & (zz > 59) & (zz < 69)) | ((x > 10) & (x < 18) & (zz > 60) & (zz < 70))) & (y < -14)
mom_eyes = mom & (((x > 47) & (x < 58) & (zz > 102) & (zz < 114)) | ((x > 59) & (x < 71) & (zz > 104) & (zz < 115))) & (y < -10)
allowed[(girl & (zz > 40)) & ~girl_eyes, 1] = False
allowed[mom & ~mom_eyes, 1] = False                              # mom: black = eyes only (a speck at z 67 broke her pause plan)
allowed[girl_eyes | mom_eyes, 5] = False          # irises print black
# grandma: black only on her face (glasses, eyes, brows); her hem band is gold, never skin
allowed[grandma & ~((zz > 96) & (zz < 126) & (y < -5)), 1] = False
allowed[grandma & (zz > 14) & (zz < 27), 0] = False
# stray specks that stretch a colour's height range (and so the pause plan): keep each colour where it belongs
allowed[gp & ~((zz > 103) & (zz < 119) & (y < -12)), 2] = False      # grandpa: white = eyes only
allowed[girl & ~girl_eyes, 1] = False                                 # girl: black = eyes only
allowed[dad & (zz < 100), 1] = False                                  # dad: black = hair (and brows/eyes)
allowed[boy & (zz < 60), 1] = False                                   # boy: black = hair and eyes
cap = (zz < 0.05) & (nrm[:, 2] < -0.95)
U = U * area[:, None]
U[~allowed] = 1e9
U[cap] = 0

fa, fb, ev = meshops.face_adjacency(F, len(V))
L = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
cosang = np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)
ang = np.degrees(np.arccos(cosang))
convex = np.einsum("ij,ij->i", c[fb] - c[fa], nrm[fa]) < 0
lam = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0
w = lam * L * np.where(convex, np.exp(-(ang / 60.0) ** 2), np.exp(-(ang / 25.0) ** 2))
lab0 = np.where(allowed, U, np.inf).argmin(1)
lab = lab0.copy()
energy = lambda lb: U[np.arange(n), lb].sum() + w[lb[fa] != lb[fb]].sum()
print(f"start E={energy(lab):.0f}", flush=True)
for it in range(5):
    changed = 0
    for a in range(K):
        li, lj = lab[fa], lab[fb]
        A = w * (li != lj); Bc = w * (li != a); Cc = w * (lj != a)
        lin = U[:, a] - U[np.arange(n), lab]
        np.add.at(lin, fa, Cc - A); np.add.at(lin, fb, -Cc)
        g = maxflow.Graph[float](n, len(fa)); g.add_nodes(n)
        g.add_edges(fa, fb, Bc + Cc - A, np.zeros(len(fa)))
        g.add_grid_tedges(np.arange(n), np.maximum(lin, 0), np.maximum(-lin, 0)); g.maxflow()
        new = np.where(g.get_grid_segments(np.arange(n)), a, lab)
        new = np.where(allowed[np.arange(n), new], new, lab)
        changed += int((new != lab).sum()); lab = new
    print(f"pass {it + 1} E={energy(lab):.0f} changed {changed}", flush=True)
    if not changed:
        break
# merge specks < 0.3 mm2 into the neighbour with the longest shared border
for _ in range(5):
    same = lab[fa] == lab[fb]
    nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False)
    small = np.bincount(comp, weights=area, minlength=nc)[comp] < 0.3
    d = ~same; a_, b_ = fa[d], fb[d]
    rows = np.r_[comp[a_], comp[b_]]; nb = np.r_[lab[b_], lab[a_]]; ln = np.r_[L[d], L[d]]; k = small[np.r_[a_, b_]]
    M = coo_matrix((ln[k], (rows[k], nb[k])), shape=(nc, K)).toarray()
    new = np.where(small & (M[comp].sum(1) > 0), M.argmax(1)[comp], lab)
    new = np.where(allowed[np.arange(n), new], new, lab)
    step = int((new != lab).sum()); lab = new
    if not step:
        break
np.save(HERE / "labels.npy", lab.astype(np.uint8))
for k in range(K):
    s = lab == k
    if s.any():
        print(f"{NAMES[k]:<10} {area[s].sum():8.0f} mm2  z {zz[s].min():5.1f}..{zz[s].max():5.1f}  bodies {sorted(set(B[s].tolist()))}")
