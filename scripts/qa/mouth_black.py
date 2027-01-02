"""mouth_black.py MESH.npz --pal JOB.yaml|"skin=#..,black=#..,white=#.." : black inside a mouth = FAIL, whatever the approved picture shows (owner, many times; 24 Dec 2026 "I said you never black on face it was our rule why
you break it?", 2 Jan 2027 "Why you don't follow rules how many time I have said no black in mouth").  The rule sat in RULES 4.3 and was only remembered, so it was broken again on order 63 (the picture shows a dark open mouth).
Found = a black patch closed in by teeth and lips: it touches white and skin, the white lies above the skin (an eye has it the other way round: lash and lid on top), no light dot inside (that is a pupil).
Right: teeth white, everything else in the mouth skin (RULES 4.3: not black, pink or grey; 8 Dec 2026 "why inside has white").  Called by colour_pics.py (no picture goes out) and face_lines.py (row MOUTH, cannot be answered away).
--fix OUT.npz : turns these patches into skin (do it right after the teeth, BEFORE edge_finish.py)."""
import argparse, sys, numpy as np; from pathlib import Path; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components


def find(V, F, L, sk, wh, bk, biggest=200.):
    V, F, L = np.asarray(V, float), np.asarray(F, np.int64), np.asarray(L).astype(int); n = len(F)
    if min(sk, wh, bk) < 0 or not (L == bk).any() or not (L == wh).any(): return []
    V = np.unique(np.round(V, 4), axis=0, return_inverse=True); F = V[1].ravel()[F]; V = V[0]; a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2; c = V[F].mean(1)
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); k = e[:, 0] * len(V) + e[:, 1]; t = np.tile(np.arange(n), 3); o = np.argsort(k); s = k[o][1:] == k[o][:-1]; A, B, E = t[o][:-1][s], t[o][1:][s], e[o][:-1][s]
    ok = L[A] == L[B]; q = connected_components(coo_matrix((np.ones(ok.sum()), (A[ok], B[ok])), shape=(n, n)), directed=False)[1]; ar = np.bincount(q, a); col = np.zeros(len(ar), int); col[q] = L
    w = ~ok; A, B = np.r_[A[w], B[w]], np.r_[B[w], A[w]]; E = np.r_[E[w], E[w]]; ln = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1); z = V[E].mean(1)[:, 2]; qa, qb = q[A], q[B]
    ring = np.bincount(qa, ln, len(ar)); out = []; first = np.full(len(ar), -1); only = np.full(len(ar), True); m = col[qa] == wh                      # white patches that touch ONE black patch only = light dots
    for p, r in zip(qa[m], qb[m]):
        if first[p] < 0: first[p] = r
        elif first[p] != r: only[p] = False
    eyes = {int(first[p]) for p in np.flatnonzero((col == wh) & only & (first >= 0)) if ar[p] < 3}
    for p in np.flatnonzero((col == bk) & (ar > .3) & (ar < biggest)):
        m = qa == p; W, S = m & (L[B] == wh), m & (L[B] == sk); lw, ls = ln[W].sum(), ln[S].sum()
        if p in eyes or lw < 1.5 or ls < 1.5 or lw + ls < .8 * ring[p]: continue
        h = np.average(z[W], weights=ln[W]) - np.average(z[S], weights=ln[S])
        if h > .1: g = q == p; out.append((*np.average(c[g], 0, a[g]).round(2).tolist(), round(float(ar[p]), 2), np.flatnonzero(g)))
    return sorted(out, key=lambda r: -r[3])


def names_of(pal):
    sys.path.insert(0, str(Path(__file__).resolve().parent)); import review_crops as RC; return list(RC.hexes(pal)[0])


def check(mesh, pal):
    z = np.load(mesh); n = names_of(pal); i = lambda k: n.index(k) if k in n else -9; return find(z["v"], z["f"], z["l"], i("skin"), i("white"), i("black"))


if __name__ == "__main__":
    sys.path[:0] = [str(Path(__file__).resolve().parents[1])]; import npz_store  # noqa: F401
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("mesh", nargs="+"); ap.add_argument("--pal", required=True); ap.add_argument("--fix"); a = ap.parse_args(); bad = 0
    for m in a.mesh:
        R = check(m, a.pal); bad += len(R); print(Path(m).name, "FAIL: " + "; ".join(f"black in the mouth {r[3]} mm2 at {r[0]},{r[1]},{r[2]}" for r in R) if R else "no black in a mouth")
        if a.fix and R:
            z = dict(np.load(m)); z["l"] = np.array(z["l"]); z["l"][np.concatenate([r[4] for r in R])] = names_of(a.pal).index("skin"); np.savez(a.fix, **z); left = check(a.fix, a.pal); print("->", a.fix, "left:", len(left)); bad = len(left)
    sys.exit(bool(bad))
