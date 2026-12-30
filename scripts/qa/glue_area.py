"""glue_area.py NAME=part.npz ... --joint "holder>head" --joint "wheel>body+floor" ... [--min 60] [--gap .45] : does the glue really TOUCH both parts?  Area in mm2 where two faces look at each other within --gap mm.
Owner 2026-12-30 "Head not getting glued tried many" / "Why you didn't made then glue perfect?": a flat holder in a cone-shaped hole passed "goes in, no overlap, 0.15 mm room" and touched the head only along its edge.
All parts in their glued position, one frame.  FAIL (exit 1) under --min mm2, or when less than --share of the face that carries the glue (the face the moving part is pushed with, --push x,y,z) has the other part behind it."""
import argparse, sys, numpy as np; from scipy.spatial import cKDTree
def pts(v, f, per=12, top=1500000):
    T = v[f]; k = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a = np.linalg.norm(k, axis=1); g = a > 1e-9; T, k, a = T[g], k[g], a[g]; S = a.sum() / 2; N = int(min(top, max(S * per, 20000))); r = np.random.default_rng(1); i = r.choice(len(T), N, p=a / a.sum()); u = r.random((N, 2)); s = u.sum(1) > 1; u[s] = 1 - u[s]
    return T[i, 0] + u[:, :1] * (T[i, 1] - T[i, 0]) + u[:, 1:] * (T[i, 2] - T[i, 0]), (k / a[:, None])[i], S / N
def area(A, Bs, gap=.45):                                # A, Bs = pts(...) ; -> area, hit mask, gaps
    p, n, w = A; best = np.full(len(p), np.inf)
    for q, m, _ in Bs:
        d, i = cKDTree(q).query(p, distance_upper_bound=gap, workers=-1); h = np.isfinite(d); h[h] = (n[h] * m[i[h]]).sum(1) < -.7; best[h] = np.minimum(best[h], d[h])
    return np.isfinite(best).sum() * w, np.isfinite(best), best
def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("parts", nargs="+"); a.add_argument("--joint", action="append", required=True); a.add_argument("--min", type=float, default=60.); a.add_argument("--gap", type=float, default=.45); a.add_argument("--share", type=float, default=.5); a = a.parse_args(); M, bad = {}, 0
    for s in a.parts: n, f = s.split("=", 1); z = np.load(f); M[n] = pts(z["v"].astype(float), z["f"].astype(np.int64))
    for j in a.joint:
        j, _, push = j.partition("@"); x, B = j.split(">"); S, h, g = area(M[x], [M[b] for b in B.split("+")], a.gap); t = ""; ok = S >= a.min
        if push:                                         # e.g. holder>head@0,0,1 : the face that looks up is the one that gets the glue
            d = np.array([float(q) for q in push.split(",")]); d /= np.linalg.norm(d); f = M[x][1] @ d > .5; r = (h & f).sum() / max(f.sum(), 1); t = f", {100 * r:.0f} % of the pushed face touches"; ok &= r >= a.share
        bad += not ok; print(f"{'PASS' if ok else 'FAIL'}  {j:28s} {S:7.0f} mm2 of glue area, middle gap {np.median(g[h]) if h.any() else float('nan'):.2f} mm{t}")
    print("GLUE AREA", "PASS" if not bad else "FAIL"); return bool(bad)
if __name__ == "__main__": sys.exit(main())
