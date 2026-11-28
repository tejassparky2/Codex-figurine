"""Tiny navy islands inside white and white islands inside navy (< MAXA mm2, every neighbour the other colour) are
merged into their surroundings (left behind by the 28 Nov arm/sleeve relabel). IN OUT MAXA"""
import os, numpy as np, trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z = np.load(os.environ['IN']); V, F, L = z['v'], z['f'], z['l'].astype(int).copy(); MAXA = float(os.environ.get('MAXA', '2'))
m = trimesh.Trimesh(V, F, process=False); A = m.area_faces; a, b = m.face_adjacency.T; n = len(F)
for it in range(3):
    same = L[a] == L[b]
    comp = connected_components(coo_matrix((np.ones(same.sum()), (a[same], b[same])), shape=(n, n)), directed=False)[1]
    ca = np.bincount(comp, A); lab = np.zeros(comp.max() + 1, int); lab[comp] = L
    d = ~same; nbr = {}
    other = np.zeros((comp.max() + 1, 8)); np.add.at(other, (comp[a[d]], L[b[d]]), 1); np.add.at(other, (comp[b[d]], L[a[d]]), 1)
    tot = other.sum(1); dom = other.argmax(1)
    PA, PB = [int(t) for t in os.environ.get('PAIR', '2,3').split(',')]
    fix = (ca < MAXA) & (((lab == PB) & (dom == PA)) | ((lab == PA) & (dom == PB))) & (other.max(1) == tot) & (tot > 0)
    f = fix[comp]; print('pass %d: %d islands, %d faces, %.2f mm2' % (it, fix.sum(), f.sum(), A[f].sum()))
    if not f.any(): break
    L[f] = dom[comp][f]
np.savez(os.environ['OUT'], v=V, f=F, l=L.astype('u1'))
