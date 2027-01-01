"""cut.py MESH.npz OUTDIR : the family in three parts, every joint = ONE flat upright face with ramps to the visible seam, no hooks along the way in.
  father (older boy + father) | mother (+ the father's left hand) goes in from the front, 15 deg | small (+ the mother's left hand) goes in from the front right, 50 deg
Each joint is a height field along the way in on a .2 mm grid (4th argument: .1 = the seam line you can see steps by .1 mm only): behind the seam where the back person's surface is the broad one (chest), in front of it where the front person's is (back), flat everywhere else.
Room: GAP along the way in, SIDE to the sides; the outer skin is never touched, so nothing changes from outside."""
import sys, json, time, numpy as np; from pathlib import Path; sys.path[:0] = ['projects/family_four_bust/parts', 'scripts']
import rays, manifold3d as M; from who import person, edges; from scipy import ndimage as ndi; from scipy.spatial import cKDTree
H, GAP, SIDE, K = float(sys.argv[4]) if len(sys.argv) > 4 else .2, .18, .15, 1.4; CELLS = int(round(1 / H)) | 1; ANG2, SL, FLOOR = (float(sys.argv[3]) if len(sys.argv) > 3 else 36), .45, 1.
N = 'skin black white green blue purple gold silver red'.split()
def loops(e, n):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    u, r = np.unique(e, return_inverse=True); r = r.reshape(-1, 2); return connected_components(coo_matrix((np.ones(len(r)), (r[:, 0], r[:, 1])), shape=(len(u),) * 2), directed=False)[1][r[:, 0]]
def joint(v, f, front, back, ang, name, rep, p):
    x = np.radians(ang); d = np.array([-np.sin(x), np.cos(x), 0]); g = np.where(front, 1, np.where(back, 0, 2)).astype(np.int8)
    t, w, sg, n, u0, w0, R = rays.cross(v, f, g, d, h=H, pad=3.); m = t.shape[2] // 2; E, X, we, wx = t[:, :, 0::2][:, :, :m], t[:, :, 1::2][:, :, :m], w[:, :, 0::2][:, :, :m], w[:, :, 1::2][:, :, :m]; ok = np.isfinite(X)
    BB, AA, BA = [ok & (we == i) & (wx == j) for i, j in ((1, 1), (0, 0), (1, 0))]; lo = np.where(BB, X, -np.inf).max(2); hi = np.where(AA, E, np.inf).min(2); en = np.where(BA, E, -np.inf).max(2); ex = np.where(BA, X, np.inf).min(2); D = BA.any(2)
    # seam points: +1 = the face must lie behind them, -1 = in front of them
    A, B, e = edges(f, len(v)); s = (front[A] & back[B]) | (front[B] & back[A]); A, B, e = A[s], B[s], e[s]; sw = back[A]; A, B = np.where(sw, B, A), np.where(sw, A, B); nn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-20)
    q = v[e].mean(1) @ R.T; sd = -(nn[B] @ d) - nn[A] @ d; ln = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1)
    own = []; lp = np.full(len(e), -1); k0 = 0; pa, pb = p[A], p[B]
    for i in np.unique(pa * 10 + pb):
        k = np.flatnonzero(pa * 10 + pb == i); lp[k] = loops(e[k], len(v)) + k0; k0 = lp.max() + 1
    for i in range(k0):
        k = lp == i
        if k.sum() < 12: continue
        x3 = q[k]; c0 = np.average(x3, axis=0, weights=ln[k]); _, _, vt = np.linalg.svd((x3 - c0) * np.sqrt(ln[k])[:, None], full_matrices=False); nr = vt[2]
        if ln[k].sum() > 10 and np.abs((x3 - c0) @ nr).max() < 1.5 and abs(nr[2]) > .3 and ln[k].sum() < 90: own.append((x3, c0, nr, k)); print('   own plane:', ln[k].sum().round(), 'mm loop at', (c0 @ R).round(1), 'normal', (nr @ R).round(2))
    use = ~np.any([o_[3] for o_ in own], 0) if own else np.ones(len(e), bool); q, sd, ln = q[use], sd[use], ln[use]
    # the side is decided by the seam round each point (2 mm), not by one triangle
    T = cKDTree(q); sd = np.array([np.average(sd[i], weights=ln[i]) for i in T.query_ball_point(q, 2.)]); nx, ny = D.shape; U, W = np.meshgrid(u0 + H * np.arange(nx), w0 + H * np.arange(ny), indexing='ij'); L_, U_ = np.full(D.shape, -np.inf), np.full(D.shape, np.inf); c = np.argwhere(D); P = np.c_[U[D], W[D]]
    for side in (1, -1):
        i = (sd > 0) == (side > 0)
        if not i.any(): continue
        tr = cKDTree(q[i, :2]); dist, j = tr.query(P, k=min(60, i.sum()), workers=-1); val = q[i, 2][j]
        if side > 0: L_[D] = (val - K * dist).max(1)
        else: U_[D] = (val + K * dist).min(1)
    L_ = np.maximum(L_, en + .6); U_ = np.minimum(U_, ex - .6); mid = (L_ + U_) / 2; bad = D & (L_ > U_); L2, U2 = np.where(bad, mid, L_), np.where(bad, mid, U_); best = (-1,)
    for a in np.arange(-SL, SL + .01, .05):
        r = a * U[D]; lo1, hi1 = L2[D] - r, U2[D] - r; lo1 = np.clip(lo1, -200, 200); hi1 = np.clip(hi1, -200, 200); b = np.arange(-60, 60, .25); ins = np.searchsorted(np.sort(lo1), b, 'right') - np.searchsorted(np.sort(hi1), b, 'left'); k = ins.argmax()
        if ins[k] > best[0]: best = (int(ins[k]), a, b[k])
    _, a, b = best; S = np.clip(a * U + b, L2, U2); flat = D & (np.abs(S - a * U - b) < 1e-6); rep[name] = dict(way_in=d.round(3).tolist(), joint_mm2=round(D.sum() * H * H), flat_mm2=round(flat.sum() * H * H * np.hypot(1, a)), slope=round(float(a), 2), narrow_mm2=round(bad.sum() * H * H, 1)); print(name, rep[name], flush=True)
    from matplotlib.path import Path as MP; from scipy.spatial import ConvexHull
    for x3, c0, nr, _ in own:
        hu = x3[ConvexHull(x3[:, :2]).vertices, :2]; ins = MP(hu).contains_points(np.c_[U.ravel(), W.ravel()], radius=.3).reshape(D.shape) & D; pl = c0[2] - ((U - c0[0]) * nr[0] + (W - c0[1]) * nr[1]) / nr[2]; S = np.where(ins, np.clip(pl, np.minimum(en, ex), np.maximum(en, ex)), S); flat |= ins; L2, U2 = np.where(ins, S - .02, L2), np.where(ins, S + .02, U2); a_own = S.copy() if x3 is own[0][0] else a_own; a_own = np.where(ins, S, a_own)
    near = ndi.distance_transform_edt(~D, return_indices=True)[1]; O = S[near[0], near[1]]; lo_, hi_ = np.where(np.isfinite(lo), lo, -1e3), np.where(np.isfinite(hi), hi, 1e3); ld, he = ndi.maximum_filter(np.where(D, -1e3, lo_), CELLS), ndi.minimum_filter(np.where(D, 1e3, hi_), CELLS); room = he - ld; mg = np.clip(room / 2, 0, .6); O = np.where(room > 0, np.clip(O, ld + mg, he - mg), np.clip((lo_ + hi_) / 2, -500, 500)); O = np.where((room <= 0) & ((lo_ < -900) | (hi_ > 900)), np.where(lo_ < -900, hi_ - .3, lo_ + .3), O); S = np.where(D, S, O); S = np.where(D, np.clip(ndi.gaussian_filter(S, .16 / H), L2, U2), S); S = np.where(flat, np.where(np.isfinite(a_own) & (np.abs(a_own - a * U - b) > 1e-6), a_own, a * U + b) if own else a * U + b, S)
    r = int(np.ceil(SIDE / H)); fp = np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) * H <= SIDE + .06; pl = a * U; g_ = GAP / 2 * np.hypot(1, a); Fr = ndi.grey_erosion(S - pl, footprint=fp) + pl - g_; Bk = ndi.grey_dilation(S - pl, footprint=fp) + pl + g_      # room to the sides only at the walls, not on the flat face
    free = ndi.minimum_filter(np.where(D, 1e3, hi_), footprint=fp) - .03      # where skin lies beside skin: the moving part stays clear of the other one even .1-.2 mm off its way
    Fr = np.where(D, np.minimum(Fr, np.maximum(free, en + .3)), np.minimum(S, free)); Bk = np.where(D, Bk, S)
    return (U, W, Fr, Bk, R, D, S)
def slab(U, W, Z, R, behind):
    """closed solid in front of (or behind) the height field"""
    nx, ny = Z.shape; far = 150. if behind else -150.; i = np.arange(nx * ny).reshape(nx, ny); a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel(); top = np.r_[np.c_[a, b, c], np.c_[a, c, d]]; n = nx * ny
    ring = np.r_[i[:, 0], i[-1, 1:], i[-2::-1, -1], i[0, -2:0:-1]]; r2 = np.roll(ring, -1); V = np.r_[np.c_[U.ravel(), W.ravel(), Z.ravel()], np.c_[U.ravel()[ring], W.ravel()[ring], np.full(len(ring), far)], [[U.mean(), W.mean(), far]]]; k = n + np.arange(len(ring)); k2 = np.roll(k, -1); cen = np.full(len(ring), len(V) - 1)
    F = np.r_[top, np.c_[ring, k, r2], np.c_[r2, k, k2], np.c_[k, cen, k2]]; 
    if behind: F = F[:, ::-1]
    X = V @ R; X[:, 2] -= FLOOR; vol = np.einsum('ij,ij->i', X[F[:, 0]], np.cross(X[F[:, 1]], X[F[:, 2]])).sum(); F = F if vol > 0 else F[:, ::-1]; return X, F
def man(v, f, i): m = M.Mesh(vert_properties=np.ascontiguousarray(v, np.float32), tri_verts=np.ascontiguousarray(f, np.uint32), run_index=np.array([0, 3 * len(f)], np.uint32), run_original_id=np.array([i], np.uint32), face_id=np.arange(len(f), dtype=np.uint32)); o = M.Manifold(m); assert o.status() == M.Error.NoError, o.status(); return o
if __name__ == '__main__':
    t0 = time.time(); z = np.load(sys.argv[1]); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); v, f, l = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int); p = person(v, f, l)[0]; rep = {}
    j1 = joint(v, f, p >= 2, p < 2, 12, 'mother > father', rep, p); j2 = joint(v, f, np.isin(p, [3, 6]), ~np.isin(p, [3, 6]), ANG2, 'small > mother', rep, p); print(f'{time.time() - t0:.0f} s', flush=True)
    np.savez_compressed(out / 'joints.npz', D1=j1[5], S1=j1[6], D2=j2[5], S2=j2[6]); ids = M.Manifold.reserve_ids(1); m = man(v, f, ids).trim_by_plane((0, 0, 1), FLOOR).translate((0, 0, -FLOOR)); S1f, S1b, S2f, S2b = [man(*slab(j[0], j[1], j[2 + k], j[4], k == 1), M.Manifold.reserve_ids(1)) for j in (j1, j2) for k in (0, 1)]; print(f'solids {time.time() - t0:.0f} s', flush=True)
    fr = m ^ S1f; ZT = 53. - FLOOR; top = fr.trim_by_plane((0, 0, 1), ZT); low = fr.trim_by_plane((0, 0, -1), -ZT); tp = [(b, b.to_mesh()) for b in top.decompose()]; ts = [b for b, g in tp if np.asarray(g.vert_properties)[:, 0].mean() > 57]; tm = [b for b, g in tp if np.asarray(g.vert_properties)[:, 0].mean() <= 57]; print('above the joint:', [round(b.volume()) for b in ts], [round(b.volume()) for b in tm])
    R = {'father': m ^ S1b, 'mother': M.Manifold.batch_boolean([low ^ S2b] + tm, M.OpType.Add), 'small': M.Manifold.batch_boolean([low ^ S2f] + ts, M.OpType.Add)}; C = v[f].mean(1)
    for k, o in R.items():
        q = sorted(o.decompose(), key=lambda a: -a.volume()); rep[k] = dict(cm3=round(q[0].volume() / 1000, 1), loose_bits=[round(a.volume(), 3) for a in q[1:]][:8]); g = q[0].to_mesh(); V, F = np.asarray(g.vert_properties)[:, :3].astype(float), np.asarray(g.tri_verts).astype(np.int64); src = np.full(len(F), -1); ri = np.asarray(g.run_index) // 3; ro = np.asarray(g.run_original_id); fi = np.asarray(g.face_id)
        for a, b, i in zip(ri[:-1], ri[1:], ro):
            if i == ids: src[a:b] = fi[a:b]
        L = np.where(src >= 0, l[np.maximum(src, 0)], -1); cap = src < 0; cc = V[F].mean(1); main = (src >= 0) & np.isin(L, [0, 1, 3, 4, 5]); s = np.flatnonzero(main)[::3]; dd, jj = cKDTree(cc[s]).query(cc[cap], workers=-1); body = {'father': 4, 'mother': 5, 'small': 3}[k]; hand = {'father': None, 'mother': (48.4, 11.1, 67.7), 'small': (84.4, 4.6, 21.4)}[k]; nl = np.where(dd < 1.3, L[s[jj]], body); nl = np.where(np.linalg.norm(cc[cap] - hand, axis=1) < 6.5, 0, nl) if hand else nl;  fl = cc[cap][:, 2] < 1e-4; nl[fl] = L[s[jj]][fl]; L[cap] = nl; own = {'father': [0, 1, 2, 3, 4, 7], 'mother': [0, 1, 2, 5, 6, 8], 'small': [0, 1, 2, 3]}[k]; bad = ~np.isin(L, own) | ((k == 'father') & (L == 1) & (cc[:, 2] < 79) & (cc[:, 0] > -12)); rep[k]['foreign_mm2'] = round(float(np.linalg.norm(np.cross(V[F[bad][:, 1]] - V[F[bad][:, 0]], V[F[bad][:, 2]] - V[F[bad][:, 0]]), axis=1).sum() / 2), 2); L[bad] = body
        np.savez(out / f'{k}.npz', v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.int16), cap=cap); rep[k].update(triangles=len(F), cap=int(cap.sum()), z0=round(float(V[:, 2].min()), 3)); print(k, rep[k], f'{time.time() - t0:.0f} s', flush=True)
    json.dump(rep, open(out / 'cut.json', 'w'), indent=1)
