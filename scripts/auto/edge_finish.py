"""edge_finish.py IN.npz OUT.npz --pal ... : the LAST colour step of every model (2026-12-22): every colour edge becomes a smooth line cut into the triangles, specks go, and the raised / dark colour reaches
--cover mm past the fold, so no light rim shows along hair, beard, brows, beads or cloth (owner: "still there are some uncolored edges").
Two smoothing passes (edge_cut.cut_region, crease pins off), then per colour pair a cut at the true distance from that line (cover_pass).  Faces marked `protect` (designed eyes, marks) keep their paint.  Order of who covers whom: --order.
Afterwards: scripts/qa/pieces.py, scripts/qa/auto_review.py, and LOOK."""
import argparse, sys, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts"), str(ROOT / "scripts" / "qa"), str(ROOT / "scripts" / "auto")]
import npz_store  # noqa: F401,E402
import edge_cut as EC  # noqa: E402
import review_crops as RC  # noqa: E402
ORDER = "black,brown,darkbrown,blue,green,maroon,red,orange,grey,silver,gold,yellow,pink,white,cream,beige,skin"


def cover_pass(V, F, L, pr, first, second, mm, step=.02):
    """colour `first` reaches `mm` over the edge into `second`: cut at the TRUE distance from the edge line (a smooth line stays smooth), only on the piece of `second` that touches the edge"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    from pipeline import conforming_cut as CC
    e = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); k = e[:, 0] * len(V) + e[:, 1]; o = np.argsort(k, kind="stable"); f = np.tile(np.arange(len(F)), 3)[o]; q = np.flatnonzero(k[o][1:] == k[o][:-1]); fa, fb, ed = f[q], f[q + 1], e[o][q]
    m = ((L[fa] == first) & (L[fb] == second)) | ((L[fa] == second) & (L[fb] == first)); m &= ~(pr[fa] | pr[fb])
    if not m.any(): return V, F, L, np.arange(len(F)), 0.
    A, B = V[ed[m, 0]], V[ed[m, 1]]; n = np.maximum(1, np.ceil(np.linalg.norm(B - A, axis=1) / step)).astype(int); r = np.repeat(np.arange(len(A)), n); u = (np.arange(len(r)) - np.repeat(np.r_[0, np.cumsum(n)[:-1]], n)) / n[r]; T = cKDTree(np.r_[A[r] + (B - A)[r] * u[:, None], B])
    hot = np.flatnonzero((L == second) & ~pr); hot = hot[T.query(V[F[hot]].mean(1), distance_upper_bound=mm + .8, workers=-1)[0] < np.inf]; loc = np.full(len(F), -1); loc[hot] = np.arange(len(hot)); j = (loc[fa] >= 0) & (loc[fb] >= 0)
    _, c = connected_components(coo_matrix((np.ones(j.sum()), (loc[fa[j]], loc[fb[j]])), shape=(len(hot),) * 2), directed=False); t = np.r_[fa[m], fb[m]]; t = t[loc[t] >= 0]; hot = hot[np.isin(c, np.unique(c[loc[t]]))]
    s = np.full(len(V), np.nan); v = np.unique(F[hot]); s[v] = mm - T.query(V[v], workers=-1)[0]; s[np.abs(s) < 1e-5] = 1e-5
    out = np.ones(len(F), bool); out[hot] = False; s[np.unique(F[out & (L != first)])] = np.nan                      # a third colour or another surface beside it is never cut
    hf = np.zeros(len(F), bool); hf[hot] = True; ns = len(V); V2, F2, (L2, p, h2), _ = CC.split(V, F, s, [L, np.arange(len(F)), hf]); s2 = np.r_[s, np.zeros(len(V2) - ns)]; w = s2[F2]; ch = h2 & np.isfinite(w).all(1) & (np.nan_to_num(w, nan=-1).mean(1) > 0)
    k = np.flatnonzero(ch); t = V2[F2[k]]; far = np.max([T.query(q, workers=-1)[0] for q in (t.mean(1), t[:, [0, 1]].mean(1), t[:, [1, 2]].mean(1), t[:, [2, 0]].mean(1))], axis=0) > 1.4 * mm; ch[k[far]] = False   # a big triangle between two edges: no splinter
    tr = V2[F2[ch]]; L2 = L2.copy(); L2[ch] = first; return V2, F2, L2, p, float(np.linalg.norm(np.cross(tr[:, 1] - tr[:, 0], tr[:, 2] - tr[:, 0]), axis=1).sum() / 2)


def crumbs(V, F, L, pr, names, mm2, area):
    """specks under mm2 take the colour with the longest border; a white dot inside black on a designed eye is the light dot and stays"""
    from spot_fix import pieces
    e = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); k = e[:, 0] * len(V) + e[:, 1]; o = np.argsort(k, kind="stable"); f = np.tile(np.arange(len(F)), 3)[o]; m = np.flatnonzero(k[o][1:] == k[o][:-1]); x, y = f[m], f[m + 1]; d = np.linalg.norm(V[e[o][m, 0]] - V[e[o][m, 1]], axis=1); L = L.copy()
    c = pieces(F, L, len(V)); a = np.bincount(c, area); lab = np.zeros(len(a), int); lab[c] = L; q = c[x] != c[y]; H = np.zeros((len(a), len(names))); np.add.at(H, (c[x[q]], L[y[q]]), d[q]); np.add.at(H, (c[y[q]], L[x[q]]), d[q]); to = H.argmax(1)
    onp = np.bincount(c, pr.astype(float)) > .5 * np.bincount(c); eye = onp & (lab == (names.index("white") if "white" in names else -1)) & (to == (names.index("black") if "black" in names else -1)); r = (a < mm2) & (H.sum(1) > 0) & ~eye; L[r[c]] = to[c][r[c]]
    print(f"  specks under {mm2} mm2: {int(r.sum())} merged ({a[r].sum():.2f} mm2), {int((eye & (a < mm2)).sum())} light dots kept"); return L


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--pal", required=True)
    ap.add_argument("--cover", type=float, default=.10); ap.add_argument("--order", default=ORDER); ap.add_argument("--over", default="", help="exceptions to --order, first:second,...: first covers second"); ap.add_argument("--leave", default="white:brown,white:blue,white:red,white:skin", help="pairs that keep the plain smooth edge (buttons)"); ap.add_argument("--sigma", default=".24,.16"); ap.add_argument("--crumbs", type=float, default=.35); a = ap.parse_args()
    t = time.time(); z = dict(np.load(a.inp)); names, _ = RC.hexes(a.pal); O = a.order.split(","); rank = {n: O.index(n) if n in O else len(O) // 2 for n in names}; over, leave = ({tuple(q.split(":")) for q in t_.split(",") if q} for t_ in (a.over, a.leave))
    V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int16); par = np.arange(len(F)); pr = z["protect"].astype(bool) if "protect" in z else np.zeros(len(F), bool); area = lambda V, F: np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2; A0 = np.bincount(L, area(V, F), len(names))

    L = crumbs(V, F, L, pr, names, a.crumbs, area(V, F)).astype(np.int16)
    for q in a.sigma.split(","):
        V, F, L, p = EC.cut_region(V, F, L, ~pr[par], sigma=float(q), drift=max(.18, float(q)), band=max(.8, 2.6 * float(q)), crease_deg=181., valley_k0=0); par = par[p]
    for i, x in enumerate(names):
        for j, y in enumerate(names):
            if i != j and a.cover > 0 and (x, y) not in leave and (y, x) not in leave and ((x, y) in over or ((y, x) not in over and rank[x] < rank[y])):
                V, F, L, p, mm = cover_pass(V, F, L.astype(np.int16), pr[par], i, j, a.cover); par = par[p]
                if mm: print(f"  {x} over {y}: {mm:.2f} mm2")
    A1 = np.bincount(L, area(V, F), len(names)); print("mm2 per colour:", {n: f"{A0[i]:.0f} -> {A1[i]:.0f}" for i, n in enumerate(names)}, f"| faces {len(pr)} -> {len(F)}, {time.time() - t:.0f} s")
    keep = {k: v[par] for k, v in z.items() if k not in ("v", "f", "l") and getattr(v, "ndim", 0) and len(v) == len(pr)}; np.savez(a.out, v=V.astype(np.float32), f=F.astype(np.int32), l=L, **keep)


if __name__ == "__main__": main()
