"""pieces.py MESH.npz --pal JOB.yaml [--max 12] [--merge OUT.npz "brown<4,orange<30>skin,red<2"] : every separate patch of every colour, smallest first, with its place and what is round it.
A colour that belongs to one part (beads, dhoti, garland) has a few big pieces; the small ones are strays.  --merge: pieces of a colour under N mm2 take the colour they share the
longest border with, or the one after '>'.  Faces marked protect (eyes, tilak) are never changed."""
import argparse, re, sys
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components
R = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R / "scripts"), str(R / "scripts/qa")]
import npz_store  # noqa: F401,E402
import review_crops as RC  # noqa: E402


def graph(V, F):
    e = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); k = e[:, 0].astype(np.int64) * len(V) + e[:, 1]; o = np.argsort(k, kind="stable"); f = np.tile(np.arange(len(F)), 3)[o]; k = k[o]; m = np.flatnonzero(k[1:] == k[:-1]); return f[m], f[m + 1], np.linalg.norm(V[e[o][m][:, 0]] - V[e[o][m][:, 1]], axis=1)


def pieces(L, fa, fb, el, area, cen):
    n = len(L); s = L[fa] == L[fb]; _, c = connected_components(sparse.coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(n, n)), directed=False); q = np.bincount(c, area); at = np.stack([np.bincount(c, area * cen[:, k]) / np.maximum(q, 1e-12) for k in range(3)], 1); lab = np.zeros(len(q), int); lab[c] = L; b = ~s
    B = np.zeros((len(q), int(L.max()) + 1)); np.add.at(B, (c[fa[b]], L[fb[b]]), el[b]); np.add.at(B, (c[fb[b]], L[fa[b]]), el[b]); return c, q, at, lab, B


def main():
    a = argparse.ArgumentParser(description=__doc__); a.add_argument("mesh"); a.add_argument("--pal", required=True); a.add_argument("--max", type=float, default=12.); a.add_argument("--merge", nargs=2); a = a.parse_args()
    z = dict(np.load(a.mesh)); N, _ = RC.hexes(a.pal); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(int); t = V[F]; A = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2; G = graph(V, F); pr = z["protect"].astype(bool) if "protect" in z else np.zeros(len(F), bool)
    if a.merge:
        c, q, at, lab, B = pieces(L, *G, A, t.mean(1)); keep = (np.bincount(c, pr) > 0) & (q > .05)
        for r in a.merge[1].split(","):
            n, mx, to = re.fullmatch(r"(\w+)<([\d.]+)(?:>(\w+))?", r).groups(); p = np.flatnonzero((lab == N.index(n)) & (q < float(mx)) & ~keep)
            for k in p: L[c == k] = N.index(to) if to else int(B[k].argmax())
            print(f"{r}: {len(p)} pieces, {q[p].sum():.2f} mm2")
        z["l"] = L.astype(z["l"].dtype); np.savez(a.merge[0], **z)
    c, q, at, lab, B = pieces(L, *G, A, t.mean(1))
    for k, n in enumerate(N):
        i = np.flatnonzero(lab == k); i = i[np.argsort(q[i])]; print(f"{n}: {len(i)} pieces, {q[i].sum():.0f} mm2; biggest {', '.join(f'{v:.0f}' for v in q[i][::-1][:6])}")
        for j in i[q[i] < a.max][:14]: print(f"    {q[j]:6.2f} mm2 at {at[j].round(1).tolist()} in {N[B[j].argmax()]}")


if __name__ == "__main__": main()
