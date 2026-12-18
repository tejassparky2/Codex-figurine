"""diff_circles.py: circles from a FIX.  What changed between the mesh the owner rejected and the one he accepted is what he circled
(owner 2026-12-18: "Always log all circles and fix i say so we can automate it").  A spot = a connected patch of the BEFORE mesh whose
colour differs on the AFTER mesh, or whose clay moved (clay-follows-paint fixes smooth the clay and leave the paint).
usage: python diff_circles.py BEFORE.npz AFTER.npz OUT.json [--min-mm2 1.0] [--move 0.08] [--tol 0.6]
OUT.json: [{"name", "at": [x,y,z], "radius", "mm2", "kind": "paint"|"clay"}]   (same format as bare_edge.py --circles)"""
import argparse, json
import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree


def spots(Vb, Fb, Lb, Va, Fa, La, min_mm2=1.0, move=.08, tol=.6):
    tb = Vb[Fb]; cb = tb.mean(1); ab = np.linalg.norm(np.cross(tb[:, 1] - tb[:, 0], tb[:, 2] - tb[:, 0]), axis=1) / 2
    ca = Va[Fa].mean(1); d, j = cKDTree(ca).query(cb, workers=-1)
    if np.median(d) > .3:
        raise SystemExit(f"the two meshes are not in one frame (median distance {np.median(d):.2f} mm)")
    paint = (La[j] != Lb) & (d <= tol); dv = cKDTree(Va).query(cb, workers=-1)[0]; clay = (d > move) & (dv > move) & ~paint
    e = np.sort(np.concatenate([Fb[:, [0, 1]], Fb[:, [1, 2]], Fb[:, [2, 0]]]), 1); f = np.tile(np.arange(len(Fb)), 3)
    o = np.lexsort((e[:, 1], e[:, 0])); e, f = e[o], f[o]; s = (e[1:] == e[:-1]).all(1); p, q = f[:-1][s], f[1:][s]
    out = []
    for kind, m in (("paint", paint), ("clay", clay)):
        k = m[p] & m[q]; n = len(Fb); _, lab = connected_components(sparse.coo_matrix((np.ones(k.sum()), (p[k], q[k])), shape=(n, n)), directed=False)
        lab[~m] = -1; ar = np.bincount(lab[m], ab[m]) if m.any() else np.zeros(0)
        for g in np.flatnonzero(ar >= min_mm2):
            i = np.flatnonzero(lab == g); c = (cb[i] * ab[i][:, None]).sum(0) / ab[i].sum(); c = cb[i][np.linalg.norm(cb[i] - c, axis=1).argmin()]
            out.append(dict(name=f"{kind}{len(out)}_{ar[g]:.1f}mm2", at=[round(float(x), 3) for x in c], radius=round(float(min(2.0, max(.5, np.sqrt(ar[g] / np.pi)))), 2),
                            mm2=round(float(ar[g]), 2), kind=kind))
    return sorted(out, key=lambda x: -x["mm2"])


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("before"); a.add_argument("after"); a.add_argument("out"); a.add_argument("--min-mm2", type=float, default=1.0)
    a.add_argument("--move", type=float, default=.08); a.add_argument("--tol", type=float, default=.6); a = a.parse_args()
    b, c = np.load(a.before), np.load(a.after)
    S = spots(b["v"].astype(float), b["f"].astype(np.int64), b["l"].astype(int), c["v"].astype(float), c["f"].astype(np.int64), c["l"].astype(int), a.min_mm2, a.move, a.tol)
    json.dump(S, open(a.out, "w"), indent=0); print(len(S), "spots", round(sum(s["mm2"] for s in S), 1), "mm2;", sum(s["kind"] == "clay" for s in S), "clay")
