"""bride-5: the skin patch on her right gown flank under the cape (texture bleed, 219 mm2, borders only gold) -> gold"""
import sys, os, shutil, numpy as np
sys.path.insert(0, '.')
import r6
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ind, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
shutil.copy(ind + '/groom.npz', out + '/groom.npz')
d = r6.load(ind + '/bride.npz')
def flank(d, seed=(-18.19, -4.05, 55.71), log=print):
    V, F, L = d['v'], d['f'], d['l']; cen = V[F].mean(1); _, ar = r6.normals(V, F)
    fa, fb = r6.adjacency(F); same = (L[fa] == L[fb]) & (L[fa] == r6.SKIN)
    g = coo_matrix((np.ones(same.sum(), bool), (fa[same], fb[same])), shape=(len(F), len(F)))
    n, comp = connected_components(g, directed=False)
    j = np.flatnonzero(L == r6.SKIN); k = j[np.argmin(np.linalg.norm(cen[j] - np.array(seed), axis=1))]
    m = comp == comp[k]
    e = m[fa] ^ m[fb]; other = np.where(m[fa[e]], fb[e], fa[e])
    nb = np.unique(L[other]); area = float(ar[m].sum())
    if not (100 < area < 300) or set(nb.tolist()) != {r6.GOLD} or (d['protect'][m] | d['cap'][m]).any():
        log(f'    flank: skipped (area {area:.1f}, neighbours {nb})'); return d
    L = L.copy(); L[m] = r6.GOLD; d = dict(d); d['l'] = L
    log(f'    flank: {m.sum()} faces, {area:.1f} mm2 skin -> gold (z {cen[m, 2].min():.1f}..{cen[m, 2].max():.1f})')
    return d
d = flank(d)
r6.save(out + '/bride.npz', d)
