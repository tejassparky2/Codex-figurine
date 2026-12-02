"""List every connected colour island (same label, face-adjacent) below 3 mm2 with its neighbour label and location."""
import numpy as np, trimesh, sys
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
NAMES = ['skin', 'black', 'white', 'green', 'yellow']
z = np.load(sys.argv[1] if len(sys.argv) > 1 else 'fixed2b.npz'); V, F, L = z['v'], z['f'].astype(np.int64), z['l'].astype(int)
m = trimesh.Trimesh(V, F, process=False); A = m.area_faces; c = m.triangles_center; a, b = m.face_adjacency.T
same = L[a] == L[b]; n = len(F)
nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (a[same], b[same])), shape=(n, n)), directed=False)
ca = np.bincount(comp, A, nc); lab = np.zeros(nc, int); lab[comp] = L
diff = ~same; nb = {}
for ci, lj, w in zip(np.r_[comp[a[diff]], comp[b[diff]]], np.r_[L[b[diff]], L[a[diff]]], np.r_[A[b[diff]], A[a[diff]]]):
    pass
# neighbour vote per component (edge-count weighted)
ea, eb = comp[a[diff]], comp[b[diff]]; la, lb = L[a[diff]], L[b[diff]]
vote = np.zeros((nc, 5)); np.add.at(vote, (ea, lb), 1); np.add.at(vote, (eb, la), 1)
cen = np.zeros((nc, 3)); np.add.at(cen, comp, c * A[:, None]); cen /= ca[:, None]
small = np.flatnonzero(ca < 3.0)
print('components', nc, 'small (<3 mm2):', len(small))
for k in [0.05, 0.2, 0.5, 1, 3]: print('  < %.2f mm2: %d' % (k, (ca < k).sum()))
np.savez('islands_v7.npz', comp=comp, ca=ca, lab=lab, vote=vote, cen=cen)
order = small[np.argsort(-ca[small])]
for ci in order[:80]:
    print('%-6s on %-6s %6.3f mm2 at (%6.1f %6.1f %6.1f)' % (NAMES[lab[ci]], NAMES[vote[ci].argmax()], ca[ci], *cen[ci]))
