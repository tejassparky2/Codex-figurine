"""teal_shirt_bust: broad material labels on printable.npz from face_rgb.npy by crease-aware alpha-expansion graph cut
(cap_bust label.py, same energy), 5 labels with region limits read off renders/bust-tex-grid.png.
0 skin (Apricot), 1 black (hair, beard, brows, irises, lashes, watch dial + strap), 2 white (eye whites, teeth),
3 green (shirt, Army Green), 4 gold (bracelet, ring, watch case). Front faces -Y. Writes materials.npy.
Prototypes: fixed hexes + medians of the texture in clear sample boxes (this texture, not the cap bust's)."""
import sys
import numpy as np, trimesh, maxflow
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, r'C:\Users\tejas\Documents\figurines\scripts')
from colorspace import srgb_to_lab
z = np.load('printable.npz'); V, F = z['v'], z['f']; mesh = trimesh.Trimesh(V, F, process=False)
rgb = np.load('face_rgb.npy').astype(float); c = mesh.triangles_center; n = len(F); area = mesh.area_faces
x, y, zz = c.T
K = 5
NAMES = ['skin', 'black', 'white', 'green', 'gold']
def box(x0, x1, z0, z1, front=True): return (x > x0) & (x < x1) & (zz > z0) & (zz < z1) & ((y < 0) if front else True)
SAMPLE = {0: box(-6, 6, 99, 104), 1: box(-8, 8, 112, 119, False), 3: box(-25, -10, 30, 50), 4: box(0.5, 2.5, 11, 20)}
HEX = {0: ['D89060', 'E8A070', 'C07850', 'B06840', 'E8A888', 'C88870', 'F0B890'],
       1: ['141414', '2A2A2C', '3C3C3E', '1E2A50', '23305A', '2A1E18', '4A4A4C'],
       2: ['F4F4F0', 'EEE8D0', 'E0D8C0', 'FFFFFF', 'D8D4CC'],
       3: ['0E6066', '0A5258', '147074', '1E7E84', '084048'],
       4: ['E0B850', 'C89830', 'F0D070', 'B08020', 'D8A840']}
feat = np.asarray(srgb_to_lab(rgb)); feat[:, 0] *= 0.6
U = np.zeros((n, K))
for k in range(K):
    P = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in HEX[k]], float)
    if k in SAMPLE and SAMPLE[k].sum() > 50:
        P = np.r_[P, np.percentile(rgb[SAMPLE[k]], [20, 50, 80], axis=0)]
    P = np.asarray(srgb_to_lab(P)); P[:, 0] *= 0.6
    U[:, k] = np.min(np.linalg.norm(feat[:, None] - P[None], axis=2), 1)
allowed = np.ones((n, K), bool)
eyes = box(-11.5, -1.0, 91.5, 98.0) | box(1.0, 11.0, 91.5, 98.5)
mouth = box(-7.5, 9.0, 78.5, 85.0)
gold_zone = (x > -1.2) & (x < 27) & (zz < 25)          # x > -1.2: no gold strip along the cuff hem (gate r2)
watch = (x > 0) & (x < 14) & (zz < 13.5)
hands = (x > -24) & (x < 31) & (zz < 26)
allowed[:, 4] = gold_zone
allowed[:, 2] = eyes | mouth
allowed[:, 1] = (zz > 66) | watch
allowed[:, 0] = (zz > 52) | hands
allowed[:, 3] = zz < 78
U = U * area[:, None]; U[~allowed] = 1e9
ei, ej = mesh.face_adjacency.T; ev = mesh.face_adjacency_edges
L = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1); ang = np.degrees(mesh.face_adjacency_angles)
lam, sigma, csig = float(sys.argv[1]) if len(sys.argv) > 1 else 4.0, 25.0, 60.0
w = lam * L * np.where(mesh.face_adjacency_convex, np.exp(-(ang / csig) ** 2), np.exp(-(ang / sigma) ** 2))
lab = U.argmin(1); energy = lambda lb: U[np.arange(n), lb].sum() + w[lb[ei] != lb[ej]].sum()
print('start E=%.0f' % energy(lab), flush=True)
for it in range(4):
    changed = 0
    for a in range(K):
        li, lj = lab[ei], lab[ej]; A = w * (li != lj); B = w * (li != a); C = w * (lj != a)
        lin = U[:, a] - U[np.arange(n), lab]; np.add.at(lin, ei, C - A); np.add.at(lin, ej, -C)
        g = maxflow.Graph[float](n, len(ei)); g.add_nodes(n); g.add_edges(ei, ej, B + C - A, np.zeros(len(ei)))
        g.add_grid_tedges(np.arange(n), np.maximum(lin, 0), np.maximum(-lin, 0)); g.maxflow()
        new = np.where(g.get_grid_segments(np.arange(n)), a, lab); changed += int((new != lab).sum()); lab = new
    print('pass %d E=%.0f changed %d' % (it + 1, energy(lab), changed), flush=True)
    if not changed:
        break
for _ in range(6):                                            # islands < 0.5 mm2 merge into the longest-border neighbour
    same = lab[ei] == lab[ej]
    nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (ei[same], ej[same])), shape=(n, n)), directed=False)
    small = np.bincount(comp, weights=area, minlength=nc)[comp] < 0.5
    d = ~same; a_, b_ = ei[d], ej[d]; rows = np.r_[comp[a_], comp[b_]]; nb = np.r_[lab[b_], lab[a_]]; ln = np.r_[L[d], L[d]]
    k = small[np.r_[a_, b_]]
    M = coo_matrix((ln[k], (rows[k], nb[k])), shape=(nc, K)).toarray()
    new = np.where(small & (M[comp].sum(1) > 0), M.argmax(1)[comp], lab)
    new = np.where(allowed[np.arange(n), new], new, lab); step = int((new != lab).sum()); lab = new
    if not step:
        break
np.save('materials.npy', lab.astype('u1'))
for k, nm in enumerate(NAMES):
    print('%-6s %8.1f mm2' % (nm, area[lab == k].sum()))
