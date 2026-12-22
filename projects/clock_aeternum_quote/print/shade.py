"""split vertices at sharp edges: the renderer then shades flat faces flat"""
import numpy as np
def sharp(v, f, deg=30):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-20; F = len(f); E = np.sort(np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], axis=1); t = np.tile(np.arange(F), 3); ca = np.r_[np.zeros(F, int), np.ones(F, int), np.full(F, 2)]
    o = np.lexsort((E[:, 1], E[:, 0])); s_ = np.all(E[o][1:] == E[o][:-1], axis=1); i, j = o[:-1][s_], o[1:][s_]; ok = np.sum(n[t[i]] * n[t[j]], axis=1) > np.cos(np.radians(deg)); i, j = i[ok], j[ok]; r, c = [], []
    cor = lambda e, vert: t[e] + F * np.argmax(f[t[e]] == vert[:, None], axis=1)
    for k in (0, 1): r.append(cor(i, E[i, k])); c.append(cor(j, E[j, k]))
    r, c = np.concatenate(r), np.concatenate(c); m, lab = connected_components(coo_matrix((np.ones(len(r)), (r, c)), (3 * F, 3 * F)), directed=False); nv = np.zeros((m, 3)); nv[lab] = v[f.T.ravel()]; return nv, lab.reshape(3, F).T.astype(np.int32)
