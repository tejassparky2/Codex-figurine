"""apart.py IN.npz OUT.npz : the father's left hand only TOUCHES the small boy's hair (44 mm loop, flat within 1.1 mm).  Open the skin exactly along that fold, close both sides with the same flat lid, and draw them .2 mm apart.
Nothing else moves, so the joint has no saw-tooth (a height-field cut runs almost along this face)."""
import sys, numpy as np, manifold3d as M; sys.path.insert(0, 'projects/family_four_bust/parts'); from who import person, edges; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from scipy.spatial import cKDTree
z = dict(np.load(sys.argv[1])); v, f, l = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int); p = person(v, f, l)[0]; side = np.isin(p, [3, 6])           # True = small boy
c = v[f].mean(1); near = np.linalg.norm(c - (55.7, -6.9, 67.6), axis=1) < 14; A, B, E = edges(f, len(v)); s = (side[A] != side[B]) & near[A] & near[B]; E = E[s]; u, r = np.unique(E, return_inverse=True); r = r.reshape(-1, 2)
deg = np.bincount(r.ravel()); print('seam edges', len(E), 'corners met more than twice', (deg != 2).sum()); comp = connected_components(coo_matrix((np.ones(len(r)), (r[:, 0], r[:, 1])), shape=(len(u),) * 2), directed=False)[1]; print('loops', np.bincount(comp[r[:, 0]]))
# directed seam edges as the small-boy triangles run them
T = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); tt = np.tile(np.arange(len(f)), 3); key = set(map(tuple, E)); m = near[tt] & side[tt]; De = T[m]; k = np.array([tuple(sorted(e)) in key for e in De.tolist()]); De = De[k]; nxt = {a: b for a, b in De.tolist()}; assert len(nxt) == len(De) == len(E), (len(nxt), len(De), len(E))
loops = []; left = set(nxt)
while left:
    a = left.pop(); L = [a]; b = nxt[a]
    while b != a: L.append(b); left.discard(b); b = nxt[b]
    loops.append(np.array(L))
print('closed loops', [len(q) for q in loops]); n0 = len(v); uniq = np.unique(np.concatenate(loops)); new = np.full(n0, -1); new[uniq] = n0 + np.arange(len(uniq)); V = np.r_[v, v[uniq]]; F = f.copy()
# small-boy triangles near the seam take the new corners (whole fans: every triangle of side True that uses a seam corner)
w = side & np.isin(f, uniq).any(1); F[w] = np.where(new[f[w]] >= 0, new[f[w]], f[w]); add, lab = [], []; X = v[uniq]; c0 = X.mean(0); nr = np.linalg.svd(X - c0, full_matrices=False)[2][2]; nr = nr if nr[0] > 0 else -nr; e1 = np.cross(nr, [0, 0, 1.]); e1 /= np.linalg.norm(e1); e2 = np.cross(nr, e1); print('normal', nr.round(3))
for L in loops:
    q = np.c_[v[L] @ e1, v[L] @ e2]; area = 0.5 * np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]); Q = L if area > 0 else L[::-1]; t = np.asarray(M.triangulate([np.c_[v[Q] @ e1, v[Q] @ e2]])); t = Q[t]; print('lid', round(abs(area), 1), 'mm2', len(t), 'triangles')
    # the lid must run every seam edge against the triangles it closes
    d = {(a, b) for a, b in zip(L, np.roll(L, -1))}; same = sum((a, b) in d for a, b in np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]).tolist()); ts = t[:, ::-1] if same > len(L) // 2 else t
    add += [new[ts], ts[:, ::-1]]; lab += [np.full(len(ts), 1), np.full(len(ts), 0)]
F = np.r_[F, *add]; L2 = np.r_[l, *lab]; G = .11
for ids, sg in ((n0 + np.arange(len(uniq)), 1), (uniq, -1)):           # draw both sides apart, fading out over 1 mm
    own = np.unique(F[(np.r_[side, *[np.full(len(x), i % 2 == 0) for i, x in enumerate(add)]]) == (sg > 0)]); own = own[np.linalg.norm(V[own] - c0, axis=1) < 16]; dd = cKDTree(V[ids]).query(V[own])[0]; V[own] += sg * G * nr * np.clip(1 - dd / 1., 0, 1)[:, None]
o = M.Manifold(M.Mesh(vert_properties=np.ascontiguousarray(V, np.float32), tri_verts=np.ascontiguousarray(F, np.uint32))); print('closed:', o.status(), 'bodies', len(o.decompose()), 'cm3', round(o.volume() / 1000, 2)); np.savez(sys.argv[2], v=V.astype(np.float32), f=F.astype(np.int32), l=L2.astype(np.int16))
