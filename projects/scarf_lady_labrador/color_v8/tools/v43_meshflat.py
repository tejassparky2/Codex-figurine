"""v43_meshflat.py MESH OUTDIR [--min 0.8] [--ang 14] [--off 0.05] [--skip 34,45,..] : colour edges with NO clay line under them, measured ON THE MESH
(2026-12-22: v31_flatedge read a round fingertip as a crease and never saw hidden sides, so half-painted fingertips passed with 0 findings).
At every colour-boundary edge the two colours' own surface within 0.4 mm is compared: angle between their mean normals (crease) and offset along the
normal (step).  Both small = the paint border lies on smooth clay = leak or a border that needs a reason.  Clusters >= --min mm, worst first, with pictures."""
import sys; from pathlib import Path
import numpy as np, cv2
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
a = sys.argv; g = lambda k, d: float(a[a.index(k) + 1]) if k in a else d
out = Path(a[2]); out.mkdir(parents=True, exist_ok=True); MIN, ANG, OFF = g("--min", .8), g("--ang", 14), g("--off", .05); RAD = 0.4
SKIP = set((a[a.index("--skip") + 1] if "--skip" in a else "34,45,35,12").split(","))
PAL = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in ["#E6BAA8", "#1C1C20", "#F4F4F2", "#01387B", "#FFCC33", "#8C979D", "#D7CAAB", "#F1B3C0"]], float)
z = np.load(a[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(int); n = len(V)
T = V[F]; fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A = np.linalg.norm(fn, axis=1) / 2; C = T.mean(1)
e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); key = e[:, 0] * n + e[:, 1]; o = np.argsort(key, kind="stable"); k = key[o]; s = np.flatnonzero(k[1:] == k[:-1])
f1, f2 = o[s] % len(F), o[s + 1] % len(F); m = L[f1] != L[f2]; f1, f2, ed = f1[m], f2[m], e[o[s]][m]
mid = V[ed].mean(1); ln = np.linalg.norm(V[ed[:, 0]] - V[ed[:, 1]], axis=1); pr = np.minimum(L[f1], L[f2]) * 10 + np.maximum(L[f1], L[f2])
# one sample per 0.12 mm cell and pair
q = np.unique(np.c_[np.floor(mid / 0.12).astype(int), pr], axis=0, return_index=True)[1]; q = q[~np.isin(pr[q], [int(t) for t in SKIP if t])]
near = cKDTree(mid).query(C, distance_upper_bound=RAD + .05)[0] < np.inf; idx = np.flatnonzero(near); tr = cKDTree(C[idx]); bad = np.zeros(len(q), bool); angs = np.zeros(len(q)); offs = np.zeros(len(q))
def patch(j, lab, n0):
    t = j[(L[j] == lab) & (fn[j] @ n0 > 0)]; w = A[t]
    return (None, None) if w.sum() < .01 else (fn[t].sum(0) / np.linalg.norm(fn[t].sum(0)), (C[t] * w[:, None]).sum(0) / w.sum())
for i, b in enumerate(tr.query_ball_point(mid[q], RAD, workers=-1)):
    j = idx[np.array(b, int)]; u, v = f1[q[i]], f2[q[i]]; n0 = fn[u] / max(np.linalg.norm(fn[u]), 1e-12) + fn[v] / max(np.linalg.norm(fn[v]), 1e-12)
    na, ca = patch(j, L[u], n0); nb, cb = patch(j, L[v], n0)
    if na is None or nb is None: continue
    angs[i] = np.degrees(np.arccos(np.clip(na @ nb, -1, 1))); d = cb - ca; h = na + nb; h /= np.linalg.norm(h); offs[i] = abs(d @ h); bad[i] = angs[i] < ANG and offs[i] < OFF
X = mid[q][bad]; p_ = pr[q][bad]; pa = cKDTree(X).query_pairs(.4, output_type="ndarray"); pa = pa[p_[pa[:, 0]] == p_[pa[:, 1]]]
cc = connected_components(coo_matrix((np.ones(len(pa)), (pa[:, 0], pa[:, 1])), shape=(len(X),) * 2), directed=False)[1]; res = []
for j in range(cc.max() + 1):
    t = cc == j; ext = np.linalg.norm(np.ptp(X[t], 0))
    if ext >= MIN: res.append((t.sum() * .12, ext, p_[t][0], X[t], np.median(angs[bad][t])))
res.sort(key=lambda r: -r[1]); print(len(res), f"smooth-clay colour edges >= {MIN} mm,", round(sum(r[1] for r in res), 1), "mm")
E = RD.EmbreeIds(V, F); FN = fn / np.maximum(2 * A, 1e-12)[:, None]; tc = cKDTree(C); tiles = []
for i, (_, ext, p, x, an) in enumerate(res[:75]):
    c = x[np.argmin(np.linalg.norm(x - x.mean(0), axis=1))]; nn = FN[tc.query(c, 30)[1]].mean(0); yaw = np.degrees(np.arctan2(nn[0], -nn[1])); el = np.degrees(np.arcsin(np.clip(nn[2] / np.linalg.norm(nn), -1, 1)))
    r = max(2.5, ext * .75); best = None
    for dy in (0, 40, -40, 80, -80):      # turn until the spot is not hidden
        for de in (0, 30, -30):
            y, w = yaw + dy, float(np.clip(el + de, -85, 85)); ids, fr = RD.ortho(E, None, RD.view_dir(y, w), c, r, r, 300 / 2 / r); h = ids[145:155, 145:155]; h = h[h >= 0]
            vis = 0 if not len(h) else (np.linalg.norm(C[h] - c, axis=1) < .8).mean()
            if best is None or vis > best[0] + .15: best = (vis, y, w, ids, fr)
        if best[0] > .8: break
    vis, y, w, ids, fr = best; print(f"{i:2d} {ext:5.1f} mm  {p // 10}|{p % 10}  at {c.round(1).tolist()}  angle {an:.0f}  view {y:.0f}:{w:.0f} visible {vis:.1f}")
    f = np.clip(ids, 0, None); ld = -fr["d"] + .4 * fr["u"] + .3 * fr["s"]; ld /= np.linalg.norm(ld); sh = np.clip(np.abs(FN[f] @ ld), 0, 1) ** 1.5 * .75 + .25; ok = ids >= 0
    im = np.full(ids.shape + (3,), 255.); im[ok] = PAL[L[f[ok]]] * sh[ok, None]; cl = np.full_like(im, 255.); cl[ok] = 215 * sh[ok, None]
    t = cv2.resize(np.hstack([im[:300, :300], cl[:300, :300]]).astype(np.uint8), (600, 300)); cv2.putText(t, f"{i}: {ext:.1f}mm", (5, 18), 0, .55, (255, 0, 0), 2); tiles.append(t)
for old in out.glob("mf_*.jpg"): old.unlink()
for s in range(0, len(tiles), 18):
    b = tiles[s:s + 18]; b += [np.full((300, 600, 3), 255, np.uint8)] * (18 - len(b)); cv2.imwrite(str(out / f"mf_{s // 18}.jpg"), np.vstack([np.hstack(b[i:i + 3]) for i in range(0, 18, 3)])[..., ::-1])
