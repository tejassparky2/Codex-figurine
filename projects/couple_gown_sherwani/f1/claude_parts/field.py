"""Paint along a per-vertex field: cut the mesh conformingly at s = 0 (cut.split) and relabel.
paint(d, s, cand, lab_in, lab_out=None, keep_comp_at=None) -> d, info
  s      per-vertex field (nan = not evaluated), s < 0 = inside
  cand   faces that may change (bool per face); a face is inside when all its vertices are finite and its mean s < 0
  lab_out  label for cand faces outside that carry lab_in (None = leave them)
  keep_comp_at  a point: only the inside piece (edge-connected) nearest this point is painted"""
import numpy as np
import r6, cut


def paint(d, s, cand, lab_in, lab_out=None, keep_comp_at=None, log=print):
    V, F, L = d["v"], d["f"], d["l"]
    s = np.where(np.isfinite(s), s, np.nan)
    vid = np.unique(F[cand]); s2 = np.full(len(V), np.nan); s2[vid] = s[vid]
    nf0 = len(F)
    V2, F2, arrs, n = cut.split(V, F, s2, [L, d["cap"], d["src"], d["protect"], cand])
    L2, cap2, src2, prot2, cand2 = arrs
    sv = np.full(len(V2), np.nan); sv[:len(V)] = s2; sv[len(V):] = 0.0
    S = sv[F2]; valid = np.isfinite(S).all(1) & cand2
    inside = valid & (np.nanmean(np.where(np.isfinite(S), S, 0), 1) < 0)
    if keep_comp_at is not None and inside.any():
        comp, nc = r6.components(F2, inside)
        idx = np.flatnonzero(inside)
        C = V2[F2[idx]].mean(1)
        k = comp[idx[np.argmin(np.linalg.norm(C - np.asarray(keep_comp_at, float), axis=1))]]
        inside &= comp == k
    L2 = L2.copy()
    ch_in = int((inside & (L2 != lab_in)).sum())
    if lab_out is not None:
        lo = valid & ~inside & (L2 == lab_in)
        L2[lo] = lab_out
    L2[inside] = lab_in
    d = dict(d); d.update(v=V2, f=F2, l=L2, cap=cap2, src=src2, protect=prot2)
    _, A = r6.normals(V2, F2)
    info = dict(inside_mm2=round(float(A[inside].sum()), 2), changed_in=ch_in, faces_added=len(F2) - nf0)
    return d, info, inside
