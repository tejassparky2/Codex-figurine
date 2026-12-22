"""height_recolour.py IN.npz OUT.npz --pal name=#hex,... --rule FROM>TO:Z0-Z1 ... : print-file colour changes by height (upright mm).

One head can hold a second colour after a pause only when the two colours never share a layer.  A rule repaints colour FROM as TO between Z0 and Z1.
  brown>black:69.28-200     beads that go on past the height where the hair starts print in black
  white>skin:45-97          shirt buttons print in skin colour
Where a FROM patch crosses Z0 or Z1 the mesh is cut exactly there (every triangle on that plane is split, so it stays closed): pick Z = a layer line
(n x 0.16 for an UPRIGHT print) and put it in a groove between two beads, so no layer carries both colours and no bead gets two.
Before/after ranges are printed; run the pause planner on OUT.   (order 52, 2026-12-22)
"""
import argparse, sys
import numpy as np


def plane_split(V, F, arrs, h, eps=1e-6):
    """Split every triangle that crosses z=h along it.  V float64.  Returns V, F, arrs (per-face arrays follow)."""
    z = V[:, 2].copy(); near = np.abs(z - h) < 2e-3; V = V.copy(); V[near, 2] = h     # snap vertices that already lie on the line: no slivers
    s = np.sign(np.where(np.abs(V[:, 2] - h) < eps, 0, V[:, 2] - h)).astype(int); q = s[F]
    cross = (q.min(1) < 0) & (q.max(1) > 0); idx = np.where(cross)[0]
    if not len(idx): return V, F, arrs
    edge = {}; newv = []; nf = []; par = []
    def cut(a, b):
        k = (a, b) if a < b else (b, a)
        if k not in edge:
            p, r = V[k[0]], V[k[1]]; u = (h - p[2]) / (r[2] - p[2]); w = p + u * (r - p); w[2] = h; edge[k] = len(V) + len(newv); newv.append(w)
        return edge[k]
    for i in idx:
        f = F[i]; t = s[f]
        if (t == 0).any():                      # one corner on the line: two pieces
            j = int(np.where(t == 0)[0][0]); a, b, c = int(f[j]), int(f[(j + 1) % 3]), int(f[(j + 2) % 3]); m = cut(b, c); nf += [(a, b, m), (a, m, c)]; par += [i, i]
        else:                                   # one corner alone on its side: three pieces
            j = int(np.where(t == (1 if (t > 0).sum() == 1 else -1))[0][0]); a, b, c = int(f[j]), int(f[(j + 1) % 3]), int(f[(j + 2) % 3])
            m, n = cut(a, b), cut(a, c); nf += [(a, m, n), (m, b, c), (m, c, n)]; par += [i, i, i]
    keep = ~cross; src = np.r_[np.where(keep)[0], np.array(par, int)]
    return np.vstack([V, np.array(newv)]), np.vstack([F[keep], np.array(nf, F.dtype)]), {k: v[src] for k, v in arrs.items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--pal", required=True); ap.add_argument("--rule", action="append", required=True); a = ap.parse_args()
    names = [p.split("=")[0].strip() for p in a.pal.split(",")]; d = dict(np.load(a.inp, allow_pickle=True)); V, F = d.pop("v").astype(float), d.pop("f")
    arrs = {k: v for k, v in d.items() if np.ndim(v) and len(v) == len(F)}; rest = {k: v for k, v in d.items() if k not in arrs}
    rules = []
    for r in a.rule:
        c, h = r.split(":"); x, y = c.split(">"); z0, z1 = map(float, h.split("-")); rules.append((names.index(x), names.index(y), z0, z1, r))
    for x, y, z0, z1, r in rules:
        for h in (z0, z1):
            z = V[F[arrs["l"] == x]][:, :, 2]
            if len(z) and ((z.min(1) < h - 1e-6) & (z.max(1) > h + 1e-6)).any(): V, F, arrs = plane_split(V, F, arrs, h); print(f"cut at z {h}: {len(F)} faces")
        t = V[F]; z = t[:, :, 2]; m = (arrs["l"] == x) & (z.min(1) >= z0 - 1e-6) & (z.max(1) <= z1 + 1e-6); ar = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2
        front = m & (np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 1] < 0); arrs["l"] = arrs["l"].copy(); arrs["l"][m] = y; print(f"{r}: {ar[m].sum():.1f} mm2 ({ar[front].sum():.1f} facing the front)")
    e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1); k = e[:, 0].astype(np.int64) * len(V) + e[:, 1]; _, c = np.unique(k, return_counts=True); bad = int((c != 2).sum())
    z = V[F][:, :, 2]; [print(f"  {n:<8} z {z[arrs['l'] == i].min():6.2f} - {z[arrs['l'] == i].max():6.2f}") for i, n in enumerate(names) if (arrs["l"] == i).any()]
    print("open or doubled edges:", bad); np.savez(a.out, v=V, f=F, **arrs, **rest); return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
