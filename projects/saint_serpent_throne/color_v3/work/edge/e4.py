"""e3.py: snap (long reach, middle line of every part kept) -> irises as true circles -> smooth cut without valley pins."""
import sys, numpy as np, time
sys.path[:0] = ["../../../../scripts/auto", "../../../../scripts", "../../../.."]
import clay_snap as CS, edge_cut as EC
from pipeline import conforming_cut as CC
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def adj(F):
    e = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); fi = np.tile(np.arange(len(F)), 3); o = np.lexsort((e[:, 1], e[:, 0])); e = e[o]; fi = fi[o]; s = (e[1:] == e[:-1]).all(1)
    return fi[:-1][s], fi[1:][s], e[:-1][s]
def iris(V, F, L, par):
    a, b, e = adj(F); m = (L[a] == 4) & (L[b] == 4); n, c = connected_components(coo_matrix((np.ones(m.sum()), (a[m], b[m])), shape=(len(F),) * 2), directed=False)
    cen = V[F].mean(1); eyes = [k for k in np.unique(c[L == 4]) if (lambda q: abs(q[0]) < 9 and q[1] < -8 and 108 < q[2] < 122)(cen[c == k].mean(0)) and (c == k).sum() > 100]
    for k in eyes:
        f = np.flatnonzero(c == k); be = ((c[a] == k) & (L[b] == 3)) | ((c[b] == k) & (L[a] == 3)); P = V[e[be]].mean(1)
        q = np.c_[2 * P[:, [0, 2]], np.ones(len(P))]; s = np.linalg.lstsq(q, (P[:, [0, 2]] ** 2).sum(1), rcond=None)[0]; r = np.sqrt(s[2] + s[0] ** 2 + s[1] ** 2)
        ar = np.linalg.norm(np.cross(V[F[f, 1]] - V[F[f, 0]], V[F[f, 2]] - V[F[f, 0]])[:, 1:2], axis=1).sum() / 2; r0 = np.sqrt(ar / np.pi)
        dev = np.hypot(P[:, 0] - s[0], P[:, 1] - s[1]) - r; print("iris", np.r_[s[:2], r, r0].round(3), "ragged mm p95", np.percentile(abs(dev), 95).round(3))
        d = np.hypot(V[:, 0] - s[0], V[:, 2] - s[1]); sf = np.where((d < r + .6) & (d > r - .6) & (V[:, 1] < P[:, 1].max() + 1), r - d, np.nan); ok = np.zeros(len(V), bool); ok[F[np.isin(L, (3, 4))]] = True; sf[~ok] = np.nan
        V, F, (L, par), nn = CC.split(V, F, sf, [L, par]); g = V[F].mean(1); d = np.hypot(g[:, 0] - s[0], g[:, 2] - s[1]); z = np.isin(L, (3, 4)) & (g[:, 1] < P[:, 1].max() + 1)
        L = L.copy(); L[z & (d < r)] = 4; L[z & (d >= r) & (d < r + .7)] = 3
        a, b, e = adj(F); m = (L[a] == 4) & (L[b] == 4); n, c2 = connected_components(coo_matrix((np.ones(m.sum()), (a[m], b[m])), shape=(len(F),) * 2), directed=False); cen = V[F].mean(1)
        c = c2 + 10 ** 7; eyes_left = [kk for kk in np.unique(c[L == 4]) if (lambda q: abs(q[0]) < 9 and q[1] < -8 and 108 < q[2] < 122 and np.sign(q[0]) != np.sign(s[0]))(cen[c == kk].mean(0)) and (c == kk).sum() > 100]
        if k == eyes[0] and len(eyes) > 1 and eyes_left: eyes[1] = eyes_left[0]
    return V, F, L, par
def keep_where_clay(V, F, L, Ls, free, r=0.8, need=0.5):
    """the snapped edge stays only where it really runs in a groove (share of its length within r mm); elsewhere the approved edge comes back"""
    import clay_lines as CL
    from qa_az.core import Part
    from scipy.spatial import cKDTree
    P = Part(V, F, L); kf, ke, E = CL.curvature(P, 0.15); a, b = E["fa"], E["fb"]; m = Ls[a] != Ls[b]; ev = E["e"][m]; mid = V[ev].mean(1); ln = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1); good = ke[m] < -0.4
    key = np.minimum(Ls[a[m]], Ls[b[m]]) * 10 + np.maximum(Ls[a[m]], Ls[b[m]]); ch = np.flatnonzero(Ls != L); cen = V[F].mean(1); out = Ls.copy(); back = np.zeros(len(ch), bool); k2 = np.minimum(L[ch], Ls[ch]) * 10 + np.maximum(L[ch], Ls[ch])
    for k in np.unique(k2):
        q = key == k; i = np.flatnonzero(k2 == k)
        if not q.any(): continue
        t = cKDTree(mid[q]); nb = t.query_ball_point(cen[ch[i]], r); g = good[q] * ln[q]; w = ln[q]; back[i] = [(g[n].sum() < need * w[n].sum()) if n else False for n in nb]
    out[ch[back]] = L[ch[back]]; print("  snapped faces", len(ch), "put back (no groove)", back.sum()); return out
def run(inp, out, reach, sig, skip=(), eyes=False, skel=0.7, mu=0.15, stay=0.8):
    z = dict(np.load(inp)); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64); cap = z["cap"].astype(bool)
    K = np.unique(L); pairs = {(int(a), int(b)) for a in K for b in K if a < b}; t = time.time()
    L2, _ = CS.snap_region(V, F, L, ~cap, reach=reach, sigma=0.15, k0=0.4, stay=stay, mu=mu, pairs=pairs - set(skip), min_valley=0.0, min_gain=-1, skeleton=skel)
    L2 = keep_where_clay(V, F, L, L2, ~cap); par = np.arange(len(F))
    for s, dr in sig:
        V, F, L2, p = EC.cut_region(V, F, L2, ~cap[par], sigma=s, drift=dr, band=max(0.8, 2.6 * s), crease_deg=181.0, valley_k0=0, pairs=pairs - set(skip)); par = par[p]
    if eyes: V, F, L2, par = iris(V, F, L2, par)
    np.savez(out, v=V, f=F, l=L2, cap=cap[par], parent=par); print(out, len(z["f"]), "->", len(F), round(time.time() - t), "s")
if __name__ == "__main__":
    run("gluesim/m_saint.npz", "edge/s4.npz", 0.9, [(0.45, 0.35), (0.35, 0.2), (0.25, 0.12)], skip={(3, 4)}, eyes=True)
    run("tseg2/f_cobra.npz", "edge/c4.npz", 0.9, [(0.6, 0.4), (0.45, 0.25), (0.3, 0.12)])
