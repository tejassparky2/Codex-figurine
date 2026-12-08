"""r1d G12: the final sweep (edges/sweep_final_groom #0 #2 #3) showed his kurta COLLAR at the back of the neck painted
gold (g3_mala's relief zone + thin-cloth opening reached the smooth collar band above the bead strand; r1c had it white,
the art's collar is white).  Faces that are gold now, were WHITE in r1c (r1c face containing the centroid) and lie
above ZMIN (working z) go back to white, except bead relief (relief from the umbrella-smoothed surface > T).
--dry prints the areas per region only.  usage: g12_collar.py in.npz in_prot.npy r1c_final.npz out.npz [--dry]"""
import sys, os, json
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1d  # noqa
ZMIN = float(os.environ.get("ZMIN", 168.0)); T = float(os.environ.get("T", 0.06))
z = r1d.load(sys.argv[1], "groom"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
prot = np.load(sys.argv[2]).astype(bool)
r = r1d.load(sys.argv[3], "groom"); RV = r["V"]; RF = r["f"].astype(np.int64); RL = r["l"].astype(np.int64)
C = V[F].mean(1); A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
cand = np.flatnonzero((L == 3) & (C[:, 2] > ZMIN) & (C[:, 2] < 180))
RC = RV[RF].mean(1); rs = np.flatnonzero((RC[:, 2] > ZMIN - 1) & (RC[:, 2] < 181))
dd, jj = cKDTree(RC[rs]).query(C[cand], k=6)
lab = RL[rs[jj[:, 0]]].copy(); best = np.full(len(cand), np.inf)
P = C[cand]
for k in range(6):
    t = rs[jj[:, k]]; A0, B0, C0 = RV[RF[t, 0]], RV[RF[t, 1]], RV[RF[t, 2]]
    n = np.cross(B0 - A0, C0 - A0); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    dist = np.abs(((P - A0) * n).sum(1)); Pp = P - ((P - A0) * n).sum(1)[:, None] * n
    v0, v1, v2 = B0 - A0, C0 - A0, Pp - A0
    d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
    den = np.maximum(d00 * d11 - d01 * d01, 1e-18); vv = (d11 * d20 - d01 * d21) / den; ww = (d00 * d21 - d01 * d20) / den
    inside = np.minimum(np.minimum(1 - vv - ww, vv), ww) > -1e-4
    sc = np.where(inside, dist, np.inf); b = sc < best; best[b] = sc[b]; lab[b] = RL[t[b]]
was_white = lab == 2
# relief: vertex-umbrella smoothing (40 it) in a box around the candidates
box = np.all((C > P.min(0) - 3) & (C < P.max(0) + 3), 1); fi = np.flatnonzero(box)
sub = F[fi]; vid, inv = np.unique(sub, return_inverse=True); Fl = inv.reshape(-1, 3); Q = V[vid]
ii = np.r_[Fl[:, 0], Fl[:, 1], Fl[:, 2]]; jj2 = np.r_[Fl[:, 1], Fl[:, 2], Fl[:, 0]]
W = coo_matrix((np.ones(len(ii)), (ii, jj2)), shape=(len(Q),) * 2).tocsr(); W = W + W.T; W.data[:] = 1
deg = np.maximum(np.asarray(W.sum(1)).ravel(), 1)
nf = np.cross(Q[Fl[:, 1]] - Q[Fl[:, 0]], Q[Fl[:, 2]] - Q[Fl[:, 0]]); vn = np.zeros_like(Q)
for k in range(3):
    np.add.at(vn, Fl[:, k], nf)
vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
S = Q.copy()
for _ in range(40):
    S = 0.5 * S + 0.5 * (W @ S) / deg[:, None]
rel_v = ((Q - S) * vn).sum(1); rel_f = np.zeros(len(F)); rel_f[fi] = rel_v[Fl].mean(1)
bead = rel_f[cand] > T
# keep gold within D mm of r1c's gold (the bead strand: fills r1c's gaps between strand pieces); the collar band
# farther from it goes back to white
D = float(os.environ.get('D', 0.0))
if D > 0:
    rg = rs[RL[rs] == 3]
    dg, _ = cKDTree(RC[rg]).query(P, distance_upper_bound=D)
    bead = bead | np.isfinite(dg)
m = cand[was_white & ~bead]
info = {"cand_gold_mm2": round(float(A[cand].sum()), 2), "r1c_white_mm2": round(float(A[cand[was_white]].sum()), 2),
        "to_white_mm2": round(float(A[m].sum()), 2), "kept_bead_relief_mm2": round(float(A[cand[was_white & bead]].sum()), 2),
        "to_white_y_range": [round(float(C[m, 1].min()), 2), round(float(C[m, 1].max()), 2)] if len(m) else None,
        "to_white_z_range": [round(float(C[m, 2].min()), 2), round(float(C[m, 2].max()), 2)] if len(m) else None}
print(json.dumps(info))
if "--dry" in sys.argv:
    Ld = L.copy(); Ld[m] = 8; z["l"] = Ld.astype(np.int16); r1d.save(sys.argv[4], z, "groom"); sys.exit(0)
L[m] = 2; prot[m] = False
z["l"] = L.astype(np.int16); r1d.save(sys.argv[4], z, "groom"); np.save(sys.argv[4].replace(".npz", "_prot.npy"), prot)
json.dump(info, open(sys.argv[4] + ".json", "w"))
