"""Cap bust: broad material labels on printable.npz from the per-face texture (face_rgb.npy) by crease-aware
alpha-expansion graph cut (same energy as the couple/man-with-drink label.py), with region limits.
Finish labels: 0 skin (Apricot), 1 black (hair, brows, irises, lashes), 2 white (cap, teeth, eye whites, chest logo),
3 blue (shirt, cap logo). Front faces -Y. Writes materials.npy."""
import sys, numpy as np, trimesh, maxflow
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
TK = r'C:\Users\tejas\Documents\Codex-figurine\wedding-u1-skill\toolkit\scripts'; sys.path.insert(0, TK)
from colorize_3mf import srgb_to_lab
z = np.load('printable.npz'); V, F = z['v'], z['f']; mesh = trimesh.Trimesh(V, F, process=False)
rgb = np.load('face_rgb.npy').astype(float); c = mesh.triangles_center; n = len(F); area = mesh.area_faces
K = 4
PROTO = {0: ['E8955E', 'D9824C', 'F0A26C', 'C8784A', 'B86A40', 'E09070', 'D88878', 'C57A6A', 'F2B08A'],   # skin incl. lips/shadow
         1: ['4A4A4C', '3A3A3C', '5C5C5E', '2A2A2C', '5A4434', '3C2C22', '1C1814', '6A6A6C'],             # hair, brows, irises
         2: ['F4F4F4', 'E8EAEC', 'D4D8DC', 'C4C8CE', 'FFFFFF', 'EEE6D4', 'DCD2BE'],                       # cap, teeth, whites, logo
         3: ['24406C', '1E3660', '2E4C7C', '182C50', '34548A', '203A66']}                                  # shirt, cap logo
feat = srgb_to_lab(rgb); feat[:, 0] *= 0.6
U = np.zeros((n, K))
for k, hexes in PROTO.items():
    P = srgb_to_lab(np.array([[int(h[i:i+2], 16) for i in (0, 2, 4)] for h in hexes], float)); P[:, 0] *= 0.6
    U[:, k] = np.min(np.linalg.norm(feat[:, None] - P[None], axis=2), 1)
x, y, zz = c.T
def box(x0, x1, z0, z1, front=True): return (x > x0) & (x < x1) & (zz > z0) & (zz < z1) & ((y < 0) if front else True)
allowed = np.ones((n, K), bool)
caplogo = box(-8, 4, 110, 120)
chestlogo = box(12, 29, 8, 28)
eyes = box(-15, -4, 85.5, 90.5) | box(3, 14, 85.5, 90.5)
mouth = box(-11, 10, 68.5, 75.5)
allowed[:, 3] = (zz < 66) | caplogo                                     # blue: shirt + cap logo
allowed[:, 2] = (zz > 95) | chestlogo | eyes | mouth                   # white: cap, logo, eyes, teeth (never the nose)
allowed[zz < 60, 1] = False                                            # black: head only
allowed[(zz < 44) & ~((y < 0) & (np.abs(x) < 12) & (zz > 40)), 0] = False   # skin: not on the shirt
allowed[caplogo & (zz > 112), 0] = False
U = U*area[:, None]; U[~allowed] = 1e9
ei, ej = mesh.face_adjacency.T; ev = mesh.face_adjacency_edges
L = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1); ang = np.degrees(mesh.face_adjacency_angles)
lam, sigma, csig = float(sys.argv[1]) if len(sys.argv) > 1 else 4.0, 25.0, 60.0
w = lam*L*np.where(mesh.face_adjacency_convex, np.exp(-(ang/csig)**2), np.exp(-(ang/sigma)**2))
lab = U.argmin(1); energy = lambda lb: U[np.arange(n), lb].sum() + w[lb[ei] != lb[ej]].sum()
print('start E=%.0f' % energy(lab), flush=True)
for it in range(4):
    changed = 0
    for a in range(K):
        li, lj = lab[ei], lab[ej]; A = w*(li != lj); B = w*(li != a); C = w*(lj != a)
        lin = U[:, a] - U[np.arange(n), lab]; np.add.at(lin, ei, C - A); np.add.at(lin, ej, -C)
        g = maxflow.Graph[float](n, len(ei)); g.add_nodes(n); g.add_edges(ei, ej, B + C - A, np.zeros(len(ei)))
        g.add_grid_tedges(np.arange(n), np.maximum(lin, 0), np.maximum(-lin, 0)); g.maxflow()
        new = np.where(g.get_grid_segments(np.arange(n)), a, lab); changed += int((new != lab).sum()); lab = new
    print('pass %d E=%.0f changed %d' % (it + 1, energy(lab), changed), flush=True)
    if not changed: break
for _ in range(6):                                            # islands < 0.5 mm2 merge into the longest-border neighbour
    same = lab[ei] == lab[ej]; nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (ei[same], ej[same])), shape=(n, n)), directed=False)
    small = np.bincount(comp, weights=area, minlength=nc)[comp] < 0.5
    d = ~same; a_, b_ = ei[d], ej[d]; rows = np.r_[comp[a_], comp[b_]]; nb = np.r_[lab[b_], lab[a_]]; ln = np.r_[L[d], L[d]]; k = small[np.r_[a_, b_]]
    M = coo_matrix((ln[k], (rows[k], nb[k])), shape=(nc, K)).toarray(); new = np.where(small & (M[comp].sum(1) > 0), M.argmax(1)[comp], lab)
    new = np.where(allowed[np.arange(n), new], new, lab); step = int((new != lab).sum()); lab = new
    if not step: break
np.save('materials.npy', lab.astype('u1'))
for k, nm in enumerate(['skin', 'black', 'white', 'blue']): print('%-6s %8.1f mm2' % (nm, area[lab == k].sum()))
