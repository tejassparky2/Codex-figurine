"""Smooth a two-colour boundary ON THE MESH (view-free, wraps round shoulders, ears, wrists): an indicator field
(+1 colour a, -1 colour b) is diffused over the vertices of the region (uniform Laplacian, rim vertices and vertices
that touch any other colour are held), then the mesh is cut along its zero level set (conforming, sub-triangle)
and the region's faces take a or b by the sign.  A designed edge where the sculpt has no crease to follow.
smooth(d, region, lab_a, lab_b, iters) -> d, info"""
import numpy as np
import scipy.sparse as sp
import r6, cut


def smooth(d, region, lab_a, lab_b, iters=60, lam=0.5, log=print):
    V, F, L = d["v"], d["f"], d["l"]
    sub = region & np.isin(L, [lab_a, lab_b]) & ~d["protect"] & ~d["cap"]
    fi = np.flatnonzero(sub)
    if not len(fi):
        return d, dict(faces=0)
    Fs = F[fi]
    vid, inv = np.unique(Fs, return_inverse=True); Fl = inv.reshape(-1, 3); nv = len(vid)
    _, A = r6.normals(V, F)
    sgn = np.where(L[fi] == lab_a, 1.0, -1.0) * A[fi]
    num = np.zeros(nv); den = np.zeros(nv)
    for k in range(3):
        np.add.at(num, Fl[:, k], sgn); np.add.at(den, Fl[:, k], A[fi])
    f0 = num / np.maximum(den, 1e-12)
    # held: vertices used by any face outside the sub-region (region rim, other colours, protected faces)
    outside = np.zeros(len(V), bool); outside[F[~sub].ravel()] = True
    held = outside[vid]
    e = np.concatenate([Fl[:, [0, 1]], Fl[:, [1, 2]], Fl[:, [2, 0]]])
    Adj = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv)).tocsr()
    Adj = ((Adj + Adj.T) > 0).astype(np.float64)
    deg = np.asarray(Adj.sum(1)).ravel()
    f = f0.copy()
    for _ in range(iters):
        g = (Adj @ f) / np.maximum(deg, 1)
        f = np.where(held, f0, (1 - lam) * f + lam * g)
    s = np.full(len(V), np.nan); s[vid] = f
    nf0 = len(F)
    V2, F2, arrs, n = cut.split(V, F, s, [L, d["cap"], d["src"], d["protect"], sub])
    L2, cap2, src2, prot2, sub2 = arrs
    s2 = np.full(len(V2), np.nan); s2[:len(V)] = s; s2[len(V):] = 0.0
    sv = s2[F2]; m = sub2 & np.isfinite(sv).all(1)
    L2 = L2.copy()
    newl = np.where(np.nanmean(np.where(np.isfinite(sv), sv, 0), 1) > 0, lab_a, lab_b)
    ch = m & (L2 != newl)
    L2[m] = newl[m]
    d = dict(d); d.update(v=V2, f=F2, l=L2, cap=cap2, src=src2, protect=prot2)
    info = dict(faces=int(len(fi)), changed=int(ch.sum()), faces_added=len(F2) - nf0)
    log(f"    smooth3d: {info}")
    return d, info
