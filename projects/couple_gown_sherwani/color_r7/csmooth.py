"""Round 7: a DESIGNED smooth line along an existing two-colour boundary, view-free (wraps round temples, jaws, arms).

  1. chains of mesh edges between colours a and b whose both faces may change (pipeline.boundary._chains);
     keep the chains the caller selects (long ones passing near anchor points);
  2. each chain resampled every 0.02 mm and smoothed along its arc length (Gaussian, sigma mm); open chains are pinned
     at their ends (the smoothing ramps in over `ramp` mm), so they still meet whatever fixed thing they end on;
  3. the smoothed curve is put back on the surface (tangent plane of the nearest vertex);
  4. per vertex within `band` mm of the old chain: signed distance to the smoothed curve measured across it, in the
     surface (s = (v - q) . (t x n)); conforming cut along s = 0 (cut.split, watertight); faces of the band take a
     (s > 0) or b (s < 0).
The cut surface is the ruled surface of the smoothed curve and the surface normal, so seen from the surface the edge is
the smoothed curve (r6.B1's one designed plane, generalised to a curve).  Protected / cap faces never change.
smooth_line(d, may, a, b, sigma, ...) -> d, info"""
import warnings
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
import r6, cut
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline import boundary as B

STEP = 0.02


def resample(P, closed, step=STEP):
    if closed and np.linalg.norm(P[0] - P[-1]) > 1e-9:
        P = np.r_[P, P[:1]]
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    s = np.r_[0, np.cumsum(seg)]; ln = float(s[-1])
    n = max(int(ln / step), 3)
    t = np.linspace(0, ln, n, endpoint=not closed)
    return np.stack([np.interp(t, s, P[:, k]) for k in range(3)], 1), t, ln


def get_chains(V, F, L, may, a, b):
    ids = np.flatnonzero(may)
    topo = B.Topo(V, F, ids)
    eid = B.pair_edges(topo, L[ids].astype(np.int64), a, b)
    if not len(eid):
        return [], topo, eid
    ev = topo.ev[eid]
    out = []
    for ch in B._chains(ev, topo.V):
        closed = len(ch) > 3 and ch[0] == ch[-1]
        P = topo.V[ch]
        out.append(dict(P=P, closed=closed, length=float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()),
                        vid=topo.vmap[ch]))
    return out, topo, eid


def cut_artefacts(V, F, L, changed, region, labels, max_mm2, keep, log=print):
    """same-label pieces in `region` smaller than max_mm2 that contain a face the cut relabelled (`changed`) take the
    label they share the most border edges with (a smoothed curve that pinches a narrow neck of one colour leaves a
    piece behind: r7 bride neck, 0.69 mm2 skin cut off in the hair).  Pieces the cut did not touch stay."""
    L = L.copy(); _, ar = r6.normals(V, F)
    idx = np.flatnonzero(region)
    if not len(idx):
        return L, 0
    fa, fb = r6.adjacency(F[idx]); Ls = L[idx]
    same = Ls[fa] == Ls[fb]
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    g = coo_matrix((np.ones(same.sum(), bool), (fa[same], fb[same])), shape=(len(idx), len(idx)))
    n, comp = connected_components(g, directed=False)
    area = np.bincount(comp, ar[idx], n)
    lab_of = np.zeros(n, np.int64); lab_of[comp] = Ls
    hit = np.zeros(n, bool); hit[np.unique(comp[changed[idx]])] = True
    small = (area < max_mm2) & hit & np.isin(lab_of, labels)
    small[np.unique(comp[keep[idx]])] = False
    if not small.any():
        return L, 0
    diff = ~same
    c1 = np.r_[comp[fa[diff]], comp[fb[diff]]]; l2 = np.r_[Ls[fb[diff]], Ls[fa[diff]]]
    m = small[c1]; c1 = c1[m]; l2 = l2[m]
    pk = c1 * 64 + l2; up, cnt2 = np.unique(pk, return_counts=True)
    cc = up // 64; ll = up % 64
    o = np.lexsort((-cnt2, cc)); cc = cc[o]; ll = ll[o]
    first = np.r_[True, cc[1:] != cc[:-1]]
    newlab = np.full(n, -1, np.int64); newlab[cc[first]] = ll[first]
    ch = newlab[comp] >= 0
    L[idx[ch]] = newlab[comp][ch]
    k = int(small.sum())
    log(f"    cut artefacts: {k} piece(s), {float(area[small].sum()):.3f} mm2 relabelled")
    return L, k


def smooth_line(d, may, a, b, sigma=0.5, band=0.45, ramp=None, select=None, min_len=2.0, speck=0.02, log=print,
                name="", max_dev=None, keep_prot=True, fixed=None, artefact=None):
    """may: faces allowed to change (labels a / b only are used); select(chain dict) -> bool.
    fixed: faces that never change (default: the protect mask); the protect array itself is carried unchanged.
    artefact: pieces < artefact mm2 holding a face the cut relabelled go to their neighbour label (cut_artefacts)."""
    V, F, L = d["v"], d["f"], d["l"]
    ramp = 2.5 * sigma if ramp is None else ramp
    fixed = d["protect"] if fixed is None else fixed
    may = may & np.isin(L, [a, b]) & ~d["cap"]
    if keep_prot:
        may &= ~fixed
    chains, topo, eid = get_chains(V, F, L, may, a, b)
    chains = [c for c in chains if c["length"] >= min_len and (select is None or select(c))]
    if not chains:
        log(f"    {name} csmooth: no chain"); return d, dict(chains=0)
    vn = r6.vertex_normals(V, F)
    vids = np.unique(F[may])
    tv = cKDTree(V[vids])
    # boundary edges: their a-face centroid (for the side sign)
    cen = V[F].mean(1)
    fa_g = topo.ids[topo.fa[eid]]; fb_g = topo.ids[topo.fb[eid]]
    a_face = np.where(L[fa_g] == a, fa_g, fb_g); b_face = np.where(L[fa_g] == a, fb_g, fa_g)
    emid = (topo.V[topo.ev[eid, 0]] + topo.V[topo.ev[eid, 1]]) / 2
    G_all, W_all, ok_all, Q_all, dev_all, info_ch = [], [], [], [], [], []
    for c in chains:
        Q, t, ln = resample(c["P"], c["closed"])
        k = sigma / STEP
        G = gaussian_filter1d(Q, k, axis=0, mode="wrap" if c["closed"] else "nearest")
        if not c["closed"]:
            e = np.minimum(t, ln - t)
            w = np.clip(e / ramp, 0, 1); w = w * w * (3 - 2 * w)
            G = Q + w[:, None] * (G - Q)
        # back onto the surface
        _, j = tv.query(G); vv = vids[j]
        nn = vn[vv]
        G = G - ((G - V[vv]) * nn).sum(1)[:, None] * nn
        Nn = gaussian_filter1d(nn, k, axis=0, mode="wrap" if c["closed"] else "nearest")
        T = np.gradient(G, axis=0)
        if c["closed"]:
            T = np.roll(G, -1, 0) - np.roll(G, 1, 0)
        T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-12)
        W = np.cross(T, Nn); W /= np.maximum(np.linalg.norm(W, axis=1, keepdims=True), 1e-12)
        # side: a-face centroids near this chain are on the +W side
        te = cKDTree(G)
        dq, jq = te.query(emid, distance_upper_bound=0.15)
        m = np.isfinite(dq)
        sa = ((cen[a_face[m]] - G[jq[m]]) * W[jq[m]]).sum(1); sb = ((cen[b_face[m]] - G[jq[m]]) * W[jq[m]]).sum(1)
        sg = 1.0 if np.mean(sa) - np.mean(sb) >= 0 else -1.0
        okc = np.ones(len(G), bool)
        if not c["closed"]:
            ne = max(2, int(0.06 / STEP))
            okc[:ne] = False; okc[-ne:] = False
        dev = np.linalg.norm(G - Q, axis=1)
        G_all.append(G); W_all.append(W * sg); ok_all.append(okc); Q_all.append(Q); dev_all.append(dev)
        info_ch.append(dict(length=round(ln, 2), closed=bool(c["closed"]), max_dev=round(float(dev.max()), 3),
                            mid=np.round(Q[len(Q) // 2], 2).tolist()))
    G = np.concatenate(G_all); W = np.concatenate(W_all); okS = np.concatenate(ok_all); Q = np.concatenate(Q_all)
    dmax = float(np.concatenate(dev_all).max())
    bd = max(band, dmax + 0.15)
    if max_dev is not None and dmax > max_dev:
        log(f"    {name} csmooth: max deviation {dmax:.3f} > {max_dev}: skipped"); return d, dict(chains=len(chains), skipped=True)
    # field on vertices of may faces within bd of the old chain
    dq, _ = cKDTree(Q).query(V[vids], distance_upper_bound=bd)
    inb = vids[np.isfinite(dq)]
    _, j = cKDTree(G).query(V[inb])
    s = np.full(len(V), np.nan)
    good = okS[j]
    s[inb[good]] = ((V[inb[good]] - G[j[good]]) * W[j[good]]).sum(1)
    nf0 = len(F)
    V2, F2, arrs, ncut = cut.split(V, F, s, [L, d["cap"], d["src"], d["protect"], may, fixed])
    L2, cap2, src2, prot2, may2, fix2 = arrs
    s2 = np.full(len(V2), np.nan); s2[:len(V)] = s; s2[len(V):] = 0.0
    sv = s2[F2]; fin = np.isfinite(sv).all(1) & may2
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        ms = np.where(fin, sv.mean(1), 0)
    old = L2.copy(); L2 = L2.copy()
    L2[fin & (ms > 0)] = a; L2[fin & (ms < 0)] = b
    _, ar = r6.normals(V2, F2)
    to_a = float(ar[(old == b) & (L2 == a)].sum()); to_b = float(ar[(old == a) & (L2 == b)].sum())
    d2 = dict(d); d2.update(v=V2, f=F2, l=L2, cap=cap2, src=src2, protect=prot2)
    if speck:
        reg = may2.copy()
        L3 = r6.clean_specks(V2, F2, L2, reg, [a, b], speck, keep=fix2 | cap2, log=log)
        d2["l"] = L3
    if artefact:
        L3, nart = cut_artefacts(V2, F2, d2["l"], d2["l"] != old, may2, [a, b], artefact, fix2 | cap2, log=log)
        d2["l"] = L3
    info = dict(chains=info_ch, band=round(bd, 3), cut_faces=int(ncut), faces_added=len(F2) - nf0,
                to_a_mm2=round(to_a, 4), to_b_mm2=round(to_b, 4))
    log(f"    {name} csmooth sigma {sigma}: {len(chains)} chain(s) {[c['length'] for c in info_ch]} mm, max dev "
        f"{dmax:.3f} mm, +{len(F2) - nf0} faces, {to_a:.3f} mm2 -> a, {to_b:.3f} mm2 -> b")
    return d2, info


def near_anchors(anchors, tol=1.0, min_len=3.0):
    A = np.asarray(anchors, float)
    def sel(c):
        if c["length"] < min_len:
            return False
        dd, _ = cKDTree(c["P"]).query(A)
        return bool((dd < tol).any())
    return sel
