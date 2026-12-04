"""teal_shirt_bust: smaller beard (owner 2026-12-04 "for bust smaller beard": cheek line lower + shorter under the chin).
Edits clean.npy in place (run right after clean_bust.py; design_bust.py reads it). Geodesic erosion of the beard
(label 1) on printable.npz, measured from two kinds of skin boundary only:
  * CHEEK: skin above/inside the beard at |theta| >= TH_MIN (the cheek pockets beside the goatee and the cheeks in
    front of the side bands), z 72-95, |theta| <= TH_EAR (not from the ears). Erodes CHEEK_MM, only beard at
    |theta| >= TH_MIN - 2: the moustache, goatee bars and chin tuft (|theta| < ~38) are kept as they are.
  * NECK: skin below the beard (z < NECK_Z). Erodes NECK_MM: the beard ends higher under the chin.
theta = angle round the neck axis (x 0.4, y 0), 0 = straight front, + toward +x."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
CHEEK_MM, NECK_MM = 2.5, 4.0
TH_MIN, TH_EAR, NECK_Z = 40.0, 78.0, 76.0
p = np.load('printable.npz'); V, F = p['v'], p['f']
lab = np.load('clean.npy').astype(np.int64); n = len(V)
c = V[F].mean(1); th = np.degrees(np.arctan2(c[:, 0] - 0.4, -c[:, 1])); z = c[:, 2]
e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; w = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)
G = coo_matrix((np.r_[w, w], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
beard_v = np.zeros(n, bool); beard_v[F[lab == 1].ravel()] = True
def dist_from(src_faces, limit):
    sv = np.unique(F[src_faces].ravel()); sv = sv[beard_v[sv]]            # skin vertices on the beard boundary
    if not len(sv): return np.full(len(F), np.inf), 0
    d = dijkstra(G, directed=False, indices=sv, limit=limit + 0.5, min_only=True)
    return d[F].mean(1), len(sv)
skin = lab == 0
cheek_src = skin & (np.abs(th) >= TH_MIN) & (np.abs(th) <= TH_EAR) & (z > 72) & (z < 95)
# neck skin = the skin component that holds the low front neck; skin pockets enclosed by the beard (the chin pockets
# beside the tuft reach z < 76) are NOT neck: r5 first run used every skin face below NECK_Z and ate 4 mm round them.
from scipy.sparse.csgraph import connected_components
fe = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; fe.sort(1); fid = np.tile(np.arange(len(F)), 3)
key = fe[:, 0].astype(np.int64)*n + fe[:, 1]; o = np.argsort(key, kind='stable'); ks = key[o]
same = ks[1:] == ks[:-1]; a, b = fid[o][:-1][same], fid[o][1:][same]; keep = skin[a] & skin[b]
A = coo_matrix((np.ones(keep.sum()), (a[keep], b[keep])), shape=(len(F), len(F)))
_, comp = connected_components(A, directed=False)
seed = skin & (z < 68) & (z > 60) & (np.abs(th) < 30)
neck_comp = np.unique(comp[seed]); neck_comp = neck_comp[np.bincount(comp[seed])[neck_comp] > 50]
neck_src = skin & np.isin(comp, neck_comp) & (z < NECK_Z) & (np.abs(th) < 100)
print('neck components', neck_comp, 'faces', int(neck_src.sum()))
dc, nc = dist_from(cheek_src, CHEEK_MM); dn, nn = dist_from(neck_src, NECK_MM)
cut_c = (lab == 1) & (dc < CHEEK_MM) & (np.abs(th) >= TH_MIN - 2) & (z < 95)
cut_n = (lab == 1) & (dn < NECK_MM) & (z < 82)
area = 0.5*np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
before = area[lab == 1].sum(); lab[cut_c | cut_n] = 0
np.save('clean.npy', lab.astype('u1'))
print('beard trim: cheek %.1f mm from %d boundary vertices -> %.1f mm2, neck %.1f mm from %d -> %.1f mm2; black %.0f -> %.0f mm2' % (
    CHEEK_MM, nc, area[cut_c].sum(), NECK_MM, nn, area[cut_n].sum(), before, area[lab == 1].sum()))
