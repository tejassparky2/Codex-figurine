"""experiment: does a PROUD-NESS (top-hat relief) signal on the mesh separate the accepted face features from skin?
relief_s = offset of a vertex along its normal from the surface heat-smoothed at scale s mm (area-weighted implicit
step, so the scale is right on non-uniform meshes).  AUC (area weighted) of each accepted colour vs skin inside the
face zone, for s = 0.5, 1, 2 mm, and for the multi-scale max."""
import sys, json, numpy as np
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/qa"); sys.path.insert(0, ".")
from scipy import sparse
from scipy.sparse.linalg import cg
import clay_parts as CP
C, name, zone = sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3].split(",")]
P = CP.load_part(f"{C}/{name}.npz"); z = np.array(zone).reshape(3, 2)
names = json.load(open(f"{C}/{name}.json"))["names"]
# crop: faces in the zone grown by 4 mm, re-indexed
zg = z + np.array([-4.0, 4.0])
keep = ((P.cent >= zg[:, 0]) & (P.cent <= zg[:, 1])).all(1)
F = P.F[keep]; vid, inv = np.unique(F.ravel(), return_inverse=True); F = inv.reshape(-1, 3); V = P.V[vid]
L = P.L[keep]; A = P.area[keep]; N = P.normal[keep]; cen = P.cent[keep]
inz = ((cen >= z[:, 0]) & (cen <= z[:, 1])).all(1)
nv = len(V)
e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); e = np.unique(e, axis=0)
Wm = sparse.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(nv, nv)).tocsr()
Lap = sparse.diags(np.asarray(Wm.sum(1)).ravel()) - Wm
va = np.zeros(nv); np.add.at(va, F.ravel(), np.repeat(A / 3, 3))
vn = np.zeros((nv, 3))
for k in range(3): np.add.at(vn, F[:, k], N * A[:, None])
vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
def auc(score, pos, neg, w):
    s = np.r_[score[pos], score[neg]]; y = np.r_[np.ones(pos.sum()), np.zeros(neg.sum())]; ww = np.r_[w[pos], w[neg]]
    o = np.argsort(s); y, ww = y[o], ww[o]
    cn = np.cumsum(ww * (1 - y)); return float((ww * y * cn).sum() / max((ww * y).sum() * (ww * (1 - y)).sum(), 1e-12))
rel = {}
for s in (0.5, 1.0, 2.0):
    M = sparse.diags(va) + (s ** 2 / 2.0) * 0.577 * Lap
    S = np.stack([cg(M, va * V[:, k], x0=V[:, k], maxiter=400, rtol=1e-6)[0] for k in range(3)], 1)
    rel[s] = (((V - S) * vn).sum(1))[F].mean(1)
    print(f"  scale {s}: smoothing moved vertices by median {np.median(np.linalg.norm(V - S, axis=1)):.3f} mm; relief p5/p50/p95 {np.percentile(rel[s][inz], [5, 50, 95]).round(3)}")
rel["max"] = np.maximum.reduce([rel[0.5], rel[1.0], rel[2.0]])
si = names.index("skin"); skin = inz & (L == si)
print(f"{name}: face-zone faces {int(inz.sum())}; AUC of relief (colour vs skin; 0.5 = no signal, 1 = proud, 0 = sunk)")
for k, nm in enumerate(names):
    m = inz & (L == k)
    if k == si or A[m].sum() < 2: continue
    print(f"  {nm:8s} {A[m].sum():7.1f} mm2  " + "  ".join(f"s={s}: {auc(rel[s], m, skin, A):.3f}" for s in rel)
          + f"   median relief s=1: {np.median(rel[1.0][m]):+.3f} vs skin {np.median(rel[1.0][skin]):+.3f} mm")
np.savez_compressed(sys.argv[4], keep=np.flatnonzero(keep), rel05=rel[0.5], rel1=rel[1.0], rel2=rel[2.0]) if len(sys.argv) > 4 else None
