"""Contour split: cut triangles along the zero level of a per-vertex scalar field, conforming (watertight stays
watertight). Faces with an invalid (nan) vertex are split only where a shared edge was cut.

r6 fix (gate 2026-12-05: 2 / 90 degenerate triangles after the slicer-style weld in print_gate, np.round(V, 4)):
a cut point closer than EPS_SNAP to an end of its edge is SNAPPED onto that vertex (no new vertex: the contour passes
through it), and no new edge may be shorter than EPS_EDGE (a face that would get one is not split: its crossings
snap to their nearer ends, iterated until clean).  Two points closer than sqrt(3) * 1e-4 = 1.73e-4 mm can fall in
one 0.1 um weld cell in some frame; EPS_EDGE 2.5e-4 keeps a margin.  The snap moves the contour by <= 1 um.
The old version (relative clip only, t in [0.03, 0.97]) is kept in work/cut_r6v1.py."""
import numpy as np

EPS_SNAP = 1e-3     # mm
EPS_EDGE = 2.5e-4   # mm


def _faces(Fc, cross, nc, P):
    """triangulate every cut face given the cut point id P (m,3) per edge (-1 = no crossing); a point id that equals
    one of the edge's own vertices is a snapped crossing.  returns [(faces, row index into Fc)], orientation kept."""
    out = []
    r_all = np.arange(len(Fc))
    m2 = nc == 2
    if m2.any():
        r = r_all[m2]; f = Fc[r]; c = cross[r]; v = P[r]
        lone = np.where(~c[:, 1], 0, np.where(~c[:, 2], 1, 2))     # edges 0:(0,1) 1:(1,2) 2:(2,0)
        k = np.arange(len(r))
        A = f[k, lone]; B = f[k, (lone + 1) % 3]; C = f[k, (lone + 2) % 3]
        pab = v[k, lone]; pca = v[k, (lone + 2) % 3]
        abn = (pab != A) & (pab != B); can = (pca != C) & (pca != A)
        sel = abn & can                                              # both new (the old case)
        out += [(np.stack([A, pab, pca], 1)[sel], r[sel]), (np.stack([pab, B, C], 1)[sel], r[sel]),
                (np.stack([pab, C, pca], 1)[sel], r[sel])]
        sel = (pab == A) & can                                       # cut runs A -> pca along edge CA
        out += [(np.stack([pca, A, B], 1)[sel], r[sel]), (np.stack([pca, B, C], 1)[sel], r[sel])]
        sel = abn & (pca == A)                                       # cut runs A -> pab along edge AB
        out += [(np.stack([pab, B, C], 1)[sel], r[sel]), (np.stack([pab, C, A], 1)[sel], r[sel])]
        sel = (pab == B) & can                                       # chord B -> pca
        out += [(np.stack([A, B, pca], 1)[sel], r[sel]), (np.stack([B, C, pca], 1)[sel], r[sel])]
        sel = abn & (pca == C)                                       # chord pab -> C
        out += [(np.stack([A, pab, C], 1)[sel], r[sel]), (np.stack([pab, B, C], 1)[sel], r[sel])]
        sel = ~abn & ~can                                            # both snapped: the cut follows edges, face whole
        out += [(np.stack([A, B, C], 1)[sel], r[sel])]
    m1 = nc == 1
    if m1.any():
        r = r_all[m1]; f = Fc[r]; c = cross[r]; v = P[r]
        e = np.argmax(c, 1); k = np.arange(len(r))
        A = f[k, e]; B = f[k, (e + 1) % 3]; C = f[k, (e + 2) % 3]; p = v[k, e]
        pn = (p != A) & (p != B)
        out += [(np.stack([A, p, C], 1)[pn], r[pn]), (np.stack([p, B, C], 1)[pn], r[pn]),
                (np.stack([A, B, C], 1)[~pn], r[~pn])]
    return [(x, y) for x, y in out if len(x)]


def split(V, F, s, face_arrays, tmin=0.03, eps=EPS_SNAP, emin=EPS_EDGE, return_info=False):
    """V (n,3), F (m,3), s (n,) field with nan = invalid. face_arrays: list of per-face arrays.
    returns V2, F2, arrays2, n_cut_faces [, info]"""
    s = s.copy(); s[s == 0] = 1e-9
    valid = np.isfinite(s)
    cand = np.flatnonzero(valid[F].sum(1) >= 2)
    Fc = F[cand]; sc = s[Fc]
    sg = np.where(np.isfinite(sc), np.sign(sc), 0)
    cross = np.stack([sg[:, 0] * sg[:, 1] < 0, sg[:, 1] * sg[:, 2] < 0, sg[:, 2] * sg[:, 0] < 0], 1)   # edges 01,12,20
    nc = cross.sum(1); hit = nc > 0
    if not hit.any():
        return (V, F, face_arrays, 0) + ((dict(snapped=0, crossings=0, rounds=0, bad_left=0),) if return_info else ())
    cand = cand[hit]; Fc = Fc[hit]; cross = cross[hit]; nc = nc[hit]
    nv = len(V)
    ei = np.stack([Fc[:, [0, 1]], Fc[:, [1, 2]], Fc[:, [2, 0]]], 1)
    lo = np.minimum(ei[..., 0], ei[..., 1]); hi = np.maximum(ei[..., 0], ei[..., 1])
    key = lo.astype(np.int64) * nv + hi
    uk, inv = np.unique(key[cross], return_inverse=True)
    inv = inv.ravel()
    a = uk // nv; b = uk % nv
    t = np.clip(s[a] / (s[a] - s[b]), tmin, 1 - tmin)
    Le = np.linalg.norm(V[b] - V[a], axis=1)
    near_a = t < 0.5
    st = np.where(np.minimum(t, 1 - t) * Le < eps, np.where(near_a, 1, 2), 0).astype(np.int8)   # 0 new, 1 a, 2 b
    eidx = np.full(cross.shape, -1, np.int64); eidx[cross] = inv                                   # crossing per face edge
    rounds = 0
    while True:
        rounds += 1
        newk = np.flatnonzero(st == 0)
        pid = np.where(st == 1, a, b).astype(np.int64)
        pid[newk] = nv + np.arange(len(newk))
        P = np.full(cross.shape, -1, np.int64); P[cross] = pid[inv]
        newV = V[a[newk]] + (V[b[newk]] - V[a[newk]]) * t[newk, None]
        V2 = np.concatenate([V, newV])
        parts = _faces(Fc, cross, nc, P)
        Fo = np.concatenate([p[0] for p in parts]); ro = np.concatenate([p[1] for p in parts])
        E = np.stack([np.linalg.norm(V2[Fo[:, i]] - V2[Fo[:, (i + 1) % 3]], axis=1) for i in range(3)], 1)
        isnew = Fo >= nv
        bad = ((E < emin) & (isnew | np.roll(isnew, -1, 1))).any(1)
        if not bad.any() or rounds > 8:
            break
        rows = np.unique(ro[bad]); ce = eidx[rows][cross[rows]]
        ce = ce[st[ce] == 0]
        if not len(ce):
            break
        st[ce] = np.where(near_a[ce], 1, 2)
    keep = np.ones(len(F), bool); keep[cand] = False
    src = np.concatenate([np.flatnonzero(keep), cand[ro]])
    F2 = np.concatenate([F[keep], Fo])
    res = (V2, F2, [x[src] for x in face_arrays], len(cand))
    if return_info:
        res = res + (dict(snapped=int((st > 0).sum()), crossings=len(st), rounds=rounds, bad_left=int(bad.sum())),)
    return res
