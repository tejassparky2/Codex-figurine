"""crumbs.py IN.npz OUT.npz [MAX_MM2=.25]: every stray colour piece smaller than MAX takes the colour it touches most (eye dots .28 mm2 and bigger stay)."""
import sys, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
I, O = sys.argv[1:3]; M = float(sys.argv[3]) if len(sys.argv) > 3 else .25
z = np.load(I); v = z['v'].astype(float); f = z['f'].astype(np.int64); l = z['l'].astype(int).copy(); l0 = l.copy()
a = v[f]; ar = .5 * np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1)
E = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1); k = E[:, 0] * len(v) + E[:, 1]; o = np.argsort(k, kind='stable'); fi = np.tile(np.arange(len(f)), 3)[o]; ks = k[o]
m = ks[1:] == ks[:-1]; i, j = fi[:-1][m], fi[1:][m]; e = E[o][:-1][m]; w = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1); K = l.max() + 1
for r in range(6):
    s = l[i] == l[j]; n, cc = connected_components(coo_matrix((np.ones(s.sum()), (i[s], j[s])), shape=(len(f),) * 2), directed=False)
    A = np.bincount(cc, ar, n); small = A < M; d = ~s
    p = np.concatenate([cc[i[d]], cc[j[d]]]); q = np.concatenate([cc[j[d]], cc[i[d]]]); lab = np.concatenate([l[j[d]], l[i[d]]]); ww = np.tile(w[d], 2)
    ok = small[p] & (A[q] > A[p]); B = np.bincount(p[ok] * K + lab[ok], ww[ok], n * K).reshape(n, K); hit = B.sum(1) > 0; new = B.argmax(1); c = hit[cc]
    print('round', r, 'pieces under', M, int(small.sum()), 'repainted', int(hit.sum()), 'mm2 %.3f' % A[hit].sum())
    if not hit.any(): break
    l[c] = new[cc[c]]
np.savez(O, v=z['v'], f=z['f'], l=l.astype(z['l'].dtype)); ch = l != l0; print('changed %.3f mm2 in all, clay untouched' % ar[ch].sum())
