"""qa_az mesh checks: everything that needs only the coloured mesh (no renders, no slicer).

  topology      2 faces per edge, consistent winding, no degenerate faces, body count            (Gemini #1)
  labels        every face has a valid filament label                                              (Gemini #2)
  islands       edge-connected same-colour pieces < 0.5 mm2 (specks, pinholes)                     (Gemini #3)
  thin          geodesic opening r: strands / spikes narrower than 2r, and necks (a region that
                splits into two when eroded by r)                                                  (Gemini #3)
  roughness     every colour boundary polyline: local quadratic fit over 0.4 mm in the surface
                frame, residual p95 and zig-zag reversals / mm                                     (Gemini #5)
  contacts      forbidden label (or semantic) pairs sharing an edge                                (Gemini #9)
  eyes          sclera pairs: iris area / opening height / gaze / catchlight side L vs R, lash width (#8, #4)
  regression    labels changed vs a previously accepted round outside the edit zones               (Gemini #14)
"""
from __future__ import annotations

import math

import numpy as np
from numba import njit
from scipy import sparse
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

from .core import Finding, components, in_zones


def _lum(hexs):
    out = []
    for h in hexs:
        h = h.lstrip("#")
        r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        out.append(0.2126 * r + 0.7152 * g + 0.0722 * b)
    return np.array(out)


def contrast(P, a, b):
    lum = _lum(P.pal.hexes + ["#808080"] * 40)
    return abs(lum[min(a, len(lum) - 1)] - lum[min(b, len(lum) - 1)])


# ------------------------------------------------------------------------------------------------ topology / labels
def check_topology(P, cfg):
    E = P.edges()
    degen = int((P.area < 1e-10).sum())
    nb, _ = components(len(P.F), E["fa"], E["fb"])
    m = dict(open_edges=E["n_open"], nonmanifold_edges=E["n_nonman"], winding_flips=E["wind_bad"],
             degenerate_faces=degen, bodies=int(nb), faces=len(P.F), area_mm2=round(float(P.area.sum()), 1))
    bad = E["n_open"] + E["n_nonman"] + E["wind_bad"]
    fs = []
    status = "PASS" if bad == 0 else "FAIL"
    if degen:
        m["note"] = "degenerate faces are reported, not failed (the conforming cut leaves slivers by design)"
    if nb > cfg.get("max_bodies", 1):
        status = "FAIL" if status == "FAIL" else "WARN"
    return status, m, fs


def check_labels(P, cfg):
    n = len(P.pal.names)
    bad = (P.L < 0) | (P.L >= n)
    used = np.bincount(np.clip(P.L, 0, None), P.area, minlength=n)
    m = dict(invalid_faces=int(bad.sum()), palette=P.pal.names,
             area_by_label={P.lname(i): round(float(a), 2) for i, a in enumerate(used) if a > 0})
    fs = []
    if bad.any():
        c = P.cent[bad].mean(0)
        fs.append(Finding("labels", "invalid label", c.tolist(), float(bad.sum()), 0, "faces", 3.0))
    return ("PASS" if not bad.any() else "FAIL"), m, fs


# ------------------------------------------------------------------------------------------------ islands
def _comp_stats(P, comp, nc, sel):
    """for components in sel (bool over nc): centroid, normal, surrounding label (longest shared edge)."""
    ids = np.flatnonzero(sel); remap = -np.ones(nc, np.int64); remap[ids] = np.arange(len(ids))
    k = len(ids)
    fm = remap[comp] >= 0
    r = remap[comp[fm]]
    A = P.area[fm]
    cen = np.zeros((k, 3)); nrm = np.zeros((k, 3)); aa = np.zeros(k)
    np.add.at(cen, r, P.cent[fm] * A[:, None]); np.add.at(nrm, r, P.normal[fm] * A[:, None]); np.add.at(aa, r, A)
    cen /= np.maximum(aa, 1e-15)[:, None]
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-15)
    e, fa, fb, ln = P.boundary()
    nl = max(len(P.pal.names), int(P.L.max()) + 1)
    acc = np.zeros(k * nl)
    for x, y in ((fa, fb), (fb, fa)):
        rr = remap[comp[x]]; ok = rr >= 0
        np.add.at(acc, rr[ok] * nl + P.L[y[ok]], ln[ok])
    acc = acc.reshape(k, nl)
    return ids, cen, nrm, acc.argmax(1), acc.sum(1)


def check_islands(P, cfg, declared=()):
    thr = cfg.get("island_mm2", 0.5)
    E = P.edges(); same = P.L[E["fa"]] == P.L[E["fb"]]
    nc, comp = components(len(P.F), E["fa"][same], E["fb"][same])
    carea = np.bincount(comp, P.area, nc)
    clab = np.zeros(nc, np.int64); clab[comp] = P.L
    small = carea < thr
    fs = []
    if small.any():
        ids, cen, nrm, sur, per = _comp_stats(P, comp, nc, small)
        dec = in_zones(cen, declared) if declared else np.zeros(len(ids), bool)
        for i, c in enumerate(ids):
            if dec[i]:
                continue
            a = float(carea[c]); lab, s = int(clab[c]), int(sur[i])
            con = contrast(P, lab, s)
            sev = (0.4 + math.sqrt(a / thr)) * (0.3 + con)
            fs.append(Finding("islands", f"speck {P.lname(lab)} in {P.lname(s)}", cen[i].tolist(), a, thr, "mm2",
                              sev, True, nrm[i].tolist(), dict(mm2=round(a, 4), label=lab, around=s)))
    m = dict(components=int(nc), islands=len(fs), islands_mm2=round(sum(f.value for f in fs), 3),
             declared_skipped=int(small.sum()) - len(fs))
    P._comp = (nc, comp, carea, clab)
    return ("PASS" if not fs else "FAIL"), m, fs


# ------------------------------------------------------------------------------------------------ thin parts
def _boundary_dist(P, limit):
    """surface distance (face-centroid graph) from every face to the nearest colour boundary, inside its own colour."""
    E = P.edges(); fa, fb = E["fa"], E["fb"]
    same = P.L[fa] == P.L[fb]
    n = len(P.F)
    d0 = np.full(n, np.inf)
    eb = E["e"][~same]
    A, B = P.V[eb[:, 0]], P.V[eb[:, 1]]
    ab = B - A; abn = np.maximum((ab * ab).sum(1), 1e-18)
    for side in (fa[~same], fb[~same]):
        c = P.cent[side]
        t = np.clip(((c - A) * ab).sum(1) / abn, 0, 1)
        d = np.linalg.norm(c - (A + t[:, None] * ab), axis=1)
        np.minimum.at(d0, side, d)
    G = P.same_label_graph()
    src = np.flatnonzero(np.isfinite(d0))
    G = sparse.bmat([[G, sparse.coo_matrix((d0[src], (src, np.zeros(len(src), int))), shape=(n, 1))],
                     [None, sparse.coo_matrix((1, 1))]], format="csr")
    d = dijkstra(G, directed=False, indices=n, limit=limit)
    return d[:n], G


def check_thin(P, cfg, declared=()):
    r = cfg.get("thin_r", 0.15)                # erosion radius: parts narrower than 2r are thin
    amin = cfg.get("strand_mm2", 0.02)
    lmin = cfg.get("strand_len", 0.3)
    piece_min = cfg.get("neck_piece_mm2", 0.25)
    if not hasattr(P, "_comp"):
        check_islands(P, cfg, declared)
    d, G = _boundary_dist(P, limit=r * 4 + 0.5)
    n = len(P.F)
    core = d >= r
    # opening: faces within r (+ half a triangle) of the core
    tol = 0.5 * float(np.median(np.sqrt(P.area * 2)))
    src = np.flatnonzero(core)
    if len(src):
        G0 = G[:n, :n]
        d2, _, srcs = dijkstra(G0, directed=False, indices=src, limit=r + tol + 0.05, min_only=True,
                               return_predecessors=True)
    else:
        d2 = np.full(n, np.inf); srcs = -np.ones(n, np.int64)
    covered = d2 <= r + tol
    thin = ~covered
    E = P.edges(); fa, fb = E["fa"], E["fb"]
    same = P.L[fa] == P.L[fb]
    fs = []
    # strands / spikes: connected thin pieces
    tt = same & thin[fa] & thin[fb]
    nc, comp = components(n, fa[tt], fb[tt])
    comp = np.where(thin, comp, -1)
    sel = comp >= 0
    ca = np.bincount(comp[sel], P.area[sel], nc)
    big = np.flatnonzero(ca >= amin)
    if len(big):
        island_c = None
        if hasattr(P, "_comp"):
            island_c = P._comp  # islands are reported by the islands check; skip thin pieces that are whole islands
        mm = np.isin(comp, big)
        fsel = np.flatnonzero(mm)
        order = np.argsort(comp[fsel]); fsel = fsel[order]
        cs = comp[fsel]
        st = np.flatnonzero(np.r_[True, cs[1:] != cs[:-1]]); en = np.r_[st[1:], len(cs)]
        for s0, e0 in zip(st, en):
            ff = fsel[s0:e0]
            pts = P.cent[ff]
            ext = float(np.linalg.norm(pts.max(0) - pts.min(0)))
            if ext < lmin:
                continue
            lab = int(P.L[ff[0]])
            if island_c is not None:
                ncc, ccomp, carea, _ = island_c
                if carea[ccomp[ff[0]]] < cfg.get("island_mm2", 0.5):
                    continue
            w = float(2 * np.nanmax(np.where(np.isfinite(d[ff]), d[ff], 0)))
            a = float(P.area[ff].sum())
            c = (pts * P.area[ff, None]).sum(0) / a
            if declared and in_zones(c, declared)[0]:
                continue
            nr = (P.normal[ff] * P.area[ff, None]).sum(0); nr /= max(np.linalg.norm(nr), 1e-12)
            sev = (0.5 + min(a / 0.2, 2.0)) * (0.3 + _lum_contrast_with_neighbours(P, ff))
            fs.append(Finding("thin", f"strand {P.lname(lab)}", c.tolist(), w, 2 * r, "mm wide", sev, True, nr.tolist(),
                              dict(mm2=round(a, 4), length=round(ext, 2), label=lab)))
    # necks: covered faces whose nearest core face lies in another core piece
    nk = 0
    if len(src):
        cc = same & core[fa] & core[fb]
        npc, pc = components(n, fa[cc], fb[cc])
        parea = np.bincount(pc[core], P.area[core], npc)
        piece = np.where(srcs >= 0, pc[np.clip(srcs, 0, None)], -1)
        okp = (piece >= 0) & (parea[np.clip(piece, 0, None)] >= piece_min)
        ne = same & covered[fa] & covered[fb] & okp[fa] & okp[fb] & (piece[fa] != piece[fb])
        if ne.any():
            ff = np.unique(np.r_[fa[ne], fb[ne]])
            k, lab2 = components(n, fa[ne], fb[ne])
            groups = {}
            for f_ in ff:
                groups.setdefault(lab2[f_], []).append(f_)
            for g in groups.values():
                g = np.array(g)
                c = P.cent[g].mean(0)
                if declared and in_zones(c, declared)[0]:
                    continue
                w = float(2 * np.max(np.where(np.isfinite(d[g]), d[g], 0)))
                lab = int(P.L[g[0]])
                nr = P.normal[g].mean(0); nr /= max(np.linalg.norm(nr), 1e-12)
                fs.append(Finding("thin", f"neck {P.lname(lab)}", c.tolist(), w, 2 * r, "mm wide",
                                  0.8 + (2 * r - w) / (2 * r), cfg.get("neck_fail", False), nr.tolist(), dict(label=lab)))
                nk += 1
    m = dict(erosion_r=r, strands=len(fs) - nk, necks=nk, thin_faces=int(thin.sum()))
    P._bdist = d
    fail = any(f.fail for f in fs)
    return ("FAIL" if fail else ("WARN" if fs else "PASS")), m, fs


def _lum_contrast_with_neighbours(P, ff):
    lab = int(P.L[ff[0]])
    E = P.edges()
    s = set(ff.tolist())
    # cheap: compare with the most common other label in a 0.5 mm ball
    idx = P.tree().query_ball_point(P.cent[ff].mean(0), 0.6)
    oth = P.L[idx]; oth = oth[oth != lab]
    if not len(oth):
        return 0.3
    return contrast(P, lab, int(np.bincount(oth).argmax()))


# ------------------------------------------------------------------------------------------------ boundary roughness
@njit(cache=True)
def _chains(e0, e1, nvl):
    ne = len(e0)
    deg = np.zeros(nvl, np.int64)
    for k in range(ne):
        deg[e0[k]] += 1; deg[e1[k]] += 1
    ptr = np.zeros(nvl + 1, np.int64)
    for v in range(nvl):
        ptr[v + 1] = ptr[v] + deg[v]
    fill = ptr[:-1].copy()
    adj = np.zeros(2 * ne, np.int64)
    for k in range(ne):
        adj[fill[e0[k]]] = k; fill[e0[k]] += 1
        adj[fill[e1[k]]] = k; fill[e1[k]] += 1
    used = np.zeros(ne, np.bool_)
    out = np.zeros(ne * 2 + 2 * ne, np.int64)
    starts = np.zeros(ne + 1, np.int64)
    no = 0; nc = 0
    for pas in range(2):
        for v0 in range(nvl):
            if pas == 0 and deg[v0] == 2:
                continue
            for q in range(ptr[v0], ptr[v0 + 1]):
                k = adj[q]
                if used[k]:
                    continue
                starts[nc] = no; nc += 1
                out[no] = v0; no += 1
                v = v0
                while True:
                    used[k] = True
                    w = e1[k] if e0[k] == v else e0[k]
                    out[no] = w; no += 1
                    if deg[w] != 2 or w == v0:
                        break
                    nk = -1
                    for qq in range(ptr[w], ptr[w + 1]):
                        if not used[adj[qq]]:
                            nk = adj[qq]; break
                    if nk < 0:
                        break
                    v = w; k = nk
    starts[nc] = no
    return out[:no], starts[:nc + 1]


@njit(cache=True)
def _residuals(Pc, Nc, s, h, eps):
    n = len(s)
    res = np.full(n, np.nan)
    sgn = np.zeros(n, np.int64)
    lo = 0; hi = 0
    for i in range(n):
        if s[i] - s[0] < h or s[n - 1] - s[i] < h:
            continue
        while s[i] - s[lo] > h:
            lo += 1
        while hi + 1 < n and s[hi + 1] - s[i] <= h:
            hi += 1
        if hi - lo < 4:
            continue
        t = Pc[hi] - Pc[lo]
        tn = math.sqrt(t[0] ** 2 + t[1] ** 2 + t[2] ** 2)
        if tn < 1e-9:
            continue
        t = t / tn
        nn = Nc[i]
        lat = np.array([nn[1] * t[2] - nn[2] * t[1], nn[2] * t[0] - nn[0] * t[2], nn[0] * t[1] - nn[1] * t[0]])
        ln = math.sqrt(lat[0] ** 2 + lat[1] ** 2 + lat[2] ** 2)
        if ln < 1e-9:
            continue
        lat = lat / ln
        # quadratic fit y = a + b x + c x^2 over the window, and straight-line fits on each half (corner test)
        S = np.zeros((3, 3)); R = np.zeros(3)
        m = hi - lo + 1
        xs = np.zeros(m); ys = np.zeros(m)
        for j in range(lo, hi + 1):
            d = Pc[j] - Pc[i]
            x = d[0] * t[0] + d[1] * t[1] + d[2] * t[2]
            y = d[0] * lat[0] + d[1] * lat[1] + d[2] * lat[2]
            xs[j - lo] = x; ys[j - lo] = y
            f0 = 1.0; f1 = x; f2 = x * x
            S[0, 0] += 1; S[0, 1] += f1; S[0, 2] += f2; S[1, 1] += f2; S[1, 2] += f1 * f2; S[2, 2] += f2 * f2
            R[0] += y; R[1] += y * f1; R[2] += y * f2
        S[1, 0] = S[0, 1]; S[2, 0] = S[0, 2]; S[2, 1] = S[1, 2]
        det = np.linalg.det(S)
        if abs(det) < 1e-18:
            continue
        coef = np.linalg.solve(S, R)
        a = coef[0]
        # corner test: two straight halves meeting at an angle > 40 deg with small residuals = a designed corner
        ci = i - lo
        corner = False
        if ci >= 2 and m - ci >= 3:
            ok = True; ang = np.zeros(2); rr = np.zeros(2)
            for hh in range(2):
                a0 = 0 if hh == 0 else ci; a1 = ci + 1 if hh == 0 else m
                xm = 0.0; ym = 0.0; k = a1 - a0
                for j in range(a0, a1):
                    xm += xs[j]; ym += ys[j]
                xm /= k; ym /= k
                sxx = 0.0; sxy = 0.0
                for j in range(a0, a1):
                    sxx += (xs[j] - xm) ** 2; sxy += (xs[j] - xm) * (ys[j] - ym)
                if sxx < 1e-12:
                    ok = False; break
                b = sxy / sxx
                ang[hh] = math.atan(b)
                e = 0.0
                for j in range(a0, a1):
                    e += (ys[j] - ym - b * (xs[j] - xm)) ** 2
                rr[hh] = math.sqrt(e / k)
            if ok and abs(ang[0] - ang[1]) > math.radians(40) and rr[0] < 0.4 * eps * 4 and rr[1] < 0.4 * eps * 4:
                corner = True
        if corner:
            continue
        res[i] = abs(a)
        if abs(a) > eps:
            sgn[i] = 1 if a > 0 else -1
    return res, sgn


def check_roughness(P, cfg, declared=()):
    thr = cfg.get("rough_p95_mm", 0.03)
    h = cfg.get("rough_window_mm", 0.4) / 2
    eps = cfg.get("rough_eps_mm", 0.008)
    zz_max = cfg.get("zigzag_per_mm", 2.0)
    minrun = cfg.get("rough_min_run_mm", 0.25)
    piece = cfg.get("rough_piece_mm", 1.5)
    relaxed = set(tuple(sorted(x)) for x in cfg.get("rough_relaxed_pairs", []))
    e, fa, fb, ln = P.boundary()
    la, lb = P.L[fa], P.L[fb]
    lo_, hi_ = np.minimum(la, lb), np.maximum(la, lb)
    vn = P.vertex_normals()
    fs = []
    tot_len = 0.0; rough_len = 0.0; allres = []
    per_pair = {}
    for pa, pb in sorted(set(zip(lo_.tolist(), hi_.tolist()))):
        m = (lo_ == pa) & (hi_ == pb)
        ee = e[m]
        uv, inv = np.unique(ee.ravel(), return_inverse=True)
        inv = inv.reshape(-1, 2)
        verts, st = _chains(inv[:, 0].astype(np.int64), inv[:, 1].astype(np.int64), len(uv))
        names = (P.lname(pa), P.lname(pb))
        rel = tuple(sorted(names)) in relaxed
        t_ = thr * (2 if rel else 1)
        pr_len = 0.0; pr_rough = 0.0
        for c in range(len(st) - 1):
            vv = uv[verts[st[c]:st[c + 1]]]
            if len(vv) < 6:
                continue
            Pc = P.V[vv]
            seg = np.linalg.norm(np.diff(Pc, axis=0), axis=1)
            s = np.r_[0, np.cumsum(seg)]
            L = s[-1]
            pr_len += L
            if L < 2 * h + 0.1:
                continue
            # resample every 0.025 mm so a 0.4 mm window always holds ~17 samples (coarse meshes too)
            sr = np.arange(0, L, cfg.get("rough_step_mm", 0.025))
            Pc = np.stack([np.interp(sr, s, Pc[:, k]) for k in range(3)], 1)
            near_v = np.clip(np.searchsorted(s, sr), 0, len(vv) - 1)
            Nc = vn[vv[near_v]]
            s = sr
            res, sgn = _residuals(Pc, Nc, s, h, eps)
            ok = np.isfinite(res)
            if not ok.any():
                continue
            allres.append(res[ok])
            # zig-zag: sign reversals of the residual per mm over a 1 mm window
            nz = np.flatnonzero(sgn != 0)
            chg = np.zeros(len(s))
            if len(nz) > 1:
                flipi = nz[1:][sgn[nz[1:]] != sgn[nz[:-1]]]
                chg[flipi] = 1
            cs = np.r_[0, np.cumsum(chg)]
            lo_i = np.searchsorted(s, s - 0.5); hi_i = np.searchsorted(s, s + 0.5, side="right")
            dens = (cs[hi_i] - cs[lo_i]) / np.maximum(s[np.clip(hi_i - 1, 0, len(s) - 1)] - s[lo_i], 0.2)
            bad = ok & ((res > t_) | ((dens > zz_max) & (res > t_ / 2)))
            if not bad.any():
                continue
            # runs of bad samples (gaps < 0.2 mm bridged)
            bi = np.flatnonzero(bad)
            br = np.flatnonzero(np.diff(s[bi]) > 0.2)
            rs = np.r_[0, br + 1]; re_ = np.r_[br + 1, len(bi)]
            for a0, a1 in zip(rs, re_):
                idx = bi[a0:a1]
                s0, s1 = s[idx[0]], s[idx[-1]]
                if s1 - s0 < minrun and res[idx].max() < 2 * t_:
                    continue
                npieces = max(1, int(math.ceil((s1 - s0) / piece)))
                for p_ in range(npieces):
                    q0 = s0 + (s1 - s0) * p_ / npieces; q1 = s0 + (s1 - s0) * (p_ + 1) / npieces
                    sub = idx[(s[idx] >= q0 - 1e-9) & (s[idx] <= q1 + 1e-9)]
                    if not len(sub):
                        continue
                    win = (s >= q0 - h) & (s <= q1 + h)
                    sg = sgn[win]; sg = sg[sg != 0]
                    rev = int((sg[1:] != sg[:-1]).sum()) if len(sg) > 1 else 0
                    span = max(q1 - q0 + 2 * h, 0.4)
                    p95 = float(np.percentile(res[sub], 95))
                    c3 = Pc[sub].mean(0)
                    if declared and in_zones(c3, declared)[0]:
                        continue
                    pr_rough += q1 - q0
                    con = contrast(P, pa, pb)
                    sev = (p95 / t_) * (0.3 + con) * min(1.0 + (q1 - q0), 2.5)
                    nr = Nc[sub].mean(0); nr /= max(np.linalg.norm(nr), 1e-12)
                    fs.append(Finding("roughness", f"jagged edge {names[0]}|{names[1]}", c3.tolist(), p95, t_, "mm",
                                      sev, True, nr.tolist(),
                                      dict(run_mm=round(float(q1 - q0), 2), max_mm=round(float(res[sub].max()), 3),
                                           reversals_per_mm=round(rev / span, 2))))
        tot_len += pr_len; rough_len += pr_rough
        per_pair[f"{names[0]}|{names[1]}"] = dict(length_mm=round(pr_len, 1), rough_mm=round(pr_rough, 1))
    allres = np.concatenate(allres) if allres else np.zeros(1)
    m = dict(boundary_mm=round(tot_len, 1), rough_mm=round(rough_len, 1),
             residual_p50=round(float(np.percentile(allres, 50)), 4),
             residual_p95=round(float(np.percentile(allres, 95)), 4), runs=len(fs), per_pair=per_pair)
    return ("PASS" if not fs else "FAIL"), m, fs


# ------------------------------------------------------------------------------------------------ contacts
def check_contacts(P, cfg, declared=()):
    pairs = cfg.get("forbidden_contacts", [])
    sem = P.extra.get(cfg.get("semantic_key", "sem"))
    if sem is not None and cfg.get("semantic_names"):
        names = cfg["semantic_names"]; lab = sem.astype(np.int64)
    else:
        names = P.pal.names; lab = P.L
    if not pairs:
        return "SKIP", dict(note="no forbidden_contacts in the config"), []
    nm = {n: i for i, n in enumerate(names)}
    e, fa, fb, ln = P.boundary() if sem is None else _sem_boundary(P, lab)
    a, b = lab[fa], lab[fb]
    fs = []; tot = {}
    for pa, pb in pairs:
        if pa not in nm or pb not in nm:
            continue
        ia, ib = nm[pa], nm[pb]
        m = ((a == ia) & (b == ib)) | ((a == ib) & (b == ia))
        if not m.any():
            continue
        mids = (P.V[e[m, 0]] + P.V[e[m, 1]]) / 2
        L_ = ln[m]
        keep = ~in_zones(mids, declared) if declared else np.ones(len(mids), bool)
        mids, L_ = mids[keep], L_[keep]
        if not len(mids):
            continue
        tot[f"{pa}|{pb}"] = round(float(L_.sum()), 3)
        t = cKDTree(mids); pr = t.query_pairs(0.5, output_type="ndarray")
        nc, cl = components(len(mids), pr[:, 0] if len(pr) else np.zeros(0, int), pr[:, 1] if len(pr) else np.zeros(0, int))
        for c in range(nc):
            k = cl == c
            fs.append(Finding("contacts", f"forbidden contact {pa}|{pb}", mids[k].mean(0).tolist(), float(L_[k].sum()),
                              0.0, "mm", 1.5 + float(L_[k].sum()), True, None, dict(pair=[pa, pb])))
    return ("PASS" if not fs else "FAIL"), dict(shared_mm=tot, pairs=pairs), fs


def _sem_boundary(P, lab):
    E = P.edges(); m = lab[E["fa"]] != lab[E["fb"]]
    e = E["e"][m]
    return e, E["fa"][m], E["fb"][m], np.linalg.norm(P.V[e[:, 0]] - P.V[e[:, 1]], axis=1)


# ------------------------------------------------------------------------------------------------ eyes
def find_eyes(P, cfg):
    """eyes = clusters of white components (the iris splits a sclera into pieces) of 0.3-40 mm2 within 2.5 mm of each
    other, total 0.8-40 mm2, with a black share of their border; paired by size, height and facing."""
    W = P.pal.idx(cfg.get("white", "white")); K = P.pal.idx(cfg.get("black", "black"))
    if W is None or K is None:
        return []
    if not hasattr(P, "_comp"):
        check_islands(P, cfg)
    nc, comp, carea, clab = P._comp
    cand = np.flatnonzero((clab == W) & (carea >= 0.05) & (carea <= cfg.get("sclera_max_mm2", 40)))
    if len(cand) < 2:
        return []
    sel = np.zeros(nc, bool); sel[cand] = True
    ids, cen, nrm, sur, per = _comp_stats(P, comp, nc, sel)
    e, fa, fb, ln = P.boundary()
    remap = -np.ones(nc, np.int64); remap[ids] = np.arange(len(ids))
    blk = np.zeros(len(ids)); tot = np.zeros(len(ids))
    for x, y in ((fa, fb), (fb, fa)):
        r = remap[comp[x]]; ok = r >= 0
        np.add.at(tot, r[ok], ln[ok]); np.add.at(blk, r[ok], ln[ok] * (P.L[y[ok]] == K))
    # cluster the pieces: two pieces belong to one eye when their nearest faces are < eye_gap_mm apart (the iris)
    rng = np.random.default_rng(0)
    samp, own = [], []
    for k, c in enumerate(ids):
        ff = np.flatnonzero(comp == c)
        if len(ff) > 300:
            ff = rng.choice(ff, 300, replace=False)
        samp.append(P.cent[ff]); own.append(np.full(len(ff), k))
    samp = np.vstack(samp); own = np.concatenate(own)
    pr = cKDTree(samp).query_pairs(cfg.get("eye_gap_mm", 3.0), output_type="ndarray")
    pr = pr[own[pr[:, 0]] != own[pr[:, 1]]] if len(pr) else pr
    ncl, cl = components(len(ids), own[pr[:, 0]] if len(pr) else np.zeros(0, int),
                         own[pr[:, 1]] if len(pr) else np.zeros(0, int))
    eyes = []
    for k in range(ncl):
        m = cl == k
        A = carea[ids[m]]
        if not (cfg.get("sclera_min_mm2", 0.8) <= A.sum() <= cfg.get("sclera_max_mm2", 40)):
            continue
        share = blk[m].sum() / max(tot[m].sum(), 1e-9)
        if share < cfg.get("sclera_black_share", 0.25) or share > 0.97:
            continue
        c = (cen[m] * A[:, None]).sum(0) / A.sum()
        n = (nrm[m] * A[:, None]).sum(0); n /= max(np.linalg.norm(n), 1e-9)
        eyes.append((ids[m], c, n, float(A.sum())))
    cands = []
    for i in range(len(eyes)):
        for j in range(i + 1, len(eyes)):
            d = np.linalg.norm(eyes[i][1] - eyes[j][1])
            if not (3 < d < 45):
                continue
            ratio = max(eyes[i][3], eyes[j][3]) / min(eyes[i][3], eyes[j][3])
            dz = abs(eyes[i][1][2] - eyes[j][1][2])
            if ratio > 3 or dz > 0.4 * d or np.dot(eyes[i][2], eyes[j][2]) < 0.2:
                continue
            cands.append((ratio + dz / d, i, j))
    used = set(); pairs = []
    for _, i, j in sorted(cands):
        if i in used or j in used:
            continue
        used |= {i, j}
        pairs.append((eyes[i][0], eyes[j][0], eyes[i][1], eyes[j][1], eyes[i][2], eyes[j][2]))
    return pairs


def _eye_measure(P, comp, c_ids, frame, K, W, cmin=0.03):
    o, right, up, nrm = frame
    fw = np.flatnonzero(np.isin(comp, c_ids))
    c0 = (P.cent[fw] * P.area[fw, None]).sum(0) / P.area[fw].sum()
    idx = np.array(P.tree().query_ball_point(c0, 4.5))
    xy = np.stack([(P.cent[idx] - o) @ right, (P.cent[idx] - o) @ up], 1)
    w2 = np.stack([(P.cent[fw] - o) @ right, (P.cent[fw] - o) @ up], 1)
    from scipy.spatial import ConvexHull, Delaunay
    try:
        hull = Delaunay(w2[ConvexHull(w2).vertices])
    except Exception:
        return None
    inside = hull.find_simplex(xy) >= 0
    near = np.abs((P.cent[idx] - c0) @ nrm) < 2.5
    iris = idx[inside & near & (P.L[idx] == K)]
    white_in = idx[inside & near & (P.L[idx] == W)]
    A = P.area
    open_f = np.r_[iris, white_in]
    if not len(iris) or not len(open_f):
        return None
    pxy = lambda f: np.stack([(P.cent[f] - o) @ right, (P.cent[f] - o) @ up], 1)
    oxy, ixy = pxy(open_f), pxy(iris)
    oc = (oxy * A[open_f, None]).sum(0) / A[open_f].sum()
    ic = (ixy * A[iris, None]).sum(0) / A[iris].sum()
    width = np.ptp(oxy[:, 0]); height = np.ptp(oxy[:, 1])
    nc, comp_all, carea, clab = P._comp
    # catchlights: small white pieces whose centre is inside the iris's own hull
    catch = []
    try:
        ih = Delaunay(ixy[ConvexHull(ixy).vertices])
        for c in np.unique(comp_all[white_in]):
            if carea[c] > 0.5 * A[iris].sum() or carea[c] < cmin:
                continue
            ff = np.flatnonzero(comp_all == c)
            cxy = pxy(ff).mean(0)
            r_iris = math.sqrt(A[iris].sum() / math.pi)
            # a designed catchlight sits well inside the iris (RULES 4.9: +0.42R/+0.42R); sclera slivers at the rim
            if ih.find_simplex(cxy[None])[0] >= 0 and np.linalg.norm(cxy - ic) < 0.8 * r_iris:
                catch.append(((cxy - ic).tolist(), float(carea[c])))
    except Exception:
        pass
    return dict(open_area=float(A[open_f].sum()), iris_area=float(A[iris].sum()), width=float(width),
                height=float(height), gaze=((ic - oc) / max(width / 2, 1e-6)).tolist(), centre=c0.tolist(), catch=catch)


def check_eyes(P, cfg, declared=()):
    pairs = find_eyes(P, cfg)
    if not pairs:
        return "SKIP", dict(note="no sclera pair found (white clusters 0.8-40 mm2 with a black border share)"), []
    K = P.pal.idx(cfg.get("black", "black")); W = P.pal.idx(cfg.get("white", "white"))
    nc, comp, carea, clab = P._comp
    fs = []; ms = []
    for a, b, ca, cb, na, nb in pairs:
        right = cb - ca; right /= np.linalg.norm(right)
        nrm = na + nb; nrm -= right * (nrm @ right); nrm /= max(np.linalg.norm(nrm), 1e-9)
        up = np.cross(nrm, right)
        if up[2] < 0:
            up = -up
        o = (ca + cb) / 2
        fr = (o, right, up, nrm)
        cm = cfg.get("catch_min_mm2", 0.03)
        ea, eb = _eye_measure(P, comp, a, fr, K, W, cm), _eye_measure(P, comp, b, fr, K, W, cm)
        if ea is None or eb is None:
            continue
        iris_diff = abs(ea["iris_area"] - eb["iris_area"]) / max((ea["iris_area"] + eb["iris_area"]) / 2, 1e-9)
        h_diff = abs(ea["height"] - eb["height"])
        ga = [math.degrees(math.asin(max(-1, min(1, g)))) for g in (ea["gaze"][0], eb["gaze"][0])]
        gv = [math.degrees(math.asin(max(-1, min(1, g)))) for g in (ea["gaze"][1], eb["gaze"][1])]
        div = abs(ga[0] - ga[1]); divv = abs(gv[0] - gv[1])
        m = dict(centre=np.round(o, 2).tolist(), iris_mm2=[round(ea["iris_area"], 3), round(eb["iris_area"], 3)],
                 opening_mm2=[round(ea["open_area"], 3), round(eb["open_area"], 3)],
                 opening_h=[round(ea["height"], 3), round(eb["height"], 3)], gaze_deg=[round(x, 1) for x in ga],
                 gaze_v_deg=[round(x, 1) for x in gv], iris_diff=round(iris_diff, 3), height_diff=round(h_diff, 3),
                 divergence_deg=round(div, 1), catchlights=[len(ea["catch"]), len(eb["catch"])])
        ms.append(m)
        nr = nrm.tolist()
        # [warn, fail] limits; calibrated on the cgs rounds the owner accepted (r8: height diff 0.20 / 0.23 mm,
        # iris diff 0.07 / 0.10, vertical gaze divergence 3.4 deg were never circled)
        for kind, val, key, dflt, unit in (("iris size L vs R", iris_diff, "eye_iris_diff", [0.08, 0.15], "rel"),
                                           ("opening height L vs R", h_diff, "eye_height_diff", [0.15, 0.35], "mm"),
                                           ("gaze differs L vs R", max(div, divv), "eye_gaze_deg", [3.0, 5.0], "deg")):
            lim = cfg.get(key, dflt)
            lim = lim if isinstance(lim, (list, tuple)) else [lim, lim]
            if val > lim[0]:
                fs.append(Finding("eyes", kind, o.tolist(), val, lim[1], unit, 1 + val / lim[1], val > lim[1], nr, m))
        # catchlights >= 0.03 mm2 (a printable dot) inside 0.8 R of the iris centre; the biggest one must sit on the
        # same side in both eyes (FAIL, owner r4 "both pupil white dot should be looking same side"); a count
        # difference only warns (a lid-clipped iris moves its centroid: r8 bride, accepted, measured [2, 0])
        ca_, cb_ = sorted(ea["catch"], key=lambda c: -c[1]), sorted(eb["catch"], key=lambda c: -c[1])
        if len(ca_) != len(cb_) or (ca_ and cb_ and np.sign(ca_[0][0][0]) != np.sign(cb_[0][0][0])):
            side_bad = bool(ca_ and cb_ and np.sign(ca_[0][0][0]) != np.sign(cb_[0][0][0]))
            fs.append(Finding("eyes", "catchlight side differs" if side_bad else "catchlight count differs", o.tolist(),
                              float(abs(len(ca_) - len(cb_)) or 1), 0, "", 2.0, side_bad, nr, m))
        lw = _lash_width(P, cfg, fr, [a, b])
        m["lash_width"] = lw
        lo_, hi_ = cfg.get("lash_mm", [0.35, 0.55])
        for side, w in zip(("A", "B"), lw):
            if w and (w["median"] < lo_ or w["median"] > hi_ or w["p05"] < cfg.get("lash_min_mm", 0.3)):
                fs.append(Finding("eyes", f"lash width {side}", w["at"], w["median"], lo_ if w["median"] < hi_ else hi_,
                                  "mm", 1.2, cfg.get("lash_fail", False), nr, w))
    return ("FAIL" if any(f.fail for f in fs) else ("WARN" if fs else "PASS")), dict(pairs=ms), fs


def _lash_width(P, cfg, fr, sclera_sets):
    o, right, up, nrm = fr
    K = P.pal.idx(cfg.get("black", "black")); W = P.pal.idx(cfg.get("white", "white"))
    S = P.pal.idx(cfg.get("skin", "skin"))
    if S is None:
        return [None, None]
    nc, comp, carea, clab = P._comp
    E = P.edges(); fa, fb = E["fa"], E["fb"]
    out = []
    for cids in sclera_sets:
        fw = np.flatnonzero(np.isin(comp, cids))
        c0 = P.cent[fw].mean(0)
        idx = np.array(P.tree().query_ball_point(c0, 3.5))
        sub = idx[P.L[idx] == K]
        if len(sub) < 10:
            out.append(None); continue
        mask = np.zeros(len(P.F), bool); mask[sub] = True
        G = P.same_label_graph(mask=mask)
        res = []
        for tgt in (W, S):
            m = (mask[fa] & (P.L[fb] == tgt)) | (mask[fb] & (P.L[fa] == tgt))
            src = np.unique(np.where(mask[fa[m]], fa[m], fb[m]))
            if not len(src):
                res.append(None); break
            res.append(dijkstra(G, directed=False, indices=src, min_only=True, limit=1.5))
        if len(res) < 2 or any(r is None for r in res):
            out.append(None); continue
        dw, ds = res
        with np.errstate(invalid="ignore"):
            ok = np.isfinite(dw[sub]) & np.isfinite(ds[sub]) & (np.abs(dw[sub] - ds[sub]) < 0.06) & \
                (((P.cent[sub] - c0) @ up) > 0)
        med = sub[ok]
        if len(med) < 5:
            out.append(None); continue
        w = dw[med] + ds[med]
        out.append(dict(median=round(float(np.median(w)), 3), p05=round(float(np.percentile(w, 5)), 3),
                        n=int(len(med)), at=P.cent[med].mean(0).round(3).tolist()))
    return out


# ------------------------------------------------------------------------------------------------ regression
def check_regression(P, cfg, accepted, zones=()):
    """labels on the accepted round vs now, by area-weighted probes on the accepted surface (face + barycentric)."""
    A = accepted
    rng = np.random.default_rng(0)
    n = min(cfg.get("regress_probes", 200000), len(A.F) * 2)
    f = rng.choice(len(A.F), n, p=A.area / A.area.sum())
    u = rng.random((n, 2)); flip = u.sum(1) > 1; u[flip] = 1 - u[flip]
    T = A.V[A.F[f]]
    X = T[:, 0] + u[:, :1] * (T[:, 1] - T[:, 0]) + u[:, 1:] * (T[:, 2] - T[:, 0])
    la = A.L[f]
    if len(A.F) == len(P.F) and np.array_equal(A.F, P.F) and np.allclose(A.V, P.V):
        lb = P.L[f]; dist = np.zeros(n)
    else:
        dist, j = P.tree().query(X, k=3)
        lb3 = P.L[j]
        lb = np.where((lb3[:, 0] == la) | (lb3[:, 1] == la) | (lb3[:, 2] == la), la, lb3[:, 0])
        dist = dist[:, 0]
    moved = dist > cfg.get("regress_move_mm", 0.3)
    ch = (la != lb) & ~moved
    if zones:
        ch &= ~in_zones(X, zones)
    per = A.area.sum() / n
    fs = []
    if ch.any():
        Xc = X[ch]
        t = cKDTree(Xc); pr = t.query_pairs(0.4, output_type="ndarray")
        nc, cl = components(len(Xc), pr[:, 0] if len(pr) else np.zeros(0, int), pr[:, 1] if len(pr) else np.zeros(0, int))
        cnt = np.bincount(cl)
        for c in np.flatnonzero(cnt * per >= cfg.get("regress_min_mm2", 0.05)):
            k = cl == c
            fr_, to_ = np.bincount(la[ch][k]).argmax(), np.bincount(lb[ch][k]).argmax()
            fs.append(Finding("regression", f"changed {P.lname(fr_)}->{P.lname(to_)}", Xc[k].mean(0).tolist(),
                              float(cnt[c] * per), cfg.get("regress_min_mm2", 0.05), "mm2", 1.0 + cnt[c] * per, True,
                              None, dict(mm2=round(float(cnt[c] * per), 3))))
    m = dict(probes=n, changed_mm2=round(float(ch.sum() * per), 3), geometry_moved_mm2=round(float(moved.sum() * per), 2),
             edit_zones=len(zones))
    return ("PASS" if not fs else "FAIL"), m, fs
