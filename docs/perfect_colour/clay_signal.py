"""experiment: which CLAY signal do the ACCEPTED face edges sit on?  Per mesh edge in the face zone compute several
signals; score = how much stronger the signal is on accepted colour-boundary edges than on ordinary edges
(AUC of boundary-vs-not, length weighted) and the share of boundary length above the signal's 90th / 95th percentile."""
import sys, json, numpy as np
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/qa"); sys.path.insert(0, ".")
from scipy import sparse
from scipy.sparse.linalg import cg
import clay_parts as CP
C, name, zone = sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3].split(",")]
P = CP.load_part(f"{C}/{name}.npz"); z = np.array(zone).reshape(3, 2)
E = P.edges(); fa, fb, ev = E["fa"], E["fb"], E["e"]
inz = ((P.cent >= z[:, 0]) & (P.cent <= z[:, 1])).all(1)
ke = inz[fa] & inz[fb]
el = np.linalg.norm(P.V[ev[:, 0]] - P.V[ev[:, 1]], axis=1)
dc = np.linalg.norm(P.cent[fa] - P.cent[fb], axis=1) + 1e-9
sig = {}
n = P.normal
sig["dihedral_raw"] = np.degrees(np.arccos(np.clip((n[fa] * n[fb]).sum(1), -1, 1)))
sig["dihedral_sm1"] = CP.edge_strength(P, 1, 1.0)[0]
sig["dihedral_sm1_concave1.5"] = CP.edge_strength(P, 1, 1.5)[0]
sig["dihedral_sm3"] = CP.edge_strength(P, 3, 1.0)[0]
# relief at several scales: vertex offset from a heat-smoothed copy of the surface, along the normal
nv = len(P.V)
i = np.r_[ev[:, 0], ev[:, 1]]; j = np.r_[ev[:, 1], ev[:, 0]]
w = np.r_[1 / np.maximum(el, 1e-6) ** 0, 1 / np.maximum(el, 1e-6) ** 0]          # uniform weights
Wm = sparse.coo_matrix((w, (i, j)), shape=(nv, nv)).tocsr()
deg = np.asarray(Wm.sum(1)).ravel()
Lap = sparse.diags(deg) - Wm
vn = np.zeros((nv, 3)); 
for k in range(3):
    np.add.at(vn, P.F[:, k], P.normal * P.area[:, None])
vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
h2 = float(np.median(el[ke])) ** 2
used = np.zeros(nv, bool); used[P.F[inz].ravel()] = True
for s_mm in (0.3, 0.6, 1.2):
    t = s_mm ** 2 / 2.0 / h2                         # heat time in units of (median edge)^2
    M = sparse.eye(nv) + t * Lap
    S = np.stack([cg(M, P.V[:, k], x0=P.V[:, k], maxiter=120, rtol=1e-4)[0] for k in range(3)], 1)
    rel = ((P.V - S) * vn).sum(1)
    rf = rel[P.F].mean(1)
    sig[f"relief_grad_{s_mm}"] = np.abs(rf[fa] - rf[fb]) / dc
    sig[f"relief_zero_{s_mm}"] = ((rf[fa] > 0) != (rf[fb] > 0)).astype(float) * (np.abs(rf[fa] - rf[fb]) / dc)
bnd = (P.L[fa] != P.L[fb]) & ke
names = json.load(open(f"{C}/{name}.json"))["names"]
print(f"{name}: zone edges {int(ke.sum())}, accepted boundary length {el[bnd].sum():.1f} mm, median edge {np.sqrt(h2):.3f} mm")
K = int(P.L.max()) + 1
pairs = {}
key = np.minimum(P.L[fa], P.L[fb]) * K + np.maximum(P.L[fa], P.L[fb])
for kk in np.unique(key[bnd]):
    if el[bnd & (key == kk)].sum() >= 5:
        pairs[f"{names[kk // K]}|{names[kk % K]}"] = bnd & (key == kk)
pairs = {"ALL": bnd, **pairs}
print("signal".ljust(26) + "".join(f"{p[:14]:>30s}" for p in pairs))
print(" " * 26 + "".join(f"{'len mm / >p90 / >p95 / >p98':>30s}" for p in pairs))
for sn, v in sig.items():
    q = np.quantile(v[ke], [0.90, 0.95, 0.98])
    row = sn.ljust(26)
    for p, m in pairs.items():
        L_ = el[m].sum()
        row += f"{L_:8.0f} {el[m & (v > q[0])].sum() / L_:6.2f} {el[m & (v > q[1])].sum() / L_:6.2f} {el[m & (v > q[2])].sum() / L_:6.2f}".rjust(30)
    print(row)
