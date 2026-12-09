"""r1i shared code: the family-of-3 (Gemini, Codex-figurine "neon works/family-00025-v7") brow method, copied AS IS.

SOURCE (credit): C:/Users/tejas/Documents/Codex-figurine/neon works/family-00025-v7/
  - 05_build_v10_polish.py  step 3 (lines ~195-270): seed = each brow's own black component, 0.35 mm perimeter wrap +
    upward top shelf within 0.68 mm (n_up > 0.45), keep-off 0.95 mm from other black, BFS only from the seed, then 3
    passes "skin with >= 2 brow neighbours -> black".
  - 06_build_v11_macro_hairlines.py  build_avg_mat, exact_contour_split_binary, smooth_binary_contour (14 passes
    g = 0.45 g + 0.55 A g inside a 1.35 mm halo, halo > 0.80 mm from other black, exact zero-contour split).
Changes for these meshes only (no method change):
  - world z ("n_z", "c[:,2]") -> the face-frame up ev; world y (depth, -y = front) -> -h of the face frame;
  - the split functions also return `parent` (output face -> input face) so cap / src / eye + frame masks are carried;
  - the masks that never change (designed eyes +0.4 mm, glasses frame, cap) are never candidates and never in the halo;
  - face adjacency from numpy edges (trimesh.face_adjacency in the source)."""
import sys
from collections import deque
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

I = Path(__file__).resolve().parent
sys.path.insert(0, str(I.parent / "color_r1h"))
import h_common as hc  # noqa: E402
from h_common import r6  # noqa: E402

WORK = I / "work"
SKIN, BLACK = 0, 1


def face_adj(F):
    """(ei, ej) pairs of faces sharing an edge (manifold mesh)."""
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]).astype(np.int64)
    e.sort(1)
    fid = np.tile(np.arange(len(F)), 3)
    key = e[:, 0] * (int(F.max()) + 1) + e[:, 1]
    o = np.argsort(key, kind="stable"); k = key[o]
    same = np.flatnonzero(k[1:] == k[:-1])
    return fid[o[same]], fid[o[same + 1]]


def adj_lists(n, ei, ej):
    adj = [[] for _ in range(n)]
    for u, v in zip(ei.tolist(), ej.tolist()):
        adj[u].append(v); adj[v].append(u)
    return adj


def label_cc(L, ei, ej):
    same0 = L[ei] == L[ej]
    return connected_components(coo_matrix((np.ones(same0.sum(), 'u1'), (ei[same0], ej[same0])), shape=(len(L), len(L))), directed=False)


def brow_component_ids(c, L, cc0, targets):
    blk = np.flatnonzero(L == BLACK)
    return [int(cc0[blk[np.argmin(np.linalg.norm(c[blk] - t, axis=1))]]) for t in targets]


# ---------------------------------------------------------------- 05 step 3, as is (frame axes swapped in)
def step3_wrap(V, F, L, who, targets, fixed, frame, log=print):
    """returns new L and info. fixed: faces that may never change (eyes +0.4, frame, cap). frame: the glasses frame is
    one mesh with the face here (in the source it was a separate black piece): it counts as its own label for the
    brow components, and as other black for the keep-off."""
    o, eu, ev, en, _ = hc.frame(who)
    c = V[F].mean(1); n, a = r6.normals(V, F)
    q = c - o; X, Z, Yd = q @ eu, q @ ev, -(q @ en)          # x, z (up), y (depth, -y = front) as in the source
    nZ, nY = n @ ev, -(n @ en)
    ei, ej = face_adj(F)
    adj = adj_lists(len(F), ei, ej)
    Lc = np.where(frame, 9, L)
    _, cc0 = label_cc(Lc, ei, ej)
    brow_comp_ids = brow_component_ids(c, Lc, cc0, targets)
    other_blk = (L == BLACK) & (~np.isin(cc0, brow_comp_ids))
    other_blk_tree = cKDTree(c[other_blk])
    L = L.copy(); info = {}
    for k, (tgt, cid) in enumerate(zip(targets, brow_comp_ids)):
        seed_mask = (cc0 == cid)
        seed_idx = np.flatnonzero(seed_mask)
        xmin, xmax = X[seed_idx].min(), X[seed_idx].max()
        ymin, ymax = Yd[seed_idx].min(), Yd[seed_idx].max()
        zmin, zmax = Z[seed_idx].min(), Z[seed_idx].max()
        fh_ref = ((L == SKIN) & (X > xmin - 1.5) & (X < xmax + 1.5) & (Z > zmax + 1.6) & (Z < zmax + 5.5)
                  & (Yd > ymin - 2.5) & (Yd < ymax + 2.5) & (nY < -0.5))
        n_fh = n[fh_ref].mean(0) if fh_ref.any() else np.zeros(3)
        n_fh = n_fh / max(np.linalg.norm(n_fh), 1e-12)
        bbox = ((X > xmin - 1.2) & (X < xmax + 1.2) & (Yd > ymin - 1.0) & (Yd < ymax + 1.2)
                & (Z > zmin - 0.8) & (Z < zmax + 1.2))
        cand_idx = np.flatnonzero(bbox & (L == SKIN) & ~fixed)
        d_seed, _ = cKDTree(c[seed_idx]).query(c[cand_idx])
        d_other, _ = other_blk_tree.query(c[cand_idx])
        nz_c = nZ[cand_idx]
        is_brow_bevel = np.zeros(len(F), bool)
        ok_cand = (d_other > 0.95) & ((d_seed < 0.35) | ((d_seed < 0.68) & (nz_c > 0.45)))
        is_brow_bevel[cand_idx[ok_cand]] = True
        vis_b = np.zeros(len(F), bool); vis_b[seed_idx] = True
        qb = deque(seed_idx.tolist()); added = []
        while qb:
            u = qb.popleft()
            for v in adj[u]:
                if not vis_b[v] and is_brow_bevel[v]:
                    vis_b[v] = True; qb.append(v); added.append(v)
        L[added] = BLACK
        n_wrap = len(added)
        brow_now = vis_b.copy()
        for _ in range(3):
            flip = [fi for fi in cand_idx if not brow_now[fi] and L[fi] == SKIN and sum(1 for v in adj[fi] if brow_now[v]) >= 2]
            if not flip:
                break
            for fi in flip:
                L[fi] = BLACK; brow_now[fi] = True; added.append(fi)
        info[k] = dict(seed_faces=int(len(seed_idx)), seed_mm2=round(float(a[seed_idx].sum()), 3),
                       wrap_faces=n_wrap, close_faces=len(added) - n_wrap, added_mm2=round(float(a[added].sum()), 3),
                       n_fh=np.round(n_fh, 2).tolist(), cand=int(len(cand_idx)), ok=int(ok_cand.sum()))
        log(f"   {who} brow {k}: n_fh={np.round(n_fh, 2)} -> +{len(added)} faces ({info[k]['added_mm2']} mm2) black")
    return L, info


# ---------------------------------------------------------------- 06, as is (+ parent)
def build_avg_mat(n_v, F_in):
    e = np.vstack([F_in[:, [0, 1]], F_in[:, [1, 2]], F_in[:, [2, 0]]])
    r = np.r_[e[:, 0], e[:, 1]]; c_ = np.r_[e[:, 1], e[:, 0]]
    A = coo_matrix((np.ones(len(r), 'f8'), (r, c_)), shape=(n_v, n_v)).tocsr()
    deg = np.maximum(np.array(A.sum(1)).ravel(), 1.0)
    return A.multiply(1.0 / deg[:, None]).tocsr()


def exact_contour_split_binary(V_in, F_in, L_in, zone_mask, f_vals, lbl_pos=1, lbl_neg=0):
    """Exact watertight conforming zero-contour triangle split along f(v) = 0 inside zone_mask. (+ parent)"""
    n_v = len(V_in)
    fv = f_vals[F_in]
    straddle = zone_mask & (fv > 0.0).any(axis=1) & (fv < 0.0).any(axis=1)
    if not straddle.any():
        L_out = L_in.copy()
        fc = f_vals[F_in[zone_mask]].mean(axis=1)
        L_out[zone_mask] = np.where(fc >= 0.0, lbl_pos, lbl_neg)
        return V_in, F_in, L_out, np.arange(len(F_in))
    sf = F_in[straddle]
    e_all = np.vstack([sf[:, [0, 1]], sf[:, [1, 2]], sf[:, [2, 0]]])
    e_all = np.sort(e_all, axis=1)
    cross = (f_vals[e_all[:, 0]] * f_vals[e_all[:, 1]]) < 0.0
    split_e = np.unique(e_all[cross], axis=0)
    f0 = f_vals[split_e[:, 0]]; f1 = f_vals[split_e[:, 1]]
    t = np.clip(-f0 / (f1 - f0), 0.06, 0.94)
    new_pts = (1.0 - t)[:, None] * V_in[split_e[:, 0]] + t[:, None] * V_in[split_e[:, 1]]
    V_out = np.vstack([V_in, new_pts])
    f_out = np.concatenate([f_vals, np.zeros(len(new_pts), 'f8')])
    e2m = {(int(a_), int(b_)): n_v + k for k, (a_, b_) in enumerate(split_e)}
    # only faces touching a split edge need the python loop; the rest keep their triangle (same result as the source)
    touch = np.zeros(len(F_in), bool)
    es = set(e2m)
    Fs = np.sort(F_in, axis=1)
    cand = np.flatnonzero(np.isin(F_in, split_e).sum(1) >= 2)
    F_out, L_out, P_out = [], [], []
    for fi in cand.tolist():
        v0, v1, v2 = F_in[fi].tolist()
        if ((v0, v1) if v0 < v1 else (v1, v0)) in es or ((v1, v2) if v1 < v2 else (v2, v1)) in es or ((v2, v0) if v2 < v0 else (v0, v2)) in es:
            touch[fi] = True
    keep = np.flatnonzero(~touch)
    fs = f_out[F_in[keep]].sum(1)
    Lk = np.where(zone_mask[keep], np.where(fs >= 0.0, lbl_pos, lbl_neg), L_in[keep])
    for fi in np.flatnonzero(touch).tolist():
        v0, v1, v2 = F_in[fi].tolist()
        li = int(L_in[fi]); in_z = bool(zone_mask[fi])
        m01 = e2m.get((v0, v1) if v0 < v1 else (v1, v0), -1)
        m12 = e2m.get((v1, v2) if v1 < v2 else (v2, v1), -1)
        m20 = e2m.get((v2, v0) if v2 < v0 else (v0, v2), -1)
        cnt = (m01 >= 0) + (m12 >= 0) + (m20 >= 0)
        if cnt == 1:
            if m01 >= 0: tris = [[v0, m01, v2], [m01, v1, v2]]
            elif m12 >= 0: tris = [[v0, v1, m12], [v0, m12, v2]]
            else: tris = [[v0, v1, m20], [m20, v1, v2]]
        elif cnt == 2:
            if m01 < 0: tris = [[v2, m20, m12], [v0, v1, m12], [v0, m12, m20]]
            elif m12 < 0: tris = [[v0, m01, m20], [v1, v2, m20], [v1, m20, m01]]
            else: tris = [[v1, m12, m01], [v2, v0, m01], [v2, m01, m12]]
        else:
            tris = [[v0, m01, m20], [m01, v1, m12], [m20, m12, v2], [m01, m12, m20]]
        for tr in tris:
            F_out.append(tr); P_out.append(fi)
            L_out.append((lbl_pos if (f_out[tr[0]] + f_out[tr[1]] + f_out[tr[2]]) >= 0.0 else lbl_neg) if in_z else li)
    F_new = np.vstack([F_in[keep], np.array(F_out, F_in.dtype).reshape(-1, 3)])
    L_new = np.concatenate([Lk, np.array(L_out, Lk.dtype)])
    P_new = np.concatenate([keep, np.array(P_out, np.int64)])
    return V_out, F_new, L_new.astype(L_in.dtype), P_new


def smooth_binary_contour(V_in, F_in, L_in, A_mat, zone_mask, smooth_iters=10):
    """Smooth the binary (L==1 vs L==0) contour strictly inside zone_mask via vertex Laplacian + exact zero-contour split."""
    n_v = len(V_in)
    v_sum = np.zeros(n_v, 'f8'); v_cnt = np.zeros(n_v, 'f8')
    f_val = np.where(L_in == 1, 1.0, -1.0)
    mask01 = np.isin(L_in, [0, 1])
    F01 = F_in[mask01]; fv01 = f_val[mask01]
    for k in range(3):
        np.add.at(v_sum, F01[:, k], fv01)
        np.add.at(v_cnt, F01[:, k], 1.0)
    g = np.where(v_cnt > 0, v_sum / np.maximum(v_cnt, 1.0), -1.0)
    v_in_z = np.zeros(n_v, bool); v_in_z[F_in[zone_mask]] = True
    v_other = np.zeros(n_v, bool); v_other[F_in[~mask01]] = True
    v_free = v_in_z & (~v_other)
    g_orig = g.copy()
    for _ in range(smooth_iters):
        g_next = 0.45 * g + 0.55 * (A_mat @ g)
        g = np.where(v_free, g_next, g_orig)
    split_zone = zone_mask & mask01
    return exact_contour_split_binary(V_in, F_in, L_in, split_zone, g, lbl_pos=1, lbl_neg=0)
