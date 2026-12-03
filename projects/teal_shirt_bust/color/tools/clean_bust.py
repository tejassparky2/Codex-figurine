"""teal_shirt_bust 3-D clean-up of materials.npy -> clean.npy (0 skin, 1 black, 2 white, 3 green, 4 gold)
1. back of the neck: black at z < 84 behind the ears (y > 0) = collar shadow -> skin above the collar / green on it
2. nostril specks (black/white under the nose) -> skin
3. black/skin boundary (hair, beard, brows) smoothed by a vertex share field, eyes and mouth windows excluded
4. green/skin boundary (collar, cuffs) smoothed the same way
5. islands < 0.8 mm2 merged into the longest-border neighbour (eyes, mouth, watch, ring kept)"""
import numpy as np, trimesh
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
z = np.load('printable.npz'); V, F = z['v'], z['f']; m = trimesh.Trimesh(V, F, process=False)
lab = np.load('materials.npy').astype(int); area = m.area_faces; c = m.triangles_center; nv = len(V); x, y, zz = c.T
NAMES = ['skin', 'black', 'white', 'green', 'gold']
def box(x0, x1, z0, z1): return (x > x0) & (x < x1) & (zz > z0) & (zz < z1) & (y < 0)
nape = (y > 5.5) & (zz < 84) & (zz > 66) & (lab == 1)
green_d = np.load('face_rgb.npy').astype(float)
lab[nape] = 0; print('nape black -> skin %.2f mm2' % area[nape].sum())
# collar stand behind the neck: green up to the sculpted crease where the neck enters the collar (dihedral > 45 deg,
# z 80.0 at the centre back, ~76 at +-50 deg), skin above it. The texture had the stand dark (shadow) and ragged.
ang = np.degrees(m.face_adjacency_angles); ev_ = m.face_adjacency_edges; mid = V[ev_].mean(1)
th_e = np.degrees(np.arctan2(mid[:, 1], mid[:, 0]))
se = (mid[:, 1] > -2) & (mid[:, 2] > 75) & (mid[:, 2] < 84) & (np.abs(mid[:, 0]) < 16) & (ang > 45)
bins = np.arange(35, 146, 5.0); cz = []
for t0 in bins:
    k = se & (th_e >= t0 - 5) & (th_e < t0 + 5); cz.append(np.median(mid[k, 2]) if k.sum() >= 8 else np.nan)
cz = np.array(cz); ok_ = ~np.isnan(cz); bins, cz = bins[ok_], cz[ok_]
th_f = np.degrees(np.arctan2(y, x)); creasez = np.interp(th_f, bins, cz)
coll = (th_f > bins[0]) & (th_f < bins[-1]) & (zz > 72) & (zz < 84) & np.isin(lab, [0, 1, 3])
newc = np.where(zz < creasez, 3, 0)
print('collar stand: %.1f mm2 relabelled (crease z %.2f..%.2f over theta %g..%g)' % (
    area[coll & (newc != lab)].sum(), cz.min(), cz.max(), bins[0], bins[-1]))
lab[coll] = newc[coll]
nose = box(-5, 5, 84, 90.5) & np.isin(lab, [1, 2]); lab[nose] = 0; print('nostril specks -> skin %.2f mm2' % area[nose].sum())
eyes = box(-12, -0.5, 91, 99) | box(0.5, 12, 91, 99.5); mouth = box(-8, 9.5, 77.5, 85.5)
feat = eyes | mouth
e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]
A0 = coo_matrix((np.ones(2*len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(nv, nv)).tocsr(); A0.data[:] = 1
def smooth(use, hi, lo, it):
    global lab
    w = np.where(use, area, 0.0); b = np.where(use & (lab == hi), area, 0.0)
    num = np.bincount(F.ravel(), np.repeat(b, 3), nv); den = np.bincount(F.ravel(), np.repeat(w, 3), nv)
    has = den > 0; s = np.where(has, num/np.maximum(den, 1e-30), 0)
    hd = diags(has.astype(float)); A = hd @ A0 @ hd + hd; A = diags(1/np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    for _ in range(it): s = np.where(has, A @ s, 0)
    new = lab.copy(); fs = s[F].mean(1); new[use] = np.where(fs[use] > 0.5, hi, lo)
    print('%s/%s re-decided %.1f mm2' % (NAMES[hi], NAMES[lo], area[new != lab].sum())); lab = new
smooth((zz > 60) & np.isin(lab, [0, 1]) & ~feat, 1, 0, 8)
smooth((zz > 74) & (zz < 102) & (np.abs(x) > 10.5) & np.isin(lab, [0, 1]) & ~feat, 1, 0, 150)   # sideburns + jaw band: stubble speckle
smooth((zz > 30) & np.isin(lab, [0, 3]) & ~((zz < 26) & (x > -24) & (x < 31) & (y < -10)), 3, 0, 6)
ei, ej = m.face_adjacency.T; ev = m.face_adjacency_edges; L = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1); n = len(F)
keep = feat | ((zz < 26) & np.isin(lab, [1, 4]))
for _ in range(6):
    same = lab[ei] == lab[ej]; nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (ei[same], ej[same])), shape=(n, n)), directed=False)
    ca = np.bincount(comp, weights=area, minlength=nc); small = (ca < 2.0)[comp] & ~keep
    d = ~same; a_, b_ = ei[d], ej[d]; rows = np.r_[comp[a_], comp[b_]]; nb = np.r_[lab[b_], lab[a_]]; ln = np.r_[L[d], L[d]]; k = small[np.r_[a_, b_]]
    M = coo_matrix((ln[k], (rows[k], nb[k])), shape=(nc, 5)).toarray(); new = np.where(small & (M[comp].sum(1) > 0), M.argmax(1)[comp], lab)
    st = int((new != lab).sum()); lab = new
    if not st: break
np.save('clean.npy', lab.astype('u1'))
for k, nm in enumerate(NAMES): print('%-6s %8.1f mm2' % (nm, area[lab == k].sum()))
