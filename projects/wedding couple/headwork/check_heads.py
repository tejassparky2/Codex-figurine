"""Cheap pre-check on the head-only Tripo GLB (EXP-069 rules, zero credits)."""
import sys, numpy as np
sys.path.insert(0, "scripts")
from glbread import load_colored

GLB = "projects/wedding couple/models/couple_heads_textured.glb"
v, f, col = load_colored(GLB)[:3]
v = np.asarray(v, float); f = np.asarray(f, int); col = np.asarray(col, float)
if col.max() <= 1.001: col = col * 255.0
print("raw: %d verts  %d faces" % (len(v), len(f)))

ext = np.ptp(v, axis=0)
print("bbox extents (model units): X %.4f  Y %.4f  Z %.4f" % tuple(ext))
print("aspect  X/Y %.3f   X/Z %.3f   Y/Z %.3f" % (ext[0]/ext[1], ext[0]/ext[2], ext[1]/ext[2]))

# weld
key = np.round(v, 6)
uniq, inv = np.unique(key, axis=0, return_inverse=True)
acc = np.zeros((len(uniq),3)); cnt = np.zeros(len(uniq))
np.add.at(acc, inv, col); np.add.at(cnt, inv, 1.0)
vcol = acc / cnt[:,None]
vw = uniq; fw = inv[f]
fw = fw[(fw[:,0]!=fw[:,1]) & (fw[:,1]!=fw[:,2]) & (fw[:,0]!=fw[:,2])]
print("welded: %d verts  %d faces" % (len(vw), len(fw)))

E = np.sort(np.vstack([fw[:,[0,1]], fw[:,[1,2]], fw[:,[2,0]]]), axis=1)
u, c = np.unique(E, axis=0, return_counts=True)
print("open edges: %d   non-manifold edges: %d" % (int((c==1).sum()), int((c>2).sum())))

# connected bodies by shared vertex
import scipy.sparse as sp, scipy.sparse.csgraph as cg
n = len(vw)
A = sp.coo_matrix((np.ones(len(E)), (E[:,0], E[:,1])), shape=(n,n))
nb, lab = cg.connected_components(A + A.T, directed=False)
used = np.unique(fw)
sizes = np.bincount(lab[used], minlength=nb)
sizes = np.sort(sizes[sizes>0])[::-1]
print("bodies touching faces: %d   largest: %s" % (len(sizes), sizes[:8].tolist()))
np.savez("projects/wedding couple/headwork/mesh.npz", v=vw, f=fw, col=vcol)
