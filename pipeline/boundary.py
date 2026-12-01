"""Colour boundaries on a labelled mesh: pieces, islands, and how ragged a boundary is, in millimetres.

Raggedness is measured on the boundary curve itself (chains of mesh edges between two colours), at two scales:

  rms_mm        RMS distance between the boundary and a local quadratic fit of itself (Savitzky-Golay, 1 mm
                window), so a small designed circle (iris, catchlight) is not penalised for being curved.
                Triangle sawtooth and specks along an edge raise it.  A contour-split boundary is ~0.005 mm.
  wiggle        excess turning in rad/mm of the lightly smoothed curve (sigma 0.3 mm): total |turning| minus the
                |net turning| of each chain, per mm.  A circle, a crescent or a straight hem score ~0; a wavy,
                texture-guessed edge scores high whatever its amplitude.  Scale-free specks below ~0.3 mm are
                smoothed away first, so invisible noise does not count.

Thresholds live in RAGGED.  Calibration, 2026-12-02, on family 70th `whole/final_cut.npz` (6.3 M faces):
  designed / plane-cut boundaries (12 measured: irises, eye whites, a hem, a stripe)   wiggle 0.00-0.08, rms 0.003-0.034
  spots the owner circled as ragged in round 10 (fringe, hand on shoulder, lens edge,
  temple, girl's brow/lock, hand in pocket)                                          wiggle 0.12-0.54, rms 0.013-0.037
So wiggle separates them and rms does not at this mesh density (every boundary carries a ~0.025 mm staircase from
the sub-triangle cuts); rms only catches coarse sawtooth.  Circled SHAPE defects (a broken brow end, a brow fused
to a hair lock, jagged teeth) are not raggedness: objects.py catches those by pieces and area.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import savgol_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

_SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))
import meshops  # noqa: E402

RAGGED = {"rms_mm": 0.045, "wiggle": 0.12}     # a boundary above EITHER is ragged
STEP = 0.05                                   # mm, resampling step along a boundary
WINDOW_RMS, SIGMA_WIG = 1.0, 0.30             # mm of arc length
MIN_CHAIN = 1.0                               # mm: shorter chains are reported as fragments, not measured


class Topo:
    """Adjacency of a (sub)mesh, computed once.  ids = the faces of the full mesh this covers (or None = all)."""

    def __init__(self, V, F, ids=None):
        self.ids = None if ids is None else np.asarray(ids, np.int64)
        Fs = np.asarray(F)[self.ids] if self.ids is not None else np.asarray(F)
        if self.ids is not None:                       # compact vertex numbering keeps the sub-problem small
            used, inv = np.unique(Fs, return_inverse=True)
            self.V = np.asarray(V)[used].astype(np.float64)
            self.F = inv.reshape(-1, 3).astype(np.int64)
            self.vmap = used
        else:
            self.V = np.asarray(V, np.float64)
            self.F = Fs.astype(np.int64)
            self.vmap = None
        self.fa, self.fb, self.ev = meshops.face_adjacency(self.F, len(self.V))
        self.normal, self.area = meshops.face_normals_areas(self.V, self.F)
        self.elen = np.linalg.norm(self.V[self.ev[:, 0]] - self.V[self.ev[:, 1]], axis=1)
        self.cen = self.V[self.F].mean(1)

    @property
    def nf(self):
        return len(self.F)

    def dihedral(self):
        """(theta, concave) per interior edge: angle between the two face normals, and whether the edge is a
        valley (concave) seen from outside."""
        n1, n2 = self.normal[self.fa], self.normal[self.fb]
        th = np.arccos(np.clip((n1 * n2).sum(1), -1, 1))
        concave = ((self.cen[self.fb] - self.cen[self.fa]) * n1).sum(1) > 0
        return th, concave


def components(topo, L, group=None):
    """Connected pieces of equal colour (and equal `group`, e.g. person).  -> (component id per face, area per
    component, colour per component)."""
    same = L[topo.fa] == L[topo.fb]
    if group is not None:
        same &= group[topo.fa] == group[topo.fb]
    n, cc = connected_components(coo_matrix((np.ones(int(same.sum()), np.int8), (topo.fa[same], topo.fb[same])),
                                            shape=(topo.nf, topo.nf)), directed=False)
    ca = np.bincount(cc, weights=topo.area, minlength=n)
    col = np.zeros(n, np.int64)
    col[cc] = L
    return cc, ca, col


def pair_edges(topo, L, a, b, mask=None):
    """Interior edges between colour a and colour b (optionally both faces inside `mask`)."""
    la, lb = L[topo.fa], L[topo.fb]
    e = ((la == a) & (lb == b)) | ((la == b) & (lb == a))
    if mask is not None:
        e &= mask[topo.fa] & mask[topo.fb]
    return np.flatnonzero(e)


def _chains(ev, V):
    """Edge soup (k,2 vertex ids) -> list of ordered vertex-id arrays (open polylines and closed loops).

    A walk continues THROUGH junctions and pinch vertices along the straightest unused edge, so a decal staircase
    or a three-colour meeting point does not chop one boundary into fragments."""
    if not len(ev):
        return []
    verts, inv = np.unique(ev, return_inverse=True)
    e = inv.reshape(-1, 2)
    P = V[verts]
    nv = len(verts)
    deg = np.bincount(e.ravel(), minlength=nv)
    order = np.argsort(e.ravel(), kind="stable")
    start = np.r_[0, np.cumsum(deg)]
    inc = order // 2                                   # incident edge ids, grouped by vertex
    used = np.zeros(len(e), bool)
    out = []

    def walk(v0, e0):
        path = [v0]
        v, k = v0, e0
        while True:
            used[k] = True
            pv = v
            v = e[k, 0] if e[k, 1] == v else e[k, 1]
            path.append(v)
            nxt = [j for j in inc[start[v]:start[v + 1]] if not used[j]]
            if not nxt:
                break
            if len(nxt) == 1:
                k = nxt[0]
                continue
            d0 = P[v] - P[pv]
            best, bc = nxt[0], -2.0
            for j in nxt:                               # straightest continuation
                w = e[j, 0] if e[j, 1] == v else e[j, 1]
                d1 = P[w] - P[v]
                c = float(d0 @ d1) / max(float(np.linalg.norm(d0) * np.linalg.norm(d1)), 1e-12)
                if c > bc:
                    best, bc = j, c
            k = best
        return path

    for v in np.flatnonzero(deg == 1):                 # open chains start at free ends
        for k in inc[start[v]:start[v + 1]]:
            if not used[k]:
                out.append(verts[np.array(walk(v, k))])
    for k in range(len(e)):                            # the rest: loops, and branches left at junctions
        if not used[k]:
            out.append(verts[np.array(walk(e[k, 0], k))])
    return out


def _resample(P, closed):
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    s = np.r_[0, np.cumsum(seg)]
    length = float(s[-1])
    n = max(int(length / STEP), 2)
    t = np.linspace(0, length, n, endpoint=not closed)
    Q = np.stack([np.interp(t, s, P[:, k]) for k in range(3)], 1)
    return Q, length


def chain_stats(P, normal, closed):
    """One boundary chain (ordered 3D points, the mean surface normal there) -> length, rms_mm, |turning| and net
    turning (rad) of the lightly smoothed curve."""
    Q, length = _resample(P, closed)
    mode = "wrap" if closed else "nearest"
    win = int(WINDOW_RMS / STEP) | 1
    if len(Q) > win + 2:
        S = savgol_filter(Q, win, 2, axis=0, mode="wrap" if closed else "interp")
        dev = np.linalg.norm(Q - S, axis=1)
    else:
        dev = np.zeros(len(Q))
    k = win // 2
    core = dev if closed or len(dev) <= 2 * k + 2 else dev[k:-k]       # open ends shrink under smoothing
    W = gaussian_filter1d(Q, SIGMA_WIG / STEP, axis=0, mode=mode)
    if closed:
        W = np.r_[W, W[:2]]
    d = np.diff(W, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
    cr = np.cross(d[:-1], d[1:])
    ang = np.arctan2((cr * normal[None]).sum(1), (d[:-1] * d[1:]).sum(1))  # signed turning about the surface normal
    if not closed and len(ang) > 2 * k + 2:
        ang = ang[k:-k]
    return length, float(np.sqrt((core ** 2).mean())) if len(core) else 0.0, float(np.abs(ang).sum()), \
        float(abs(ang.sum()))


def raggedness(topo, L, a, b, mask=None, max_wiggle=None, max_rms=None):
    """Raggedness of the a|b boundary (inside `mask` when given).  -> dict (length_mm, rms_mm, wiggle, chains,
    fragments, ragged).  max_wiggle / max_rms override RAGGED for one boundary (a sculpted zigzag that is wanted)."""
    eid = pair_edges(topo, L, a, b, mask)
    out = {"length_mm": 0.0, "rms_mm": 0.0, "wiggle": 0.0, "chains": 0, "fragments": 0, "ragged": False}
    if not len(eid):
        return out
    ev = topo.ev[eid]
    nrm_e = topo.normal[topo.fa[eid]] + topo.normal[topo.fb[eid]]
    vn = np.zeros((len(topo.V), 3))
    np.add.at(vn, ev[:, 0], nrm_e)
    np.add.at(vn, ev[:, 1], nrm_e)
    tot_len = sq = turn = net = frag_len = 0.0
    for ch in _chains(ev, topo.V):
        closed = len(ch) > 3 and ch[0] == ch[-1]
        P = topo.V[ch[:-1] if closed else ch]
        if closed:
            P = np.r_[P, P[:1]]
        ln = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
        if ln < MIN_CHAIN:
            out["fragments"] += 1
            tot_len += ln
            frag_len += ln
            continue
        n = vn[ch].sum(0)
        n /= max(np.linalg.norm(n), 1e-12)
        length, rms, t_abs, t_net = chain_stats(P, n, closed)
        out["chains"] += 1
        tot_len += length
        sq += rms * rms * length
        turn += t_abs
        net += t_net
    measured = (tot_len - frag_len) if out["chains"] else 0.0
    out["length_mm"] = round(tot_len, 2)
    if out["chains"]:
        out["rms_mm"] = round(float(np.sqrt(sq / measured)), 4)
        out["wiggle"] = round(max(turn - net, 0.0) / measured, 3)
    # a boundary of which a quarter or more is loose bits under MIN_CHAIN is broken into specks: ragged by
    # definition (sub-triangle dust along a decal edge is far below that share and does not count)
    out["fragment_mm"] = round(frag_len, 2)
    frag_heavy = out["fragments"] >= 3 and frag_len > 0.25 * tot_len
    lim_w = RAGGED["wiggle"] if max_wiggle is None else max_wiggle
    lim_r = RAGGED["rms_mm"] if max_rms is None else max_rms
    out["ragged"] = bool(out["rms_mm"] > lim_r or out["wiggle"] > lim_w or frag_heavy)
    return out


def faces_near(V, F, point, radius, cen=None):
    """Face ids whose centroid lies within `radius` mm of `point` (cheap box test first)."""
    p = np.asarray(point, np.float32)
    if cen is None:
        v0 = np.asarray(V)[np.asarray(F)[:, 0]]
        box = np.flatnonzero((np.abs(v0 - p[None]) < radius * 1.5 + 2.0).all(1))
        c = np.asarray(V)[np.asarray(F)[box]].mean(1)
    else:
        box = np.flatnonzero((np.abs(cen - p[None]) < radius).all(1))
        c = cen[box]
    return box[np.linalg.norm(c - p[None], axis=1) <= radius]
