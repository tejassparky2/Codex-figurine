"""fold_pick.py : put a colour border exactly in the sculpted fold between picked points (graph cut over the clay, cheapest along concave creases).  For the last few leaks a tool or the
owner circled: pick one point on each side, everything else follows the clay.  (scarf lady 2026-12-22: skin on a cuff ring, cream on a strap, unfilled mouth floor.)

  fold_pick.py IN.npz OUT.npz VIEWS.npz "panel r=3 1@173,390;200,410 6@448,320" ...        VIEWS.npz = the points file of zoom.py; label@pixel;pixel = this spot IS this colour
b=0.6 = brush radius of every pick in mm (default .15; bigger where the fold is weak).  keep=0.5 (cost per mm2 of changing a colour, default .02) holds what is already right when the fold is weak.
Only faces that now carry one of the two (or more) named colours can change, only within r mm of the picks, and what lies outside keeps its colour.  Prints mm2 changed per spot."""
import sys
import numpy as np, maxflow
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def adj(F, n):
    e = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); k = e[:, 0].astype('i8') * n + e[:, 1]; o = np.argsort(k, kind='stable'); f = np.tile(np.arange(len(F)), 3)[o]; k = k[o]; m = np.flatnonzero(k[1:] == k[:-1])
    return f[m], f[m + 1], e[o][m]


def main():
    z = dict(np.load(sys.argv[1])); V, F, L = z['v'].astype(float), z['f'], z['l'].copy(); W = np.load(sys.argv[3])
    C = V[F].mean(1); N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = np.linalg.norm(N, axis=1) / 2; N /= 2 * A[:, None] + 1e-15
    a, b, E = adj(F, len(V)); el = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1); T = cKDTree(C)
    for spec in sys.argv[4:]:
        w = spec.split(); pan = w[0]; r = 3.; keep = .02; br = .15; seeds = []
        for q in w[1:]:
            if q.startswith('r='): r = float(q[2:]); continue
            if q.startswith('keep='): keep = float(q[5:]); continue
            if q.startswith('b='): br = float(q[2:]); continue
            lab, px = q.split('@'); seeds += [(int(lab), int(W[pan + '_i'][int(p.split(',')[1]), int(p.split(',')[0])]), W[pan][int(p.split(',')[1]), int(p.split(',')[0])]) for p in px.split(';')]
        assert all(s[1] >= 0 for s in seeds), 'a pick hit nothing: ' + spec
        labs = sorted({s[0] for s in seeds}); assert len(labs) == 2, 'two colours per spot'
        P = np.array([s[2] for s in seeds]); near = np.zeros(len(F), bool)
        for p in P: near[T.query_ball_point(p, r)] = True
        free = near & np.isin(L, labs); m = free[a] & free[b]; g = coo_matrix((np.ones(m.sum()), (a[m], b[m])), (len(F), len(F))); cc = connected_components(g, False)[1]
        fid = [int(T.query(s[2], 40)[1][np.isin(L[T.query(s[2], 40)[1]], labs)][0]) for s in seeds]; free &= np.isin(cc, cc[fid]); ix = np.full(len(F), -1); idx = np.flatnonzero(free); ix[idx] = np.arange(len(idx))
        t2 = cKDTree(C[idx]); nb = t2.query(C[idx], 12, distance_upper_bound=.25, workers=-1)[1]; ok = nb < len(idx); nn = np.where(ok[..., None], N[idx][np.minimum(nb, len(idx) - 1)], 0); ww = np.where(ok, A[idx][np.minimum(nb, len(idx) - 1)], 0) * ((nn * N[idx][:, None]).sum(2) > .75)
        Ns = (nn * ww[..., None]).sum(1); Ns /= np.linalg.norm(Ns, axis=1)[:, None] + 1e-15
        m = free[a] & free[b]; i, j = ix[a[m]], ix[b[m]]; d = C[idx][j] - C[idx][i]; ang = np.degrees(np.arccos(np.clip((Ns[i] * Ns[j]).sum(1), -1, 1))); conc = (Ns[i] * d).sum(1) > 0
        cost = el[m] * (np.exp(-(np.where(conc, ang, 0) / 18.) ** 1.5) + .03)
        G = maxflow.Graph[float](len(idx), len(cost)); G.add_grid_nodes(len(idx)); G.add_edges(i, j, cost, cost); cur = (L[idx] == labs[1]); pr = A[idx] * keep; hs, ht = np.where(cur, pr, 0.), np.where(cur, 0., pr)
        x = (free[a] != free[b]); rim = np.zeros(len(F), bool); same = L[a] == L[b]; q = x & same; rim[a[q]] = rim[b[q]] = True; rim = rim[idx]; hs[rim & cur] = 1e6; ht[rim & ~cur] = 1e6      # the outside keeps its colour
        for (lab, _, p), f0 in zip(seeds, fid):
            k = np.r_[ix[f0], [u for u in t2.query_ball_point(p, br) if N[idx][u] @ N[f0] > .6]].astype(int); hs[k] = 1e7 * (lab == labs[1]); ht[k] = 1e7 * (lab == labs[0])
        G.add_grid_tedges(np.arange(len(idx)), hs, ht); G.maxflow(); one = G.get_grid_segments(np.arange(len(idx))); new = np.where(one, labs[0], labs[1]); ch = new != L[idx]     # source side (False) = labs[1]
        L[idx] = new; print(f'{pan:9s} {labs} changed {A[idx][ch].sum():.2f} mm2 of {A[idx].sum():.1f}')
    z['l'] = L; np.savez(sys.argv[2], **z)


if __name__ == '__main__': main()
