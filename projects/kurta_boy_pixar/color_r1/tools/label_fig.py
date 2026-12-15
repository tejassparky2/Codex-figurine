"""kurta_boy_pixar copy of white_tee_jeans/color/tools/label_fig.py: classes, prototypes and region limits changed only.
Labels 0 skin (Apricot), 1 black (hair, brows), 2 white (kurta, pyjama, eye whites), 3 brown (loafers).
white_tee_jeans (from teal_shirt_bust label_bust.py): broad material labels on printable.npz from face_rgb.npy by crease-aware alpha-expansion graph cut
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
K = 4
NAMES = ['skin', 'black', 'white', 'brown']
def box(x0, x1, z0, z1, front=True): return (x > x0) & (x < x1) & (zz > z0) & (zz < z1) & ((y < 0) if front else True)
SAMPLE = {0: box(-4, 4, 92, 96), 1: box(-12, 12, 125, 135, False) & (y > 5), 2: box(-8, 8, 45, 60), 3: (zz < 3) & (zz > 0.5)}
HEX = {0: ['E8955A', 'F0A060', 'D88048', 'C87040', 'F4B080', 'E0A070'],
       1: ['141414', '2A1E18', '3A2A20', '4A3020', '1A1210', '2A2A2C'],
       2: ['F4F4F0', 'FFFFFF', 'F0E0B0', 'F2DCA0', 'EEE8D0', 'E8D4A0'],
       3: ['7A3A1A', '5A2A14', '8A4A22', '6A3418', '9A5428', '4C2C21']}
feat = np.asarray(srgb_to_lab(rgb)); feat[:, 0] *= 0.6
U = np.zeros((n, K))
for k in range(K):
    P = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in HEX[k]], float)
    if k in SAMPLE and SAMPLE[k].sum() > 50:
        P = np.r_[P, np.percentile(rgb[SAMPLE[k]], [20, 50, 80], axis=0)]
    P = np.asarray(srgb_to_lab(P)); P[:, 0] *= 0.6
    U[:, k] = np.min(np.linalg.norm(feat[:, None] - P[None], axis=2), 1)
allowed = np.ones((n, K), bool)
eyes = box(-17, -1.0, 101, 116) | box(1.0, 17, 103, 119)
allowed[:, 1] = zz > 86          # hair, brows, lashes, irises (head z 79-134)
allowed[:, 0] = (zz > 35) | (zz < 12)   # face, neck, hands at the pockets; bare instep in the loafers
allowed[:, 2] = (zz < 84) | eyes
allowed[:, 3] = zz < 12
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
