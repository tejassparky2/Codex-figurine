"""Contour split: cut triangles along the zero level of a per-vertex scalar field, conforming (watertight stays
watertight). Faces with an invalid (nan) vertex are split only where a shared edge was cut."""
import numpy as np


def split(V, F, s, face_arrays, tmin=0.03):
    """V (n,3), F (m,3), s (n,) field with nan = invalid. face_arrays: list of per-face arrays.
    returns V2, F2, arrays2, n_cut_faces"""
    s = s.copy(); s[s == 0] = 1e-9
    valid = np.isfinite(s)
    cand = np.flatnonzero(valid[F].sum(1) >= 2)
    Fc = F[cand]; sc = s[Fc]
    sg = np.where(np.isfinite(sc), np.sign(sc), 0)
    cross = np.stack([sg[:, 0] * sg[:, 1] < 0, sg[:, 1] * sg[:, 2] < 0, sg[:, 2] * sg[:, 0] < 0], 1)   # edges 01,12,20
    nc = cross.sum(1); hit = nc > 0
    if not hit.any():
        return V, F, face_arrays, 0
    cand = cand[hit]; Fc = Fc[hit]; cross = cross[hit]; nc = nc[hit]
    nv = len(V)
    ei = np.stack([Fc[:, [0, 1]], Fc[:, [1, 2]], Fc[:, [2, 0]]], 1)
    lo = np.minimum(ei[..., 0], ei[..., 1]); hi = np.maximum(ei[..., 0], ei[..., 1])
    key = lo.astype(np.int64) * nv + hi
    uk, inv = np.unique(key[cross], return_inverse=True)
    a = uk // nv; b = uk % nv
    t = np.clip(s[a] / (s[a] - s[b]), tmin, 1 - tmin)
    newV = V[a] + (V[b] - V[a]) * t[:, None]
    vid = np.full(cross.shape, -1, np.int64); vid[cross] = nv + inv
    out_F = []; out_src = []
    m2 = nc == 2
    if m2.any():
        f = Fc[m2]; c = cross[m2]; v = vid[m2]
        # lone vertex = the one shared by the two crossing edges. edges: 0:(0,1) 1:(1,2) 2:(2,0)
        lone = np.where(~c[:, 1], 0, np.where(~c[:, 2], 1, 2))
        r = np.arange(len(f))
        A = f[r, lone]; B = f[r, (lone + 1) % 3]; Cc = f[r, (lone + 2) % 3]
        pab = v[r, lone]; pca = v[r, (lone + 2) % 3]
        out_F += [np.stack([A, pab, pca], 1), np.stack([pab, B, Cc], 1), np.stack([pab, Cc, pca], 1)]
        out_src += [cand[m2]] * 3
    m1 = nc == 1
    if m1.any():
        f = Fc[m1]; c = cross[m1]; v = vid[m1]
        e = np.argmax(c, 1); r = np.arange(len(f))
        A = f[r, e]; B = f[r, (e + 1) % 3]; Cc = f[r, (e + 2) % 3]; p = v[r, e]
        out_F += [np.stack([A, p, Cc], 1), np.stack([p, B, Cc], 1)]
        out_src += [cand[m1]] * 2
    keep = np.ones(len(F), bool); keep[cand] = False
    src = np.concatenate([np.flatnonzero(keep)] + out_src)
    F2 = np.concatenate([F[keep]] + out_F)
    V2 = np.concatenate([V, newV])
    return V2, F2, [x[src] for x in face_arrays], len(cand)
