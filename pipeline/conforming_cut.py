"""Conforming scalar-field cut with shared, weld-safe crossing vertices.

Crossings inside a weld-sized neighbourhood are replaced by existing edge
corners before triangulation. Every face incident to a cut edge sees the
same crossing decision. Inputs use the final physical scale, or pass
epsilon values converted to mesh units.
"""
import numpy as np
from scipy.spatial import cKDTree

EPS_SNAP = 1e-3     # mm
EPS_EDGE = 2.5e-4   # mm


def _faces(Fc, cross, nc, P):
    """Triangulate cut faces and return their original row indices."""
    out = []

    def emit(rows, selected, *triangles):
        if selected.any():
            source = rows[selected]
            out.extend((np.column_stack(parts)[selected], source) for parts in triangles)

    rows = np.flatnonzero(nc == 2)
    if len(rows):
        # Rotate each face so the edges AB and CA carry the two crossings.
        c = cross[rows]
        start = np.where(~c[:, 1], 0, np.where(~c[:, 2], 1, 2))
        left = (start + 1) % 3
        right = (start + 2) % 3
        a, b, c = Fc[rows, start], Fc[rows, left], Fc[rows, right]
        ab, ca = P[rows, start], P[rows, right]
        new_ab = (ab != a) & (ab != b)
        new_ca = (ca != c) & (ca != a)
        emit(rows, new_ab & new_ca, (a, ab, ca), (ab, b, c), (ab, c, ca))
        emit(rows, (ab == a) & new_ca, (ca, a, b), (ca, b, c))
        emit(rows, new_ab & (ca == a), (ab, b, c), (ab, c, a))
        emit(rows, (ab == b) & new_ca, (a, b, ca), (b, c, ca))
        emit(rows, new_ab & (ca == c), (a, ab, c), (ab, b, c))
        emit(rows, ~new_ab & ~new_ca, (a, b, c))
    rows = np.flatnonzero(nc == 1)
    if len(rows):
        edge = cross[rows].argmax(axis=1)
        a, b, c = Fc[rows, edge], Fc[rows, (edge + 1) % 3], Fc[rows, (edge + 2) % 3]
        point = P[rows, edge]
        new_point = (point != a) & (point != b)
        emit(rows, new_point, (a, point, c), (point, b, c))
        emit(rows, ~new_point, (a, b, c))
    return out


def split(V, F, s, face_arrays, tmin=0.03, eps=EPS_SNAP, emin=EPS_EDGE, return_info=False):
    """V (n,3), F (m,3), s (n,) field with nan = invalid. face_arrays: list of per-face arrays.
    returns V2, F2, arrays2, n_cut_faces [, info]"""
    s = s.copy()
    s[s == 0] = 1e-9
    valid = np.isfinite(s)
    cand = np.flatnonzero(valid[F].sum(1) >= 2)
    Fc = F[cand]
    sc = s[Fc]
    sg = np.where(np.isfinite(sc), np.sign(sc), 0)
    cross = np.stack([sg[:, 0] * sg[:, 1] < 0, sg[:, 1] * sg[:, 2] < 0, sg[:, 2] * sg[:, 0] < 0], 1)   # edges 01,12,20
    nc = cross.sum(1)
    hit = nc > 0
    if not hit.any():
        return (V, F, face_arrays, 0) + ((dict(snapped=0, crossings=0, rounds=0, bad_left=0),) if return_info else ())
    cand, Fc, cross, nc = cand[hit], Fc[hit], cross[hit], nc[hit]
    nv = len(V)
    ei = np.stack([Fc[:, [0, 1]], Fc[:, [1, 2]], Fc[:, [2, 0]]], 1)
    lo = np.minimum(ei[..., 0], ei[..., 1])
    hi = np.maximum(ei[..., 0], ei[..., 1])
    key = lo.astype(np.int64) * nv + hi
    uk, inv = np.unique(key[cross], return_inverse=True)
    inv = inv.ravel()
    a, b = divmod(uk, nv)
    t = np.clip(s[a] / (s[a] - s[b]), tmin, 1 - tmin)
    Le = np.linalg.norm(V[b] - V[a], axis=1)
    near_a = t < 0.5
    side = np.where(near_a, 1, 2)
    positions = V[a] + (V[b] - V[a]) * t[:, None]
    snap = np.minimum(t, 1 - t) * Le < eps
    active = np.flatnonzero(~snap)
    if len(active):
        # A cutoff greater than a weld-cell diagonal also covers a rigid
        # rotation or translation before the final 0.1-micron weld.
        probe = positions[active]
        distance, _ = cKDTree(V).query(probe, distance_upper_bound=emin)
        snap[active[np.isfinite(distance)]] = True
        distance, _ = cKDTree(probe).query(probe, k=2, distance_upper_bound=emin)
        snap[active[np.isfinite(distance[:, 1])]] = True
    st = np.where(snap, side, 0).astype(np.int8)   # 0 new, 1 a, 2 b
    eidx = np.full(cross.shape, -1, np.int64)
    eidx[cross] = inv
    rounds = 0
    while True:
        rounds += 1
        newk = np.flatnonzero(st == 0)
        pid = np.where(st == 1, a, b).astype(np.int64)
        pid[newk] = nv + np.arange(len(newk))
        P = np.full(cross.shape, -1, np.int64)
        P[cross] = pid[inv]
        newV = positions[newk]
        V2 = np.concatenate([V, newV])
        parts = _faces(Fc, cross, nc, P)
        Fo = np.concatenate([p[0] for p in parts])
        ro = np.concatenate([p[1] for p in parts])
        E = np.stack([np.linalg.norm(V2[Fo[:, i]] - V2[Fo[:, (i + 1) % 3]], axis=1) for i in range(3)], 1)
        isnew = Fo >= nv
        bad = ((E < emin) & (isnew | np.roll(isnew, -1, 1))).any(1)
        if not bad.any():
            break
        rows = np.unique(ro[bad])
        ce = eidx[rows][cross[rows]]
        ce = ce[st[ce] == 0]
        if not len(ce):
            raise ValueError("a new cut edge could not be made weld-safe")
        st[ce] = side[ce]
    keep = np.ones(len(F), bool)
    keep[cand] = False
    src = np.concatenate([np.flatnonzero(keep), cand[ro]])
    F2 = np.concatenate([F[keep], Fo])
    res = (V2, F2, [x[src] for x in face_arrays], len(cand))
    if return_info:
        res = res + (dict(snapped=int((st > 0).sum()), crossings=len(st), rounds=rounds, bad_left=int(bad.sum())),)
    return res
