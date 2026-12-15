"""tseg2 1c: smooth the owner outline (pot | saint | cobra).  The owners were copied onto whole raw triangles, so the outline followed triangle edges
(saw-tooth up to 0.8 mm at the hips).  Owner indicators are diffused on the mesh (ITS steps, band only) and the triangles are cut along the 50 % line;
pieces that change owner take the nearest colour of the new owner.  Geometry unchanged.  st_raw.npz -> st.npz, t1c.json"""
from jlib import *
import json, shutil
from scipy import sparse
ITS = int(sys.argv[1]) if len(sys.argv) > 1 else 8
if not os.path.exists("st_raw.npz"): shutil.copy("st.npz", "st_raw.npz")
z = np.load("st_raw.npz"); V = z["V"].astype(float); F = z["F"].astype(np.int64); L = z["L"].astype(np.int64); own = z["own"].astype(np.int64); d0 = z["d"]; A = meshops.face_areas(V, F); nV = len(V); rep = {}
old = np.r_[rim_points(V, F, own, [0], [1, 2], 0.05), rim_points(V, F, own, [1], [2], 0.05)]
U = np.zeros((nV, 3)); W = np.zeros(nV)
for j in range(3): np.add.at(W, F[:, j], A); [np.add.at(U[:, k], F[:, j], A * (own == k)) for k in range(3)]
U /= np.maximum(W, 1e-12)[:, None]; e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; ln = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1); S = sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (nV, nV)).tocsr(); S = S + S.T; S = sparse.diags(1 / np.maximum(np.asarray(S.sum(1)).ravel(), 1)) @ S
print("edge length near the outline p50", round(float(np.median(ln[cKDTree(old).query(V[e[:, 0]], distance_upper_bound=0.5)[0] < 0.5])), 3))
for _ in range(ITS): U = 0.4 * U + 0.6 * (S @ U)
def split(V, F, P, s, attrs):
    """cut triangles along s = 0; attrs per face copied"""
    s = np.where(np.abs(s) < 1e-9, 1e-9, s); pos = s > 0; k = pos[F].sum(1); mx = (k == 1) | (k == 2); G = F[mx]; odd = np.where(k[mx][:, None] == 1, pos[G], ~pos[G]).argmax(1); r = np.arange(len(G)); a, b, c = G[r, odd], G[r, (odd + 1) % 3], G[r, (odd + 2) % 3]
    E = np.sort(np.r_[np.c_[a, b], np.c_[a, c]], 1); uq, inv = np.unique(E[:, 0] * len(V) + E[:, 1], return_inverse=True); p, q = uq // len(V), uq % len(V); t = np.clip(s[p] / (s[p] - s[q]), 0.03, 0.97)[:, None]; nV_ = len(V); Vn = np.r_[V, V[p] * (1 - t) + V[q] * t]; Pn = np.r_[P, P[p] * (1 - t) + P[q] * t]; inv = inv.ravel() + nV_; ab, ac = inv[:len(G)], inv[len(G):]
    Fn = np.r_[F[~mx], np.c_[a, ab, ac], np.c_[ab, b, c], np.c_[ab, c, ac]]; side = np.r_[pos[F[~mx][:, 0]], pos[a], ~pos[a], ~pos[a]]; i = np.flatnonzero(mx); par = np.r_[np.flatnonzero(~mx), i, i, i]; return Vn, Fn, Pn, side, [x[par] for x in attrs]
# only near the outline: far vertices keep their own label exactly
V1, F1, P1, s0, (L1, o1, d1) = split(V, F, U, U[:, 0] - np.maximum(U[:, 1], U[:, 2]), [L, own, d0])
V2, F2, P2, s1, (L2, o2, d2, p0) = split(V1, F1, P1, P1[:, 1] - P1[:, 2], [L1, o1, d1, s0]); new = np.where(p0, 0, np.where(s1, 1, 2)); c = V2[F2].mean(1); a2 = meshops.face_areas(V2, F2)
ch = new != o2; rep["changed_owner_mm2"] = round(float(a2[ch].sum()), 2); L3 = L2.copy()
for k in range(3):
    m = ch & (new == k)
    if m.any(): src = ~ch & (new == k) & (a2 > 1e-6); L3[m] = L2[src][cKDTree(c[src]).query(c[m])[1]]
rim2 = np.r_[rim_points(V2, F2, new, [0], [1, 2], 0.05), rim_points(V2, F2, new, [1], [2], 0.05)]; dd = cKDTree(old).query(rim2)[0]; rep["outline_moved_p50_p95_max"] = np.round(np.percentile(dd, [50, 95, 100]), 3).tolist(); rep["outline_mm old/new"] = [round(len(old) * 0.05), round(len(rim2) * 0.05)]
M = mk(V2, F2); rep["closed"] = [str(M.status()), round(M.volume(), 1), len(F), len(F2)]; np.savez("st.npz", V=V2, F=F2.astype(np.int32), L=L3.astype(np.int8), own=new.astype(np.int8), d=d2); print(json.dumps(rep)); json.dump(rep, open("t1c.json", "w"), indent=1)
