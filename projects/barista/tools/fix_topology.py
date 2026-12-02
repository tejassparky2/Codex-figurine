"""Orca reported "12 non-manifold edges (Repair)" on the barista. Never use Orca's Repair on a painted file (it can
rebuild the mesh and drop paint). Fix it here instead, labels carried face-by-face:
 1. weld micro edges (< 0.005 mm, left by the exact colour cuts) by collapsing them, dropping the faces that collapse;
 2. split every edge shared by more than 2 faces (the 1 inherited from the Tripo model) by giving each face fan its
    own copy of the edge's vertices.
in tools/r4.npz -> out tools/r5.npz; asserts every edge is shared by exactly 2 faces and the volume is unchanged."""
import numpy as np, trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z = np.load('tools/r4.npz'); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int)
vol0 = trimesh.Trimesh(V, F, process=False).volume
# 1) micro-edge collapse (union-find on short edges)
for it in range(5):
    E = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; ln = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)
    short = E[ln < 0.005]
    if not len(short): break
    n = len(V); g = coo_matrix((np.ones(len(short)), (short[:, 0], short[:, 1])), shape=(n, n))
    _, lab = connected_components(g, directed=False)
    rep = np.zeros(n, np.int64); order = np.argsort(lab, kind='stable'); first = np.r_[True, lab[order][1:] != lab[order][:-1]]
    rep_of_lab = np.zeros(lab.max() + 1, np.int64); rep_of_lab[lab[order][first]] = order[first]; rep = rep_of_lab[lab]
    cnt = np.bincount(lab); multi = cnt[lab] > 1
    sums = np.zeros((lab.max() + 1, 3)); np.add.at(sums, lab, V); V = np.where(multi[:, None], (sums / cnt[:, None])[lab], V)
    F = rep[F]; keep = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    print('pass %d: %d short edges collapsed, %d faces removed' % (it, len(short), (~keep).sum())); F, L = F[keep], L[keep]
# remove duplicate faces (same vertex set) that a collapse can create: both copies go
key = np.sort(F, 1); u, inv, c = np.unique(key, axis=0, return_inverse=True, return_counts=True); dup = c[inv.ravel()] > 1
if dup.any(): print('duplicate faces removed:', dup.sum()); F, L = F[~dup], L[~dup]
# 2) split edges with more than 2 faces
def bad_edges(F):
    e = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); u, c = np.unique(e, axis=0, return_counts=True); return u[c > 2], u[c == 1]
nm, op = bad_edges(F); print('edges with >2 faces:', len(nm), ' open edges:', len(op))
for a, b in nm:
    for v in (a, b):
        fan = np.flatnonzero((F == v).any(1))
        # faces around v connected through edges other than (a,b)
        idx = {f: i for i, f in enumerate(fan)}; parent = list(range(len(fan)))
        def find(i):
            while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
            return i
        edge_owner = {}
        for f in fan:
            for x, y in ((F[f, 0], F[f, 1]), (F[f, 1], F[f, 2]), (F[f, 2], F[f, 0])):
                if v not in (x, y): continue
                k = (min(x, y), max(x, y))
                if k == (min(a, b), max(a, b)): continue
                if k in edge_owner: parent[find(idx[f])] = find(idx[edge_owner[k]])
                else: edge_owner[k] = f
        groups = {}
        for f in fan: groups.setdefault(find(idx[f]), []).append(f)
        for gi, (_, fs) in enumerate(sorted(groups.items())):
            # every fan gets its own copy, nudged 0.01 mm toward its own faces: slicers weld coincident vertices,
            # which would rebuild the non-manifold edge
            ctr = V[F[fs]].reshape(-1, 3).mean(0); d = ctr - V[v]; d /= max(np.linalg.norm(d), 1e-9)
            V = np.vstack([V, V[v] + 0.01 * d]); nv = len(V) - 1
            for f in fs: F[f][F[f] == v] = nv
nm, op = bad_edges(F); m = trimesh.Trimesh(V, F, process=False)
print('after: edges with >2 faces %d, open edges %d, watertight %s, volume %.3f -> %.3f mm3, bodies %d' % (len(nm), len(op), m.is_watertight, vol0, m.volume, m.body_count))
assert len(nm) == 0 and len(op) == 0 and abs(m.volume - vol0) < 1e-3 * vol0
used = np.zeros(len(V), bool); used[F.ravel()] = True; remap = np.cumsum(used) - 1
np.savez('tools/r5.npz', v=V[used], f=remap[F].astype(np.int32), l=L.astype('u1'))
