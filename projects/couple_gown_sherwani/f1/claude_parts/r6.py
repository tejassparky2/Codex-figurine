"""Round 6 shared helpers on the 130 mm PART npz (v, f, l, cap, src, protect; part frame: x right, -y front, z up, mm).
Labels 0 skin, 1 black, 2 white, 3 gold, 4 purple."""
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

H = Path(__file__).resolve().parent
J = H.parents[1]
IN = J / "color" / "parts130_r5u"
SKIN, BLACK, WHITE, GOLD, PURPLE = range(5)
FIELDS = ("cap", "src", "protect")


def load(path):
    z = np.load(path)
    d = {"v": z["v"].astype(np.float64), "f": z["f"].astype(np.int64), "l": z["l"].astype(np.int16)}
    for k in FIELDS:
        d[k] = z[k]
    for k in z.files:
        if k not in d:
            d[k] = z[k]
    return d


def save(path, d):
    out = {"v": d["v"], "f": d["f"].astype(np.int32), "l": d["l"].astype(np.int16)}
    for k in FIELDS:
        out[k] = d[k]
    np.savez(path, **out)


def edge_stats(F):
    """(open edges, non-manifold edges): edges used by 1 face, by > 2 faces."""
    nv = int(F.max()) + 1
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]).astype(np.int64)
    key = np.minimum(e[:, 0], e[:, 1]) * nv + np.maximum(e[:, 0], e[:, 1])
    _, cnt = np.unique(key, return_counts=True)
    return int((cnt == 1).sum()), int((cnt > 2).sum())


def normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    a = np.linalg.norm(n, axis=1)
    return n / np.maximum(a, 1e-12)[:, None], a / 2


def adjacency(F):
    """pairs (fa, fb) of faces sharing an edge (edges with exactly 2 faces; non-manifold fans pair consecutively)."""
    nv = int(F.max()) + 1
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]).astype(np.int64)
    key = np.minimum(e[:, 0], e[:, 1]) * nv + np.maximum(e[:, 0], e[:, 1])
    fid = np.tile(np.arange(len(F)), 3)
    o = np.argsort(key, kind="stable"); key = key[o]; fid = fid[o]
    same = key[1:] == key[:-1]
    return fid[:-1][same], fid[1:][same]


def components(F, mask):
    idx = np.flatnonzero(mask); sub = F[idx]
    if len(idx) == 0:
        return np.full(len(F), -1, np.int64), 0
    fa, fb = adjacency(sub)
    g = coo_matrix((np.ones(len(fa), bool), (fa, fb)), shape=(len(idx), len(idx)))
    n, lab = connected_components(g, directed=False)
    out = np.full(len(F), -1, np.int64); out[idx] = lab
    return out, n


def label_components(F, L, sel):
    """components of equal label among faces in sel -> comp id per face (-1 outside), n"""
    idx = np.flatnonzero(sel); sub = F[idx]
    fa, fb = adjacency(sub)
    same = L[idx][fa] == L[idx][fb]
    g = coo_matrix((np.ones(same.sum(), bool), (fa[same], fb[same])), shape=(len(idx), len(idx)))
    n, lab = connected_components(g, directed=False)
    out = np.full(len(F), -1, np.int64); out[idx] = lab
    return out, n


def ball(V, F, c, r, cen=None):
    cen = V[F].mean(1) if cen is None else cen
    return np.linalg.norm(cen - np.asarray(c, float), axis=1) < r


def islands(V, F, L, sel, max_mm2=0.5):
    """same-label pieces inside sel smaller than max_mm2 that are fully enclosed (do not touch the rim of sel)."""
    comp, n = label_components(F, L, sel)
    _, ar = normals(V, F)
    idx = np.flatnonzero(sel)
    area = np.bincount(comp[idx], ar[idx], n)
    return comp, area


def vertex_normals(V, F, idx=None):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    vn = np.zeros_like(V)
    for k in range(3):
        np.add.at(vn, F[:, k], n)
    return vn / np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]


def design_fixed(V, F, prot, grow=0.6, cen=None):
    """protect faces + every face within `grow` mm of one (closes the unprotected lash arcs inside the eye windows)."""
    cen = V[F].mean(1) if cen is None else cen
    pi = np.flatnonzero(prot)
    if not len(pi):
        return prot.copy()
    lo = cen[pi].min(0) - grow - 1; hi = cen[pi].max(0) + grow + 1
    box = np.flatnonzero((cen > lo).all(1) & (cen < hi).all(1))
    d, _ = cKDTree(cen[pi]).query(cen[box], distance_upper_bound=grow)
    out = prot.copy(); out[box[np.isfinite(d)]] = True
    return out


def clean_specks(V, F, L, region, labels=None, max_mm2=0.5, keep=None, log=print, rounds=3):
    """same-label pieces inside `region` smaller than max_mm2 (and not touching the region's rim) take the label they
    share the most border edges with. labels: only pieces of these labels change (None = any). keep: never changed."""
    L = L.copy(); _, ar = normals(V, F)
    keep = np.zeros(len(F), bool) if keep is None else keep
    idx = np.flatnonzero(region)
    if not len(idx):
        return L
    sub = F[idx]; fa, fb = adjacency(sub)
    nv = int(F.max()) + 1
    e = np.concatenate([sub[:, [0, 1]], sub[:, [1, 2]], sub[:, [2, 0]]]).astype(np.int64)
    key = np.minimum(e[:, 0], e[:, 1]) * nv + np.maximum(e[:, 0], e[:, 1])
    u, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    rimloc = np.unique(np.tile(np.arange(len(idx)), 3)[cnt[inv] == 1])
    tot = 0
    for _ in range(rounds):
        Ls = L[idx]
        same = Ls[fa] == Ls[fb]
        g = coo_matrix((np.ones(same.sum(), bool), (fa[same], fb[same])), shape=(len(idx), len(idx)))
        n, comp = connected_components(g, directed=False)
        area = np.bincount(comp, ar[idx], n)
        small = area < max_mm2
        if labels is not None:
            lab_of = np.zeros(n, np.int64); lab_of[comp] = Ls; small &= np.isin(lab_of, labels)
        small[np.unique(comp[keep[idx]])] = False
        small[np.unique(comp[rimloc])] = False
        if not small.any():
            break
        diff = ~same
        c1 = np.r_[comp[fa[diff]], comp[fb[diff]]]; l2 = np.r_[Ls[fb[diff]], Ls[fa[diff]]]
        m = small[c1]; c1 = c1[m]; l2 = l2[m]
        if not len(c1):
            break
        pk = c1 * 64 + l2; up, cnt2 = np.unique(pk, return_counts=True)
        cc = up // 64; ll = up % 64
        o = np.lexsort((-cnt2, cc)); cc = cc[o]; ll = ll[o]
        first = np.r_[True, cc[1:] != cc[:-1]]
        newlab = np.full(n, -1, np.int64); newlab[cc[first]] = ll[first]
        ch = newlab[comp] >= 0
        L[idx[ch]] = newlab[comp][ch]; tot += int(ch.sum())
    if tot:
        log(f"    specks: {tot} faces relabelled")
    return L
