"""r1m shared cut tools: per-vertex scalar smoothing on a face subset, and a field cut (pipeline/conforming_cut.split,
watertight, old vertices bit-exact) that relabels a region by the sign of the field, then specks (r6.clean_specks)."""
import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.spatial import cKDTree
import m_common as mc
from m_common import r6, CC


def lap_op(F, fmask, nv):
    Fs = F[fmask]
    i = np.r_[Fs[:, 0], Fs[:, 1], Fs[:, 2], Fs[:, 1], Fs[:, 2], Fs[:, 0]]
    j = np.r_[Fs[:, 1], Fs[:, 2], Fs[:, 0], Fs[:, 0], Fs[:, 1], Fs[:, 2]]
    A = coo_matrix((np.ones(len(i)), (i, j)), shape=(nv, nv)).tocsr(); A.data[:] = 1.0
    d = np.asarray(A.sum(1)).ravel()
    return diags(1.0 / np.maximum(d, 1)) @ A, d > 0


def vsmooth(F, fmask, g, iters, lam=0.5, fixed=None):
    """smooth per-vertex g over the faces in fmask (iters x lam); vertices with fixed=True keep their value."""
    P, has = lap_op(F, fmask, len(g))
    x = np.nan_to_num(g.astype(float))
    fx = (~has) if fixed is None else (fixed | ~has)
    x0 = x.copy()
    for _ in range(iters):
        x = x + lam * (P @ x - x); x[fx] = x0[fx]
    return x


def face_dist(C, Csrc, r):
    """distance from each centroid C to the nearest source centroid (inf beyond r)."""
    if len(Csrc) == 0:
        return np.full(len(C), np.inf)
    d, _ = cKDTree(Csrc).query(C, distance_upper_bound=r)
    return d


def field_cut(z, m, s, region, lab_pos, lab_neg, speck=0.05, keep=None, log=print, name=""):
    """s per vertex (nan = not in the field).  Faces in `region` whose 3 vertices carry s take lab_pos (mean s > 0) or
    lab_neg.  Returns z2, m2, info."""
    V, F, L = z["V"], z["f"], z["l"]
    keys = sorted(m.keys())
    keep = np.zeros(len(F), bool) if keep is None else keep
    arrs = [L, z["cap"], region, keep] + [m[k] for k in keys]
    V2, F2, out, ncut = CC.split(V, F, s, arrs)
    L2, cap2, reg2, keep2 = out[:4]; mm = {k: a for k, a in zip(keys, out[4:])}
    s2 = np.full(len(V2), np.nan); s2[:len(V)] = s; s2[len(V):] = 0.0
    sv = s2[F2]; fin = np.isfinite(sv).all(1) & reg2 & ~keep2 & ~cap2
    ms = np.where(fin, np.nan_to_num(sv).mean(1), 0)
    old = L2.copy(); L2 = L2.copy()
    L2[fin & (ms > 0)] = lab_pos; L2[fin & (ms < 0)] = lab_neg
    _, ar = r6.normals(V2, F2)
    to_p = float(ar[(old != lab_pos) & (L2 == lab_pos)].sum()); to_n = float(ar[(old != lab_neg) & (L2 == lab_neg)].sum())
    if speck:
        L2 = r6.clean_specks(V2, F2, L2, reg2, [lab_pos, lab_neg], speck, keep=keep2 | cap2, log=lambda *a: None)
    z2 = dict(z); z2.update(V=V2, f=F2, l=L2, cap=cap2)
    z2["v"] = np.zeros_like(V2)
    log(f"  {name} field cut: +{len(F2) - len(F)} faces, {ncut} cut, -> {mc_name(lab_pos)} {to_p:.2f} mm2, -> {mc_name(lab_neg)} {to_n:.2f} mm2")
    return z2, mm, dict(faces_added=int(len(F2) - len(F)), to_pos=round(to_p, 3), to_neg=round(to_n, 3), region=reg2)


def mc_name(k):
    return ["skin", "black", "white", "gold", "green", "red"][k]


def topo_check(F):
    nv = int(F.max()) + 1
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]).astype(np.int64)
    key = np.minimum(e[:, 0], e[:, 1]) * nv + np.maximum(e[:, 0], e[:, 1])
    _, cnt = np.unique(key, return_counts=True)
    return int((cnt == 1).sum()), int((cnt > 2).sum())
