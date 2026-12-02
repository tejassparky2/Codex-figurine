"""Weld exactly what a slicer would: vertices that are identical once written with 6 decimals (the 3MF writer's precision).
Faces that collapse are dropped, duplicate face pairs removed; then report edges shared by != 2 faces.  in -> out npz"""
import sys, numpy as np, trimesh
z = np.load(sys.argv[1]); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int)
vol0 = trimesh.Trimesh(V, F, process=False).volume
q = np.round(V, 6); u, inv = np.unique(q, axis=0, return_inverse=True); inv = inv.ravel()
F2 = inv[F]; keep = (F2[:, 0] != F2[:, 1]) & (F2[:, 1] != F2[:, 2]) & (F2[:, 0] != F2[:, 2])
print('vertices %d -> %d, degenerate faces dropped %d' % (len(V), len(u), (~keep).sum()))
F2, L2 = F2[keep], L[keep]
key = np.sort(F2, 1); _, ix, c = np.unique(key, axis=0, return_inverse=True, return_counts=True); dup = c[ix.ravel()] > 1
print('duplicate faces dropped', dup.sum()); F2, L2 = F2[~dup], L2[~dup]
e = np.sort(np.r_[F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]], 1); _, ce = np.unique(e, axis=0, return_counts=True)
m = trimesh.Trimesh(u, F2, process=False)
print('edges with >2 faces %d, open edges %d, watertight %s, volume %.3f -> %.3f, bodies %d' % ((ce > 2).sum(), (ce == 1).sum(), m.is_watertight, vol0, m.volume, m.body_count))
np.savez(sys.argv[2], v=u, f=F2.astype(np.int32), l=L2.astype('u1'))
