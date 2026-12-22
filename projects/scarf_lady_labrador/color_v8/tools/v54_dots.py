"""v54_dots.py IN OUT x0,x1,y0,y1,z0,z1 [cos=0.6] [rim=0.35] : dark dots on smooth skin = tiny flipped / folded slivers in the clay, not paint.
Skin faces whose normal differs from their 0.3 mm surroundings are flagged (never nearer than `rim` mm to another colour) and the skin round
them (0.25 mm) is relaxed onto its surroundings; only v moves."""
import sys, numpy as np, scipy.sparse as sp
from scipy.spatial import cKDTree
a = sys.argv; b = [float(t) for t in a[3].split(",")]; CO = float(a[4]) if len(a) > 4 else .6; RIM = float(a[5]) if len(a) > 5 else .35
d = np.load(a[1], allow_pickle=True); V, F, L = d["v"].astype(float), d["f"].astype(np.int64), d["l"].astype(int); lo, hi = np.array(b[::2]), np.array(b[1::2])
for it in range(3):
    C = V[F].mean(1); m = np.flatnonzero(((C > lo - 1) & (C < hi + 1)).all(1)); n = np.cross(V[F[m, 1]] - V[F[m, 0]], V[F[m, 2]] - V[F[m, 0]]); A = np.linalg.norm(n, axis=1); un = n / np.maximum(A, 1e-15)[:, None]
    sk = L[m] == 0; inside = ((C[m] > lo) & (C[m] < hi)).all(1) & sk; far = cKDTree(C[m][~sk]).query(C[m])[0] > RIM; q = np.flatnonzero(inside & far); t = cKDTree(C[m][sk]); ns = n[sk]
    s = np.array([ns[j].sum(0) for j in t.query_ball_point(C[m][q], .3)]); s /= np.maximum(np.linalg.norm(s, axis=1), 1e-15)[:, None]; bad = q[(s * un[q]).sum(1) < CO]
    print("pass", it, "folded faces", len(bad), "area %.4f mm2" % (A[bad].sum() / 2))
    if not len(bad): break
    vv = np.unique(F[m]); skv = np.zeros(len(V), bool); skv[F[m[sk]]] = True; skv[F[m[~sk]]] = False; p = V[vv]; mv = vv[(cKDTree(C[m[bad]]).query(p)[0] < .25) & skv[vv]]; mp = np.full(len(V), -1); mp[mv] = np.arange(len(mv))
    e = np.unique(np.sort(np.vstack([F[m][:, [0, 1]], F[m][:, [1, 2]], F[m][:, [2, 0]]]), 1), axis=0); e = np.vstack([e, e[:, ::-1]]); e = e[mp[e[:, 0]] >= 0]; G = sp.coo_matrix((np.ones(len(e)), (mp[e[:, 0]], e[:, 1])), (len(mv), len(V))).tocsr(); G = sp.diags(1 / np.asarray(G.sum(1)).ravel()) @ G
    o = V[mv].copy()
    for _ in range(40): V[mv] = G @ V
    print("   moved", len(mv), "points, max %.3f mm" % np.linalg.norm(V[mv] - o, axis=1).max())
np.savez(a[2], **{k: (V.astype(np.float32) if k == "v" else d[k]) for k in d.files})
