"""tex_cut.py : first colour pass of a new Tripo model in one step (2026-12-22).  The ART (Tripo's texture) decides WHICH colour a part gets, the CLAY decides WHERE it ends.

  python scripts/auto/tex_cut.py intake/mesh.npz OUT.npz colours.json [--mu 2.0] [--passes 2] [--picks picks.json --views DIR]
colours.json = {"skin": [[L,a,b], ...], "black": [...], ...} : one or more texture colours (CIE Lab) per spool colour; the order is the label number (keep skin, black, white first).
Every face pays for a colour that is far from its texture (per mm2, capped so a stain cannot win), every border pays per mm: almost nothing in a sculpted fold, the full price
across smooth clay, more over a ridge.  The cheapest whole picture is found for all colours together (alpha expansion).  Stains, shadows and ragged texture borders cost more than
the fold beside them and go away; beads, garlands and hems end in their folds.  Not for eyes: design them after this (docs/FACE_LESSONS.md).
Output v, f, l, rgb.  Prints mm2 per colour, islands, share of the borders that lie in a fold."""
from __future__ import annotations
import argparse, json, sys, time
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT), str(ROOT / "scripts" / "qa"), str(ROOT / "scripts" / "auto")]
import npz_store  # noqa: F401,E402


def lab(rgb):
    c = np.asarray(rgb, float) / 255; c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92) @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]]) / np.array([.95047, 1., 1.08883])
    f = np.where(c > .008856, np.cbrt(c), 7.787 * c + 16 / 116); return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def expand(U, area, fa, fb, w, L, passes, log=print):
    """alpha expansion: min  sum area*U[f, l]  +  sum w*[l_a != l_b]"""
    import maxflow
    n, K = U.shape; cost = U * area[:, None]; idx = np.arange(n); E = lambda X: float(cost[idx, X].sum() + w[X[fa] != X[fb]].sum()); best = E(L)
    for p in range(passes):
        old = best
        for k in range(K):
            c0, c1 = cost[idx, L].copy(), cost[:, k].copy(); A = w * (L[fa] != L[fb]); B = w * (L[fa] != k); C = w * (k != L[fb]); c1 += np.bincount(fa, C - A, n) - np.bincount(fb, C, n); s = np.minimum(c0, c1); c0 -= s; c1 -= s
            g = maxflow.Graph[float](n, len(fa)); g.add_nodes(n); g.add_edges(fa, fb, np.maximum(B + C - A, 0), np.zeros(len(fa))); g.add_grid_tedges(idx, c1, c0); g.maxflow(); T = np.where(g.get_grid_segments(idx), k, L); e = E(T); del g
            if e < best - 1e-6: L, best = T, e
        log(f"  pass {p + 1}: cost {old:.0f} -> {best:.0f}")
        if best > old - 1e-3 * abs(old): break
    return L


def crumbs(L, area, fa, fb, el, small):
    """pieces under `small` mm2 take the colour they share the longest border with, smallest first"""
    n = len(L)
    for _ in range(6):
        same = L[fa] == L[fb]; _, c = connected_components(sparse.coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False); q = np.bincount(c, area); b = ~same; bad = q < small
        e = np.r_[c[fa[b]] * 64 + L[fb[b]], c[fb[b]] * 64 + L[fa[b]]]; w = np.r_[el[b], el[b]]; k = bad[e // 64]
        if not k.any(): break
        u, i = np.unique(e[k], return_inverse=True); s = np.bincount(i, w[k]); o = np.argsort(s); to = np.full(len(q), -1); to[u[o] // 64] = u[o] % 64; m = to[c] >= 0; L = np.where(m, to[c], L)
    return L


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("colours"); ap.add_argument("--mu", type=float, default=2.); ap.add_argument("--passes", type=int, default=2)
    ap.add_argument("--sigma-colour", type=float, default=9.); ap.add_argument("--cap", type=float, default=3.); ap.add_argument("--picks"); ap.add_argument("--views"); ap.add_argument("--sigma", type=float, default=.12); ap.add_argument("--small", type=float, default=.8, help="mm2: smaller pieces join the colour round them"); a = ap.parse_args(argv)
    import clay_lines as CL
    from clay_snap import edge_price
    from qa_az.core import Part
    t = time.time(); z = np.load(a.inp); V, F = z["v"].astype(float), z["f"].astype(np.int64); c = z["rgb"].astype(float); c = c[F].mean(1) if len(c) == len(V) != len(F) else c; X = lab(c); J = json.loads(Path(a.colours).read_text()); names = list(J)
    D = np.stack([np.min([((X - np.array(q, float)) ** 2 @ np.array([.12, 1., 1.])) for q in J[k]], 0) for k in names], 1) / (2 * a.sigma_colour ** 2); U = np.minimum(D - D.min(1, keepdims=True), a.cap); L = D.argmin(1)      # lightness counts little: Tripo paints shadows
    P = Part(V, F, L); _, ke, E = CL.curvature(P, a.sigma); fa, fb = E["fa"], E["fb"]; el = np.linalg.norm(V[E["e"][:, 0]] - V[E["e"][:, 1]], axis=1); w = a.mu * el * edge_price(ke); print(f"clay read, {time.time() - t:.0f} s")
    if a.picks:
        K = np.load(Path(a.views) / "points.npz"); n = 0
        from scipy.spatial import cKDTree
        T = cKDTree(P.cent)
        for s, cols in json.loads(Path(a.picks).read_text()).items():
            for k, pts in cols.items():
                for x, y in pts: q = T.query_ball_point(K[s + "_p"][int(y), int(x)], .25) or [T.query(K[s + "_p"][int(y), int(x)])[1]]; U[q] = 1e4; U[q, names.index(k)] = 0; n += 1
        print(n, "points named")
    L = expand(U, P.area, fa, fb, w, L, a.passes); L = crumbs(L, P.area, fa, fb, el, a.small); same = L[fa] == L[fb]; _, cp = connected_components(sparse.coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F),) * 2), directed=False); q = np.bincount(cp, P.area); b = ~same
    print({n: round(float(P.area[L == k].sum())) for k, n in enumerate(names)}, "mm2 | pieces", len(q), "under 1 mm2:", int((q < 1).sum()), f"| borders {el[b].sum():.0f} mm, in a fold {el[b & (ke < -.6)].sum() / el[b].sum():.0%} | {time.time() - t:.0f} s")
    np.savez(a.out, v=z["v"], f=z["f"], l=L.astype(np.int16), rgb=z["rgb"])


if __name__ == "__main__": main()
