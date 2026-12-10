"""A5 circle 4: raised-arm CUFF gold by its sculpt (C1), not the ragged texture patches.
relief (band-pass, couple_green_saree relief.py) on faces within 9 mm of the cuff; grooves = relief < -G; the largest
non-groove component = the cuff piece (box + rings + strap + button), the next = the sleeve. Groove faces are split
mid-groove: vertex graph distance to the cuff minus distance to every other region -> conforming cut at 0.
Cuff faces -> gold (3) (skin/black/gem untouched); sleeve component -> white.  usage: a5_cuff.py in.npz out.npz [G]"""
import sys, json, numpy as np
from pathlib import Path
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "projects/couple_green_saree/color_r1/work")); import relief as RL
from pipeline import conforming_cut as CC
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
IN, OUT = sys.argv[1], sys.argv[2]; G = float(sys.argv[3]) if len(sys.argv) > 3 else 0.05
RZ = 9.0
z = dict(np.load(IN)); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
P = np.array(json.load(open("a5_points.json"))["cuff"]["p"])
c = V[F].mean(1); zone = np.linalg.norm(c - P, axis=1) < RZ
rel = RL.relief(V, F, zone, 30); rel = rel[0] if isinstance(rel, tuple) else rel
with np.errstate(all="ignore"):
    fr = np.nanmean(rel[F], 1)
groove = zone & (fr < -G)
keep = zone & ~groove
ids = np.flatnonzero(keep); n = len(ids)
vf = coo_matrix((np.ones(3 * n), (F[ids].ravel(), np.repeat(np.arange(n), 3))), shape=(len(V), n)).tocsr()
_, cl = connected_components(vf.T @ vf, directed=False)
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
a = np.bincount(cl, ar[ids]); order = np.argsort(-a)
cuff_f = ids[cl == order[0]]; sleeve_f = ids[cl == order[1]]
other_f = np.r_[ids[~np.isin(cl, order[:1])], np.flatnonzero(~zone & (np.linalg.norm(c - P, axis=1) < RZ + 1.5))]
# vertex graph on the zone (+ margin) for mid-groove distances
sub = np.flatnonzero(np.linalg.norm(c - P, axis=1) < RZ + 1.5)
E = np.r_[F[sub][:, [0, 1]], F[sub][:, [1, 2]], F[sub][:, [2, 0]]]
w = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)
Gm = coo_matrix((np.r_[w, w], (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(len(V), len(V))).tocsr()
vs = np.unique(F[sub]); mp = -np.ones(len(V), np.int64); mp[vs] = np.arange(len(vs)); Gs = Gm[vs][:, vs]
def dist(fs):
    src = mp[np.unique(F[fs])]; src = src[src >= 0]
    return dijkstra(Gs, directed=False, indices=src, min_only=True, limit=3.0)
dc = np.full(len(V), np.inf); do = np.full(len(V), np.inf)
dc[vs] = dist(cuff_f); do[vs] = dist(other_f)
# boundary scalar only on groove vertices between the two; the cuff piece itself never cut
gv = np.unique(F[groove]); sv = np.full(len(V), np.nan)
okv = gv[np.isfinite(dc[gv]) & np.isfinite(do[gv])]
sv[okv] = dc[okv] - do[okv]
pid = np.arange(len(F))
V2, F2, arrs, ncut = CC.split(V, F, sv, [L, pid]); L2, pid = arrs
c2 = V2[F2].mean(1); ar2 = np.linalg.norm(np.cross(V2[F2[:, 1]] - V2[F2[:, 0]], V2[F2[:, 2]] - V2[F2[:, 0]]), axis=1) / 2
isc = np.isin(pid, cuff_f)
gfa = np.isin(pid, np.flatnonzero(groove))
svf = np.nanmean(np.where(np.isfinite(sv), sv, np.nan)[F2], 1) if False else None
# groove faces: cuff side if mean vertex (dc - do) < 0 (vertices not cut keep their original scalar)
sv2 = np.full(len(V2), np.nan); sv2[:len(V)] = sv
dcv = np.full(len(V2), np.inf); dov = np.full(len(V2), np.inf); dcv[:len(V)] = dc; dov[:len(V)] = do
dd = np.full(len(V2), np.nan); dd[:len(V)] = np.clip(np.nan_to_num(dc, posinf=10.0) - np.nan_to_num(do, posinf=10.0), -10, 10)
dd[:len(V)][np.isfinite(sv)] = sv[np.isfinite(sv)]
with np.errstate(all="ignore"):
    s_face = np.nanmean(dd[F2], 1)          # groove faces: nearer the cuff piece than any other region
cuff_side = isc | (gfa & (s_face < 0))
tog = cuff_side & np.isin(L2, [2, 3])
before = L2.copy()
L2[tog] = 3
slv = np.isin(pid, sleeve_f) & (L2 == 3)
L2[slv] = 2
E2 = np.sort(np.r_[F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]], 1); _, cnt = np.unique(E2, axis=0, return_counts=True)
info = dict(G=G, comps=a[order[:6]].round(1).tolist(), cuff_mm2=round(float(ar2[cuff_side].sum()), 1),
            white_to_gold_mm2=round(float(ar2[tog & (before == 2)].sum()), 2), sleeve_gold_to_white_mm2=round(float(ar2[slv].sum()), 2),
            cut_faces=int(ncut), edges_not2=int((cnt != 2).sum()), faces=int(len(F2)))
print(json.dumps(info))
out = {k: z[k] for k in z}
for k in ("rgb", "parent", "kind", "protect"):
    if k in z and len(z[k]) == len(F):
        out[k] = z[k][pid]
out.update(v=V2.astype(np.float32), f=F2.astype(np.int32), l=L2.astype(np.int16))
np.savez(OUT, **out); json.dump(info, open("a5_cuff.json", "w"), indent=1)
