"""Rejoin bride + groom parts into ONE closed mesh as Tripo made it (owner 2026-12-05: one piece, never split).
Drops the glue-cap faces of the per-person cut and welds the two cut loops (exact twins, then the few left within --tol
to the nearest loop vertex of the other person). Faces that collapse are dropped. Prints edge checks.
usage: rejoin_cut.py IN.npz OUT.npz [--tol 0.25]"""
import argparse, numpy as np
from scipy.spatial import cKDTree
ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--tol", type=float, default=0.25)
a = ap.parse_args()
z = np.load(a.inp); V = np.asarray(z["v"], float); F = z["f"].astype(np.int64); keep = ~z["cap"]
per = z["person"] if "person" in z.files else None
def edges(F):
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    return np.unique(E, axis=0, return_counts=True)
F1 = F[keep]; u, c = edges(F1); bv = np.unique(u[c == 1])
vp = np.full(len(V), -1); 
if per is not None:
    for p in (0, 1): vp[np.unique(F[per == p])] = p
m = np.arange(len(V))
t = cKDTree(V[bv]); d, j = t.query(V[bv], k=2)
for i in range(len(bv)):                      # exact twins: map to the smaller index
    if d[i, 1] < 1e-6:
        x, y = bv[i], bv[j[i, 1]]; m[max(x, y)] = min(x, y)
left = [v for v in bv if m[v] == v and not any(m[w] == v for w in ())]
twinned = set(m[bv][m[bv] != bv]) | set(bv[m[bv] != bv])
lone = [v for v in bv if v not in twinned]
for v in lone:                                # the few without a twin: nearest loop vertex of the other person
    other = [w for w in bv if w != v and (per is None or vp[w] != vp[v])]
    k = cKDTree(V[other]).query(V[v])
    if k[0] <= a.tol:
        m[v] = m[other[k[1]]]
print(f"cap faces dropped {int((~keep).sum()):,}; loop vertices {len(bv)}; twins welded {len(twinned)}; "
      f"lone {len(lone)} (max gap {max([cKDTree(V[[w for w in bv if w != v]]).query(V[v])[0] for v in lone] or [0]):.3f} mm)")
F2 = m[F1]
ok = (F2[:, 0] != F2[:, 1]) & (F2[:, 1] != F2[:, 2]) & (F2[:, 0] != F2[:, 2])
F2 = F2[ok]
u, c = edges(F2)
print(f"collapsed faces dropped {int((~ok).sum())}; open edges {int((c == 1).sum())}, non-manifold edges {int((c > 2).sum())}")
used = np.unique(F2); ren = np.full(len(V), -1); ren[used] = np.arange(len(used))
out = {"v": V[used], "f": ren[F2].astype(np.int32)}
for k in z.files:
    if k in ("v", "f"): continue
    arr = z[k]
    if arr.shape[:1] == (len(F),): out[k] = arr[keep][ok]
out["cap"] = np.zeros(len(out["f"]), bool)
np.savez(a.out, **out)
print(f"wrote {a.out}: {len(out['f']):,} faces")
