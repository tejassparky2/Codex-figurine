"""e1_membrane.py IN.npz OUT.npz: remove the sculpted lash comb of both upper lids (coordinator, r3m).
Patch per eye = shelf blades + spikes + the lid strip above them (m0.patch); its border stays, every inside vertex is
moved to the membrane (uniform Laplace, same triangles).  Eyeball vertices are never in the moving set."""
import sys
import numpy as np
from scipy.sparse import coo_matrix, diags, identity
from scipy.sparse.linalg import spsolve
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, __file__.rsplit("e1_membrane.py", 1)[0])
import e0 as m0
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); C = V[F].mean(1)
U = np.asarray(m0.FR["up"], float); eyes = [np.asarray(m0.FR[f"eye_{k}_3d"], float) for k in ("l", "r")]
blade, which, em, _, _, A = m0.LS.shelf_faces(V, F, L, eyes, U)
thin = np.zeros(len(F), bool); thin[blade] = True; thinall = m0.thin_all(em, V, F, C, eyes) | thin
P = V.copy(); allmov = np.zeros(len(V), bool); allpatch = np.zeros(len(F), bool); eyev = np.zeros(len(V), bool)
for i, k in enumerate(("l", "r")):
    E = m0.Eye(k); eye = m0.eyeball(E, V, F, L, C, thinall); pt = m0.patch(E, V, F, L, C, blade[which == i], eye, thinall)
    # + every THIN face (inward ray leaves within 0.40 mm: a spike, never the lid crease) up to 1.1 mm round the designed lash, upper side
    xy, zz = E.xyz(C); cd = np.flatnonzero((np.abs(xy[:, 0]) < 7) & (np.abs(xy[:, 1]) < 4) & (zz > -1.5) & (zz < 3) & ~eye & ~pt)
    cd = cd[(E.t_lash.query(xy[cd])[0] < 1.1) & (E.t_up.query(xy[cd])[0] < E.t_lo.query(xy[cd])[0] + 0.05)]
    nn = np.cross(V[F[cd, 1]] - V[F[cd, 0]], V[F[cd, 2]] - V[F[cd, 0]]); nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]
    pr, di = em.cast(C[cd] - 0.003 * nn, -nn); spike = cd[np.where(pr >= 0, di, np.inf) < 0.40]; pt[spike] = True; nsp = len(spike)
    # one connected patch (shared edges): keep components that hold blade faces
    idx = np.flatnonzero(pt); loc = np.full(len(F), -1); loc[idx] = np.arange(len(idx)); Fp = F[idx]
    e = np.sort(np.concatenate([Fp[:, [0, 1]], Fp[:, [1, 2]], Fp[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(idx)), 3); key = e[:, 0] * (len(V) + 1) + e[:, 1]; o = np.argsort(key); ks = key[o]; same = ks[1:] == ks[:-1]
    nc, lab = connected_components(coo_matrix((np.ones(same.sum()), (fid[o][:-1][same], fid[o][1:][same])), shape=(len(idx),) * 2), directed=False)
    sp_ = np.zeros(len(F), bool); sp_[spike] = True
    keep = np.isin(lab, np.unique(lab[thin[idx] | sp_[idx]])); pt = np.zeros(len(F), bool); pt[idx[keep]] = True
    cnt = np.bincount(F.ravel(), minlength=len(V)); cb = np.bincount(F[pt].ravel(), minlength=len(V)); mov = (cb > 0) & (cb == cnt)
    ev = np.zeros(len(V), bool); ev[F[eye].ravel()] = True; assert not (mov & ev).any(); eyev |= ev
    Eg = np.concatenate([F[pt][:, [0, 1]], F[pt][:, [1, 2]], F[pt][:, [2, 0]]])
    W = coo_matrix((np.ones(2 * len(Eg)), (np.r_[Eg[:, 0], Eg[:, 1]], np.r_[Eg[:, 1], Eg[:, 0]])), shape=(len(V),) * 2).tocsr(); W.data[:] = 1
    W = diags(1.0 / np.maximum(np.asarray(W.sum(1)).ravel(), 1)) @ W
    mi = np.flatnonzero(mov); fx = np.flatnonzero(~mov); Wm = W[mi]; A_ = (identity(len(mi)) - Wm[:, mi]).tocsc(); B_ = Wm[:, fx] @ V[fx]
    P[mi] = np.stack([spsolve(A_, B_[:, j]) for j in range(3)], 1)
    n0 = np.cross(V[F[pt][:, 1]] - V[F[pt][:, 0]], V[F[pt][:, 2]] - V[F[pt][:, 0]]); n1 = np.cross(P[F[pt][:, 1]] - P[F[pt][:, 0]], P[F[pt][:, 2]] - P[F[pt][:, 0]])
    a0, a1 = 0.5 * np.linalg.norm(n0, axis=1), 0.5 * np.linalg.norm(n1, axis=1); back0 = ((n0 @ E.N) / np.maximum(2 * a0, 1e-12) < -0.2).sum(); back1 = ((n1 @ E.N) / np.maximum(2 * a1, 1e-12) < -0.2).sum()
    mv = np.linalg.norm(P[mi] - V[mi], axis=1)
    print(f"eye {k}: patch {pt.sum()} faces {a0.sum():.2f} -> {a1.sum():.2f} mm2, moving vertices {len(mi)}, move median {np.median(mv):.3f} max {mv.max():.3f} mm, "
          f"faces turned away from the front {back0} -> {back1}, zero-area {int((a0 < 1e-10).sum())} -> {int((a1 < 1e-10).sum())}, eyeball faces {eye.sum()}, extra spike faces {nsp}")
    allmov |= mov; allpatch |= pt
print("eyeball vertices moved:", int((np.linalg.norm(P - V, axis=1)[eyev] > 0).sum()))
z["v"] = P.astype(z["v"].dtype); np.savez(sys.argv[2], **z); np.save(sys.argv[2].replace(".npz", "_patch.npy"), allpatch)
