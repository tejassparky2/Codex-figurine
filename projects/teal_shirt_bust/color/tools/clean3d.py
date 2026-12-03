"""Cap bust, 3-D clean-up of materials.npy -> r2/final2.npy
1. nostril specks (white/black in the texture under the nose) -> skin
2. mouth: anything black near the mouth -> skin (owner rule: never black in a mouth); the dark mouth corners stay skin
3. hair/skin boundary smoothed all round the head (vertex share field, ITER one-ring passes), features excluded
4. white speck islands on skin / skin specks on the cap merged (< 0.8 mm2)"""
import numpy as np, trimesh
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
ITER = 8
z = np.load('printable.npz'); V, F = z['v'], z['f']; m = trimesh.Trimesh(V, F, process=False)
lab = np.load('materials.npy').astype(int); area = m.area_faces; c = m.triangles_center; nv = len(V); x, y, zz = c.T
def box(x0, x1, z0, z1): return (x > x0) & (x < x1) & (zz > z0) & (zz < z1) & (y < -5)
nose = box(-5.5, 5.5, 75.5, 81) & np.isin(lab, [1, 2]); lab[nose] = 0; print('nostril specks -> skin: %.2f mm2' % area[nose].sum())
mouth = box(-10, 9.5, 68.5, 76) & (lab == 1); lab[mouth] = 0; print('black in/around the mouth -> skin: %.2f mm2' % area[mouth].sum())
FEAT = [(-16, 15.5, 84.5, 95.0), (-10, 9.5, 68.5, 76)]
feat = np.zeros(len(F), bool)
for b in FEAT: feat |= box(*b) & (y < 0)
use = (zz > 60) & np.isin(lab, [0, 1]) & ~feat
w = np.where(use, area, 0.0); blk = np.where(use & (lab == 1), area, 0.0)
num = np.bincount(F.ravel(), np.repeat(blk, 3), nv); den = np.bincount(F.ravel(), np.repeat(w, 3), nv)
has = den > 0; s = np.where(has, num/np.maximum(den, 1e-30), 0)
e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]
A = coo_matrix((np.ones(2*len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(nv, nv)).tocsr(); A.data[:] = 1
hd = diags(has.astype(float)); A = hd @ A @ hd + hd; A = diags(1/np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
for _ in range(ITER): s = np.where(has, A @ s, 0)
new = lab.copy(); fs = s[F].mean(1); new[use] = np.where(fs[use] > 0.5, 1, 0)
print('hair/skin re-decided %.1f mm2' % area[new != lab].sum()); lab = new
ei, ej = m.face_adjacency.T; ev = m.face_adjacency_edges; L = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1); n = len(F)
for _ in range(6):
    same = lab[ei] == lab[ej]; nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (ei[same], ej[same])), shape=(n, n)), directed=False)
    ca = np.bincount(comp, weights=area, minlength=nc); small = (ca < 0.8)[comp] & ~feat
    d = ~same; a_, b_ = ei[d], ej[d]; rows = np.r_[comp[a_], comp[b_]]; nb = np.r_[lab[b_], lab[a_]]; ln = np.r_[L[d], L[d]]; k = small[np.r_[a_, b_]]
    M = coo_matrix((ln[k], (rows[k], nb[k])), shape=(nc, 4)).toarray(); new = np.where(small & (M[comp].sum(1) > 0), M.argmax(1)[comp], lab)
    st = int((new != lab).sum()); lab = new
    if not st: break
np.save('r2/final2.npy', lab.astype('u1'))
for k, nm in enumerate(['skin', 'black', 'white', 'blue']): print('%-6s %8.1f mm2' % (nm, area[lab == k].sum()))
