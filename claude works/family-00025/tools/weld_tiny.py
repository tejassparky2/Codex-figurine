"""Weld vertices closer than TOL mm (float32 leftovers of the manifold3d booleans at the new hands), drop the faces that
collapse, drop pairs of identical opposite faces, and report edge manifoldness. IN OUT TOL"""
import os, numpy as np, trimesh
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
E = os.environ.get
z = np.load(E('IN')); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l']
TOL = float(E('TOL', '1e-5')); n = len(V)
pr = cKDTree(V).query_pairs(TOL, output_type='ndarray')
lab = connected_components(coo_matrix((np.ones(len(pr)), (pr[:, 0], pr[:, 1])), shape=(n, n)), directed=False)[1]
rep = np.zeros(lab.max() + 1, np.int64); rep[lab[::-1]] = np.arange(n)[::-1]     # first vertex of each cluster
F2 = rep[lab][F]
keep = (F2[:, 0] != F2[:, 1]) & (F2[:, 1] != F2[:, 2]) & (F2[:, 0] != F2[:, 2])
F2, L2 = F2[keep], L[keep]
key = np.sort(F2, 1); _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
dup = cnt[inv] > 1; F2, L2 = F2[~dup], L2[~dup]
used = np.zeros(n, bool); used[F2.ravel()] = True; remap = -np.ones(n, np.int64); remap[used] = np.arange(used.sum())
V2 = V[used]; F2 = remap[F2]
Ec = np.sort(np.r_[F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]], 1); _, c = np.unique(Ec, axis=0, return_counts=True)
m = trimesh.Trimesh(V2, F2, process=False); nu = len(np.unique(np.round(V2, 6), axis=0))
print('pairs within %.0e mm: %d | collapsed faces %d, duplicate faces %d | edges not shared by 2: %d | coincident at 6 dp: %d | watertight %s, winding %s, bodies %d'
      % (TOL, len(pr), (~keep).sum(), dup.sum(), (c != 2).sum(), len(V2) - nu, m.is_watertight, m.is_winding_consistent, m.body_count))
np.savez(E('OUT'), v=V2, f=F2.astype(np.int32), l=L2)
