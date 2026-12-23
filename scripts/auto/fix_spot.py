"""fix_spot.py: repair the paint at a marked spot by itself (no hand-picked points).

The last leaks were fixed by picking a point on each side by eye (scripts/fold_pick.py).  Here only the PLACE is needed: an owner circle, or a
spot the reviewer called a fault.  Inside a patch round the spot every face may change to any colour already in the patch; the rim of the patch
keeps its paint, so the borders must enter and leave where they do now.  Between them the border takes the cheapest way over the clay: along a
sculpted fold it costs almost nothing, across smooth clay the full length (price = clay_snap.edge_price on scripts/qa/clay_lines.py curvature).
A tab past the fold, a bare strip or an island then costs more than the fold and goes away; paint that already lies on the fold stays.

  python scripts/auto/fix_spot.py IN.npz OUT.npz --at x,y,z[,radius] [--at ...] [--answers answers.json --candidates candidates.json]
         [--keep .05] [--grow 2.5] [--protect-round]      --answers = auto_review.py's judged spots (fault true, sure >= 2)
Prints per spot: mm2 changed, edge length before -> after, share of the edge on a fold before -> after.  Look at every spot afterwards.
"""
from __future__ import annotations
import argparse, json, sys, time
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT), str(ROOT / "scripts" / "qa"), str(ROOT / "scripts" / "auto")]


class Fixer:
    def __init__(s, V, F, L, sigma=.12, k0=.6):
        s.V, s.F, s.L = np.asarray(V, float), np.asarray(F, np.int64), np.asarray(L).astype(np.int64).copy()
        t = s.V[s.F]; s.cen = t.mean(1); s.n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); s.area = np.linalg.norm(s.n, axis=1) / 2
        s.n /= np.maximum(2 * s.area, 1e-20)[:, None]; s.tree = cKDTree(s.cen); s.sigma, s.k0 = sigma, k0

    def patch(s, at, R):
        """crop + curvature round one spot -> (global face ids, local part, fold price per edge, edges)"""
        import clay_lines as CL
        from qa_az.core import Part
        box = np.flatnonzero((np.abs(s.cen - at) <= R + 1.2).all(1)); vid, inv = np.unique(s.F[box].ravel(), return_inverse=True)
        P = Part(s.V[vid], inv.reshape(-1, 3), s.L[box]); _, ke, E = CL.curvature(P, s.sigma)
        return box, P, ke, E

    def solve(s, at, radius=1., keep=.5, grow=2.5, hints=(), pin=.2, protect=None, apply=True, floor=.03, iters=4):
        import maxflow
        from clay_snap import edge_price
        at = np.asarray(at, float); R = max(2.5, grow * radius); box, P, ke, E = s.patch(at, R); fa, fb = E["fa"], E["fb"]; m = len(box)
        d = np.linalg.norm(s.cen[box] - at, axis=1); el = np.linalg.norm(P.V[E["e"][:, 0]] - P.V[E["e"][:, 1]], axis=1); w = el * edge_price(ke, s.k0, floor=floor)
        inside = d < R                                          # only the piece of surface the spot lies on, not a neighbour behind it
        q = inside[fa] & inside[fb]; _, comp = connected_components(sparse.coo_matrix((np.ones(q.sum()), (fa[q], fb[q])), shape=(m, m)), directed=False)
        near = np.argsort(d)[:max(12, int((d < min(.5, radius)).sum()))]; inside &= np.isin(comp, np.unique(comp[near]))
        if protect is not None: inside &= ~protect[box]
        L0 = s.L[box]; L = L0.copy(); a = s.area[box]
        if inside.sum() < 8: return dict(skipped="no free surface")
        loc = np.full(m, -1); I = np.flatnonzero(inside); loc[I] = np.arange(len(I)); lab = np.unique(L0[I]); must = np.full(len(I), -1)
        for p, k in hints:                                      # the reviewer's word: THIS point is colour k; the clay finds the rest of the edge
            q = np.linalg.norm(s.cen[box[I]] - np.asarray(p, float), axis=1); q = q <= max(pin, q.min() + 1e-9); must[q] = k; lab = np.union1d(lab, [k])
        if len(lab) < 2: return dict(skipped="one colour only")
        wall = np.zeros(len(I)); hint = must >= 0; wall[hint] = 1e5
        both = inside[fa] & inside[fb]; rim = inside[fa] ^ inside[fb]
        ri = np.where(inside[fa[rim]], fa[rim], fb[rim]); ro = np.where(inside[fa[rim]], fb[rim], fa[rim]); rw = w[rim]
        def energy(X): return float((w[both] * (X[fa[both]] != X[fb[both]])).sum() + (rw * (X[ri] != X[ro])).sum() + keep * (a[I] * (X[I] != L0[I])).sum() + (wall * (X[I] != must)).sum())
        e0 = best = energy(L)
        for _ in range(iters):                                  # alpha expansion: exact for two colours, near-exact for three or more
            old = best
            for k in lab:
                n = len(I); cur = L[I]; c_keep = keep * a[I] * (cur != L0[I]) + wall * (cur != must); c_k = keep * a[I] * (k != L0[I]) + wall * (k != must); np.add.at(c_keep, loc[ri], rw * (L[ri] != L[ro])); np.add.at(c_k, loc[ri], rw * (k != L[ro]))
                x, y = loc[fa[both]], loc[fb[both]]; we = w[both]; A = we * (L[fa[both]] != L[fb[both]]); B = we * (L[fa[both]] != k); C = we * (k != L[fb[both]])
                # pair cost: (keep,keep)=A (keep,k)=B (k,keep)=C (k,k)=0 -> graph with x: source = keep
                g = maxflow.Graph[float](n, len(x)); g.add_nodes(n); c0, c1 = c_keep.copy(), c_k.copy(); np.add.at(c1, x, C - A); np.add.at(c0, x, 0.); np.add.at(c1, y, -C); shift = np.minimum(c0, c1); c0 -= shift; c1 -= shift
                g.add_edges(x, y, np.maximum(B + C - A, 0), np.zeros(len(x))); g.add_grid_tedges(np.arange(n), c1, c0); g.maxflow(); T = L.copy(); T[I[g.get_grid_segments(np.arange(n))]] = k; e = energy(T)
                if e < best - 1e-9: L, best = T, e
            if best > old - 1e-9: break
        edge = lambda X: (X[fa] != X[fb]) & (inside[fa] | inside[fb]); on = lambda X: float(el[edge(X) & (ke < -s.k0)].sum() / max(el[edge(X)].sum(), 1e-9))
        ch = L != L0; res = dict(mm2=round(float(a[ch].sum()), 3), edge_mm=[round(float(el[edge(X)].sum()), 1) for X in (L0, L)], on_fold=[round(on(X), 2) for X in (L0, L)], cost=[round(e0, 2), round(best, 2)])
        if apply: s.L[box[ch]] = L[ch]
        res["_faces"], res["_to"] = box[ch], L[ch]
        return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--at", action="append", default=[])
    ap.add_argument("--answers"); ap.add_argument("--candidates"); ap.add_argument("--keep", type=float, default=.05); ap.add_argument("--grow", type=float, default=2.5); ap.add_argument("--sure", type=int, default=2); ap.add_argument("--allow-vanish", action="store_true", help="small whole pieces may be painted over (a wrong speck)"); a = ap.parse_args(argv)
    t = time.time(); z = dict(np.load(a.inp)); X = Fixer(z["v"], z["f"], z["l"]); S = []
    for q in a.at: v = [float(x) for x in q.split(",")]; S.append((q, v[:3], v[3] if len(v) > 3 else 1.))
    if a.answers:
        A = json.loads(Path(a.answers).read_text()); C = json.loads(Path(a.candidates).read_text()); C = C if isinstance(C, list) else C.get("spots", C.get("list"))
        S += [(f"#{c['no']}", c["at"], float(np.clip(c.get("r", c.get("radius", 1.)) or 1., .6, 3))) for c in C if "no" in c and A.get(str(c["no"]), {}).get("fault") and A[str(c["no"])].get("sure", 2) >= a.sure]
    pr = z["protect"].astype(bool) if "protect" in z else None
    for n, at, r in S: o = X.solve(at, r, keep=a.keep, grow=a.grow, protect=pr); print(f"{n:28s}", {k: v for k, v in o.items() if k[0] != "_"})
    if not a.allow_vanish:                                          # a pearl, a button, a light dot inside a repaired spot is a small piece of its own: it never disappears (scarf lady 2026-12-23: both pearls were painted over)
        from spot_fix import pieces
        L0 = np.asarray(z["l"]).astype(np.int64); c = pieces(X.F, L0, len(X.V)); ar = np.bincount(c, X.area); gone = np.bincount(c, (X.L == L0) * X.area) < .15 * ar; small = (ar > .3) & (ar < 6) & gone
        for k in np.flatnonzero(small): w = c == k; X.L[w] = L0[w]; print(f"KEPT a whole piece of colour {L0[w][0]}, {ar[k]:.2f} mm2 at {np.round(X.cen[w].mean(0), 1).tolist()} (would have vanished; --allow-vanish lets it go)")
    z["l"] = X.L.astype(z["l"].dtype); np.savez(a.out, **z); print(a.out, len(S), "spots", round(time.time() - t, 1), "s")


if __name__ == "__main__": main()
