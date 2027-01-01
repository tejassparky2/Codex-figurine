"""who.py MESH.npz OUT.npy : person of every triangle (0 older boy, 1 father, 2 mother, 3 small boy; 5 father's left hand, 6 mother's left hand).  Cloth by colour and side; skin / hair / eyes by connected patches of ONE
colour, each patch goes to the person whose patch list (seed points) it is nearest to; the red of every joint is printed: length, size, how flat."""
import sys, numpy as np; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from scipy.spatial import cKDTree
def edges(f, n):
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); k = e[:, 0] * n + e[:, 1]; t = np.tile(np.arange(len(f)), 3); o = np.argsort(k); s = k[o][1:] == k[o][:-1]; return t[o][:-1][s], t[o][1:][s], e[o][:-1][s]
def person(v, f, l, N='skin black white green blue purple gold silver red'.split()):
    n = {k: i for i, k in enumerate(N)}; c = v[f].mean(1); a = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2; A, B, E = edges(f, len(v)); ok = l[A] == l[B]
    q = connected_components(coo_matrix((np.ones(ok.sum()), (A[ok], B[ok])), shape=(len(f),) * 2), directed=False)[1]; ar = np.bincount(q, a); cen = np.stack([np.bincount(q, a * c[:, i]) / ar for i in range(3)], 1); col = np.zeros(len(ar), int); col[q] = l
    S = [((-60, -12, 100), 0), ((-62, 0, 78), 0), ((-17, 5, 106), 1), ((-18, 8, 120), 1), ((-81, -10, 75), 1), ((-18, 0, 92), 1), ((28, -8, 88), 2), ((28, 0, 95), 2), ((27, -12, 66), 2), ((70, -10, 60), 3), ((71, 0, 72), 3), ((48, -10, 73), 5), ((92, -5, 24), 6)]
    T = cKDTree(np.array([s[0] for s in S], float)); W = np.array([s[1] for s in S]); p = np.empty(len(ar), int)
    for i in range(len(ar)):
        k = N[col[i]]
        if k == 'green': p[i] = 0 if cen[i, 0] < 25 else 3
        elif k == 'blue': p[i] = 1
        elif k in ('purple', 'gold', 'red'): p[i] = 2
        elif k == 'silver': p[i] = 1
        else: p[i] = W[T.query(cen[i])[1]]
    r = p[q]; nn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-20)      # the father's left hand touches the small boy's cheek: part them at the folds (little finger too)
    k = (l == 0) & (r == 3); o = k[A] & k[B] & ~((((c[B] - c[A]) * nn[A]).sum(1) > 0) & ((nn[A] * nn[B]).sum(1) < np.cos(np.radians(20)))); w = connected_components(coo_matrix((np.ones(o.sum()), (A[o], B[o])), shape=(len(f),) * 2), directed=False)[1]; aw = np.bincount(w, a * k); big = aw.argmax(); cw = np.stack([np.bincount(w, a * k * c[:, i]) for i in range(3)], 1) / np.maximum(aw, 1e-12)[:, None]
    r[k & (w != big) & (cw[w, 0] < 58) & (cw[w, 2] > 62)] = 5
    return r, A, B, E, a, c, q, ar, cen, col
if __name__ == '__main__':
    z = np.load(sys.argv[1]); v, f, l = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int); N = 'skin black white green blue purple gold silver red'.split()
    p, A, B, E, a, c, q, ar, cen, col = person(v, f, l)
    for i in np.argsort(-ar)[:45]:
        if col[i] < 2 and ar[i] > 3: print(N[col[i]], round(ar[i], 1), cen[i].round(1).tolist(), '-> person', p[np.flatnonzero(q == i)[0]])
    np.save(sys.argv[2], p); d = p[A] != p[B]
    for i in range(7):
        for j in range(i + 1, 7):
            s = d & (((p[A] == i) & (p[B] == j)) | ((p[A] == j) & (p[B] == i)))
            if s.sum() < 5: continue
            g = E[s]; u, r = np.unique(g, return_inverse=True); r = r.reshape(-1, 2); m, w = connected_components(coo_matrix((np.ones(len(r)), (r[:, 0], r[:, 1])), shape=(len(u),) * 2), directed=False)
            for k in range(m):
                h = v[u[w == k]]; L = np.linalg.norm(v[g[:, 0]] - v[g[:, 1]], axis=1)[w[r[:, 0]] == k].sum()
                if L < 4: continue
                x = h - h.mean(0); _, sv, vt = np.linalg.svd(x, full_matrices=False); dev = np.abs(x @ vt[2]); print(f'joint {i}-{j}: {L:.0f} mm, middle {h.mean(0).round(1).tolist()}, size {np.ptp(h, axis=0).round(0).tolist()}, plane normal {vt[2].round(2).tolist()}, off the plane {dev.max():.1f} mm')
