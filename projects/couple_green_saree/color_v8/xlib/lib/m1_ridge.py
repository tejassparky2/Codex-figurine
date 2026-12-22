"""m1: snap every black|skin edge (brows, hairline, sideburns; not the eye zone) to the nearest curvature valley within
a tolerance: binary s-t min-cut (PyMaxflow) on the faces of a +-TOL mm band round the current edge, cut cost per shared
edge = len * (0.05 + exp(-k * valley_n)) (cheap along valleys: foot of the brow pad / hair mass), a weak keep-term
(0.15 x area_n per changed face) so it does not shortcut corners; band faces touching outside black are tied to the
source, touching outside skin to the sink.  Valley = -H (concave mean curvature, cotan Laplacian on a Laplacian-
smoothed copy, 8 position + 6 field iterations ~ 0.15-0.3 mm scale), normalised by its p90.
usage: m1_ridge.py WHO [--inp npz] [--tol 0.4] [--k 3] [--out npz]"""
import sys, json, time, argparse
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

ap = argparse.ArgumentParser()
ap.add_argument("who"); ap.add_argument("--inp"); ap.add_argument("--out")
ap.add_argument("--tol", type=float, default=0.4); ap.add_argument("--k", type=float, default=3.0)
ap.add_argument("--keep", type=float, default=0.15)
a = ap.parse_args()
who = a.who
t0 = time.time()
d = C.load(a.inp or C.X / f"base/{who}.npz")
V, F, L = d["v"], d["f"], d["l"].astype(np.int64)
fx = C.fixed_mask(d, who)
ez = C.eye_zone(d, who, 2.4)
may = ~fx & ~ez & np.isin(L, [C.BLACK, C.SKIN])
fa, fb, e = C.face_adj(F, len(V))
elen = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)
bd = may[fa] & may[fb] & (L[fa] != L[fb])
mids = (V[e[bd, 0]] + V[e[bd, 1]]) / 2
cen = V[F].mean(1)
dist, _ = cKDTree(mids).query(cen, distance_upper_bound=a.tol)
band = may & np.isfinite(dist)
valley, ridge, Hs = C.valley_strength(d)
vn = np.clip(valley / max(np.percentile(valley[valley > 0], 90), 1e-6), 0, 1)
ve = (vn[e[:, 0]] + vn[e[:, 1]]) / 2
ar = C.face_areas(V, F); arn = ar / ar.mean()
import maxflow
ids = np.flatnonzero(band); idx = np.full(len(F), -1); idx[ids] = np.arange(len(ids))
g = maxflow.Graph[float](len(ids), len(fa)); g.add_nodes(len(ids))
w = elen / elen.mean() * (0.05 + np.exp(-a.k * ve))
both = band[fa] & band[fb]
g.add_edges(idx[fa[both]], idx[fb[both]], w[both], w[both])
src = np.zeros(len(ids)); snk = np.zeros(len(ids))
BIG = 1e6
for x, y in ((fa, fb), (fb, fa)):
    m = band[x] & ~band[y]
    np.add.at(src, idx[x[m]], np.where(L[y[m]] == C.BLACK, BIG, 0.0))
    np.add.at(snk, idx[x[m]], np.where(L[y[m]] != C.BLACK, BIG, 0.0))
# keep term: black faces prefer source, skin faces prefer sink
src += np.where(L[ids] == C.BLACK, a.keep * arn[ids], 0.0)
snk += np.where(L[ids] == C.SKIN, a.keep * arn[ids], 0.0)
g.add_grid_tedges(np.arange(len(ids)), src, snk)
flow = g.maxflow()
seg = g.get_grid_segments(np.arange(len(ids)))          # True = sink side
L2 = L.copy(); L2[ids] = np.where(seg, C.SKIN, C.BLACK)
d2 = dict(d); d2["l"] = L2.astype(np.uint8)
d2, npr = C.prune_islands(d2, labels=(C.SKIN, C.BLACK), max_mm2=0.5, keep=fx | ez)
ch = d2["l"] != L
# how much of the new edge sits on a valley (vn > 0.5) vs before
def on_valley(Lx):
    bdx = may[fa] & may[fb] & (Lx[fa] != Lx[fb])
    return round(float((elen[bdx] * (ve[bdx] > 0.5)).sum() / max(elen[bdx].sum(), 1e-9)), 3)
info = dict(tol=a.tol, k=a.k, band_faces=int(band.sum()), changed_mm2=round(float(ar[ch].sum()), 3), pruned=npr,
            edge_on_valley_before=on_valley(L), edge_on_valley_after=on_valley(d2["l"].astype(np.int64)),
            runtime_s=round(time.time() - t0, 1), faces=len(F))
out = Path(a.out) if a.out else C.X / f"m1_ridge/{who}.npz"
C.save(out, d2)
json.dump(info, open(out.with_suffix(".json"), "w"), indent=1)
print(who, info)
