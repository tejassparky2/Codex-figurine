"""edge_lock.py: LOCK every colour edge of a coloured figurine to the clay, with no per-model code.

Owner 2026-12-15: "colors should be perfectly locked perfectly traced ... no leaks no uncolored edges no jagged lines".
Which spool a region gets does not matter here; only where its edge runs.  For every colour boundary, inside a narrow
band (nothing far from an edge can change, protect faces never change):
  1 SNAP + DE-STRAND (graph cut, PyMaxflow alpha-expansion): cutting is cheap along a clay crease (concave
    exp(-(ang/25)^2), convex exp(-(ang/60)^2)) and dear on smooth surface, and moving a face away from its current
    side costs area x distance.  So an edge within --snap mm of a crease jumps onto it, and a strand / rim of colour
    narrower than ~2 x snap on smooth surface is absorbed (a thin band that sits ON a crease survives).
  2 SMOOTH: per colour pair, the signed distance to the edge is heat-smoothed along the surface (--sigma mm) and the
    edge is redrawn at its zero level.  Edge stretches that lie on a crease are pinned (real corners stay sharp); an
    edge never drifts more than --drift mm.
  3 report per colour pair: edge length, share on a crease, roughness before / after.

usage:
  python scripts/auto/edge_lock.py IN.npz OUT.npz [--zone x0,x1,y0,y1,z0,z1] [--band 0.6 --snap 0.17 --sigma 0.3
         --drift 0.25 --crease-deg 18] [--no-snap] [--no-smooth] [--json REPORT.json]
         [--truth GOOD.npz [--faults truth.json --cls leak]]
IN.npz: v, f, l (+ protect, + any per-face key: all are kept).  OUT.npz: the same with new l and `locked` (changed faces).
--truth: REPAIR TEST.  GOOD.npz = the accepted labels on the same faces.  Prints the wrong area before / after; with
--faults (scripts/qa/inject_faults.py truth.json) per injected fault: repaired share, and the COLLATERAL = accepted
paint changed away from every fault.  Run it on GOOD itself to see what the tool would do to an accepted model.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import dijkstra
from scipy.sparse.linalg import cg
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "qa"))
sys.path.insert(0, str(ROOT / "scripts" / "auto"))
import clay_parts as CP  # noqa: E402


class Ctx:
    def __init__(self, P, crease_deg=18.0):
        self.P = P
        E = P.edges(); self.fa, self.fb = E["fa"], E["fb"]; self.ev = E["e"]
        self.el = np.linalg.norm(P.V[self.ev[:, 0]] - P.V[self.ev[:, 1]], axis=1)
        self.mid = (P.V[self.ev[:, 0]] + P.V[self.ev[:, 1]]) / 2
        self.dc = np.linalg.norm(P.cent[self.fa] - P.cent[self.fb], axis=1) + 1e-9
        n = P.normal
        ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", n[self.fa], n[self.fb]), -1, 1)))
        convex = np.einsum("ij,ij->i", P.cent[self.fb] - P.cent[self.fa], n[self.fa]) < 0
        self.cf = np.where(convex, np.exp(-(ang / 60.0) ** 2), np.exp(-(ang / 25.0) ** 2))   # 1 smooth .. 0 crease
        strength, _ = CP.edge_strength(P, 1, 1.5)
        self.crease = strength > crease_deg
        nf = len(P.F)
        self.G = sparse.coo_matrix((np.r_[self.dc, self.dc], (np.r_[self.fa, self.fb], np.r_[self.fb, self.fa])),
                                   shape=(nf, nf)).tocsr()


def band_of(c, L, band):
    """faces within `band` mm (surface) of a colour boundary -> dist, the two labels (a, b) of the nearest boundary."""
    be = L[c.fa] != L[c.fb]
    nf = len(L)
    seeds = np.unique(np.r_[c.fa[be], c.fb[be]])
    other = np.full(nf, -1, np.int64)
    other[c.fa[be]] = L[c.fb[be]]; other[c.fb[be]] = L[c.fa[be]]
    if not len(seeds):
        return np.full(nf, np.inf), other, other, be
    dist, _, src = dijkstra(c.G, directed=False, indices=seeds, limit=band, min_only=True, return_predecessors=True)
    ok = src >= 0
    la = np.full(nf, -1, np.int64); lb = np.full(nf, -1, np.int64)
    la[ok] = L[src[ok]]; lb[ok] = other[src[ok]]
    return dist, la, lb, be


def tex_terms(P, L, dist, idx, protos=3, edge_mm=0.3, scale=20.0, luma=0.5, seed=0):
    """texture evidence per band face and label, in 0..1 (0 = the texture looks like this label).  The prototypes are
    learned from THIS model: k-means of the texture Lab on the faces that carry each label, away from every edge (the
    texture is blurred there).  So a remapped colour (champagne printed gold) needs no table."""
    import colorspace
    lab = colorspace.srgb_to_lab(P.extra["frgb"].astype(np.uint8)).astype(np.float64)
    lab[:, 0] *= luma
    K = int(L.max()) + 1
    rng = np.random.default_rng(seed)
    D = np.full((len(idx), K), 1e3)
    far = ~(np.isfinite(dist) & (dist <= edge_mm))
    for k in range(K):
        m = np.flatnonzero((L == k) & far)
        if len(m) < 50:
            m = np.flatnonzero(L == k)
        if not len(m):
            continue
        X = lab[m[rng.choice(len(m), min(len(m), 40000), replace=False)]]
        cen = X[rng.choice(len(X), min(protos, len(X)), replace=False)]
        for _ in range(8):
            j = ((X[:, None] - cen[None]) ** 2).sum(2).argmin(1)
            for q in range(len(cen)):
                if (j == q).sum() > 5:
                    cen[q] = np.median(X[j == q], 0)
        D[:, k] = np.sqrt(((lab[idx][:, None] - cen[None]) ** 2).sum(2)).min(1)
    return np.clip((D - D.min(1, keepdims=True)) / scale, 0, 1)


def snap_cut(c, L, free, dist, la, lb, band, snap, lam=1.0, passes=3, tex=None, tau=20.0, stay=1.0):
    """alpha-expansion inside the band.  Without texture: staying costs nothing, moving costs area x mu x distance
    from the old edge.  With texture (tex = tex_terms): every label costs area x (tau x texture term + stay if it is
    not the current label), so a leak / halo / strand that the texture contradicts is taken back, and where the
    texture is undecided (its blur at an edge) the crease-weighted edge length decides."""
    import maxflow
    idx = np.flatnonzero(np.isfinite(dist) & (dist <= band))
    if not len(idx):
        return L
    loc = np.full(len(L), -1, np.int64); loc[idx] = np.arange(len(idx))
    ke = (loc[c.fa] >= 0) & (loc[c.fb] >= 0)
    fa, fb = loc[c.fa[ke]], loc[c.fb[ke]]
    w = lam * c.el[ke] * np.maximum(c.cf[ke], 0.02)
    L0 = L[idx]; lab = L0.copy(); n = len(idx); ar = np.arange(n)
    area = c.P.area[idx]
    K = int(L.max()) + 1
    fr = free[idx] & (dist[idx] < band * 0.9)
    BIG = 1e6
    U = np.full((n, K), BIG)
    pair = np.zeros((n, K), bool)
    ok = la[idx] >= 0
    pair[ar[ok], la[idx][ok]] = True
    ok = lb[idx] >= 0
    pair[ar[ok], lb[idx][ok]] = True
    pair &= fr[:, None]
    pair[ar, L0] = True
    if tex is None:
        mu = 2.0 * lam / snap ** 2
        move = area * mu * (dist[idx] + 0.02)
        U[pair] = np.broadcast_to(move[:, None], (n, K))[pair]
        U[ar, L0] = 0.0
    else:
        cost = area[:, None] * (tau * tex + stay)
        U[pair] = cost[pair]
        U[ar, L0] = area * tau * tex[ar, L0]
    cand = np.flatnonzero(pair.any(0))
    for _ in range(passes):
        changed = 0
        for k in cand:
            li, lj = lab[fa], lab[fb]
            A = w * (li != lj); Bc = w * (li != k); Cc = w * (lj != k)
            lin = U[:, k] - U[ar, lab]
            np.add.at(lin, fa, Cc - A); np.add.at(lin, fb, -Cc)
            g = maxflow.Graph[float](n, len(fa)); g.add_nodes(n)
            g.add_edges(fa, fb, np.maximum(Bc + Cc - A, 0), np.zeros(len(fa)))
            g.add_grid_tedges(ar, np.maximum(lin, 0), np.maximum(-lin, 0)); g.maxflow()
            take = g.get_grid_segments(ar) & pair[:, k]
            new = np.where(take, k, lab)
            changed += int((new != lab).sum()); lab = new
        if not changed:
            break
    out = L.copy(); out[idx] = lab
    return out


def tex_trust(c, L, dist, idx, tex, radius=2.5, lo=0.7, hi=0.9, edge_mm=0.3):
    """0..1 per band face: does the CURRENT paint follow the texture around here?  Agreement (texture's best label ==
    the paint) of the faces away from every edge, heat-smoothed over `radius` mm.  Where the paint was DESIGNED (Pixar
    eyes, drawn brows) or the texture is misregistered the agreement is low and the texture gets no say."""
    P = c.P
    far = dist[idx] > edge_mm
    agree = (tex.argmin(1) == L[idx]).astype(np.float64)
    loc = np.full(len(L), -1, np.int64); loc[idx] = np.arange(len(idx))
    ke = (loc[c.fa] >= 0) & (loc[c.fb] >= 0)
    fa, fb = loc[c.fa[ke]], loc[c.fb[ke]]
    wl = c.el[ke] / c.dc[ke]; n = len(idx)
    Lap = sparse.coo_matrix((np.r_[wl, wl, -wl, -wl], (np.r_[fa, fb, fa, fb], np.r_[fa, fb, fb, fa])), shape=(n, n)).tocsr()
    A = P.area[idx] * np.where(far, 1.0, 1e-3)
    M = sparse.diags(A + 1e-12) + (radius ** 2 / 2.0) * Lap
    num, _ = cg(M, A * agree, maxiter=300, rtol=1e-4)
    den, _ = cg(M, A, maxiter=300, rtol=1e-4)
    return np.clip((num / np.maximum(den, 1e-9) - lo) / (hi - lo), 0, 1)


def revert_long(c, L0, L, max_len):
    """a LOCAL anomaly gets fixed; a change that runs on for more than max_len mm is a systematic difference between
    paint and evidence (a design, a registration offset): put those pieces back."""
    ch = L != L0
    if not ch.any():
        return L
    both = ch[c.fa] & ch[c.fb] & (L[c.fa] == L[c.fb])
    from qa_az.core import components
    nc, comp = components(len(L), c.fa[both], c.fb[both])
    idx = np.flatnonzero(ch)
    cid = comp[idx]
    P = c.P
    ext = np.zeros(nc)
    for k in range(3):
        lo = np.full(nc, np.inf); hi = np.full(nc, -np.inf)
        np.minimum.at(lo, cid, P.cent[idx, k]); np.maximum.at(hi, cid, P.cent[idx, k])
        ext = np.maximum(ext, np.where(np.isfinite(lo), hi - lo, 0))
    out = L.copy()
    bad = ext[comp] > max_len
    out[ch & bad] = L0[ch & bad]
    return out


def smooth_pairs(c, L, free, band, sigma, drift, min_len=1.0, pin_mm=0.12):
    P = c.P
    L = L.copy()
    be = L[c.fa] != L[c.fb]
    a_ = np.minimum(L[c.fa[be]], L[c.fb[be]]); b_ = np.maximum(L[c.fa[be]], L[c.fb[be]])
    K = int(L.max()) + 1
    key = a_ * K + b_
    eidx = np.flatnonzero(be)
    for kk in np.unique(key):
        a, b = int(kk // K), int(kk % K)
        e = eidx[key == kk]
        if c.el[e].sum() < min_len:
            continue
        tree = cKDTree(c.mid[e])
        cand = np.flatnonzero((L == a) | (L == b))
        d, j = tree.query(P.cent[cand], distance_upper_bound=band)
        m = np.isfinite(d)
        idx, d, j = cand[m], d[m], j[m]
        if len(idx) < 8:
            continue
        sd = np.where(L[idx] == a, d, -d)
        loc = np.full(len(L), -1, np.int64); loc[idx] = np.arange(len(idx))
        ke = (loc[c.fa] >= 0) & (loc[c.fb] >= 0)
        fa, fb = loc[c.fa[ke]], loc[c.fb[ke]]
        wl = c.el[ke] / c.dc[ke]
        n = len(idx)
        Lap = sparse.coo_matrix((np.r_[wl, wl, -wl, -wl], (np.r_[fa, fb, fa, fb], np.r_[fa, fb, fb, fa])), shape=(n, n)).tocsr()
        A = P.area[idx].copy()
        # pins: the band rim, non-free faces, and faces beside an edge stretch that lies on a clay crease
        pin = (~free[idx]) | (d > band * 0.85)
        ce = e[c.crease[e]]
        if len(ce):
            pin |= np.isfinite(cKDTree(c.mid[ce]).query(P.cent[idx], distance_upper_bound=pin_mm, workers=-1)[0])
        Aw = A * np.where(pin, 1e4, 1.0)
        M = sparse.diags(Aw) + (sigma ** 2 / 2.0) * Lap
        x, _ = cg(M, Aw * sd, x0=sd, maxiter=200, rtol=1e-5)
        mv = (~pin) & (np.abs(sd) <= drift) & (np.sign(x) != np.sign(sd)) & (np.abs(x) > 1e-4)
        L[idx[mv]] = np.where(x[mv] > 0, a, b)
    return L


def roughness(c, L, sigma=0.3, band=0.5):
    """per colour pair: length (mm), share of the length on a crease, and the mean |signed distance - its smoothed
    self| of the faces touching the edge (mm): 0 = a smooth line at print resolution."""
    P = c.P; out = {}
    be = L[c.fa] != L[c.fb]
    if not be.any():
        return out
    K = int(L.max()) + 1
    key = np.minimum(L[c.fa[be]], L[c.fb[be]]) * K + np.maximum(L[c.fa[be]], L[c.fb[be]])
    eidx = np.flatnonzero(be)
    for kk in np.unique(key):
        a, b = int(kk // K), int(kk % K)
        e = eidx[key == kk]
        ln = float(c.el[e].sum())
        if ln < 1.0:
            continue
        tree = cKDTree(c.mid[e])
        cand = np.flatnonzero((L == a) | (L == b))
        d, _ = tree.query(P.cent[cand], distance_upper_bound=band)
        m = np.isfinite(d); idx, d = cand[m], d[m]
        sd = np.where(L[idx] == a, d, -d)
        loc = np.full(len(L), -1, np.int64); loc[idx] = np.arange(len(idx))
        ke = (loc[c.fa] >= 0) & (loc[c.fb] >= 0)
        fa, fb = loc[c.fa[ke]], loc[c.fb[ke]]
        wl = c.el[ke] / c.dc[ke]; n = len(idx)
        Lap = sparse.coo_matrix((np.r_[wl, wl, -wl, -wl], (np.r_[fa, fb, fa, fb], np.r_[fa, fb, fb, fa])), shape=(n, n)).tocsr()
        A = P.area[idx]
        x, _ = cg(sparse.diags(A) + (sigma ** 2 / 2.0) * Lap, A * sd, x0=sd, maxiter=100, rtol=1e-4)
        rim = d < 0.08
        out[f"{a}|{b}"] = dict(length_mm=ln, on_crease=float(c.el[e][c.crease[e]].sum() / ln),
                               rough_mm=float(np.abs(x[rim] - sd[rim]).mean()) if rim.any() else 0.0,
                               flipped_share=float((np.sign(x[rim]) != np.sign(sd[rim])).mean()) if rim.any() else 0.0)
    return out


def edge_lock(P, protect=None, zone=None, band=0.6, snap=0.17, sigma=0.3, drift=0.25, crease_deg=18.0, do_snap=True,
              do_smooth=True, log=print, use_tex=None, tex_band=1.6, tau=20.0, stay=1.0, trust=False, max_len=0.0):
    t0 = time.time()
    c = Ctx(P, crease_deg)
    L0 = P.L.copy()
    free = np.ones(len(L0), bool)
    if protect is not None:
        free &= ~protect
    if zone is not None:
        z = np.asarray(zone, float).reshape(3, 2)
        free &= ((P.cent >= z[:, 0]) & (P.cent <= z[:, 1])).all(1)
    L = L0
    use_tex = ("frgb" in P.extra) if use_tex is None else (use_tex and "frgb" in P.extra)
    if do_snap:
        tb = tex_band if use_tex else band
        dist, la, lb, _ = band_of(c, L, tb)
        tex = None
        if use_tex:
            idx = np.flatnonzero(np.isfinite(dist) & (dist <= tb))
            tex = tex_terms(P, L, dist, idx)
            if trust:
                tr = tex_trust(c, L, dist, idx, tex)
                tex = tex * tr[:, None]
                log(f"  texture trust: mean {tr.mean():.2f}, trusted (> 0.5) {float((tr > 0.5).mean()):.2f} of the band")
        L = snap_cut(c, L, free, dist, la, lb, tb, snap, tex=tex, tau=tau, stay=stay)
        if max_len:
            Lr = revert_long(c, L0, L, max_len)
            log(f"  long pieces put back: {P.area[Lr != L].sum():.2f} mm2")
            L = Lr
        log(f"  snap + de-strand: {int((L != L0).sum())} faces, {P.area[L != L0].sum():.2f} mm2, {time.time() - t0:.1f} s")
    if do_smooth:
        L1 = L
        L = smooth_pairs(c, L, free, band, sigma, drift)
        log(f"  smooth: {int((L != L1).sum())} faces, {P.area[L != L1].sum():.2f} mm2, {time.time() - t0:.1f} s")
    return L, c


def repair_report(P, L_in, L_out, L_true, faults=None, zone=None, tol=0.5, c=None, print_tol=0.2):
    A = P.area
    m = np.ones(len(A), bool)
    if zone is not None:
        z = np.asarray(zone, float).reshape(3, 2)
        m = ((P.cent >= z[:, 0]) & (P.cent <= z[:, 1])).all(1)
    rep = dict(wrong_before_mm2=float(A[m & (L_in != L_true)].sum()), wrong_after_mm2=float(A[m & (L_out != L_true)].sum()),
               changed_mm2=float(A[L_in != L_out].sum()))
    if c is not None:
        # PRINT-RESOLUTION view (owner: only faults a 0.4 mm nozzle prints count): a face that differs from the
        # accepted paint but lies within print_tol mm of the accepted edge is an edge shift nobody can see.
        dt = band_of(c, L_true, print_tol)[0]
        deep = m & ~(np.isfinite(dt) & (dt <= print_tol))
        rep["print_tol_mm"] = print_tol
        rep["wrong_before_printable_mm2"] = float(A[deep & (L_in != L_true)].sum())
        rep["wrong_after_printable_mm2"] = float(A[deep & (L_out != L_true)].sum())
        rep["damage_printable_mm2"] = float(A[deep & (L_out != L_true) & (L_in == L_true)].sum())
    if faults:
        tree = cKDTree(P.cent)
        nearf = np.zeros(len(A), bool); rows = []
        for f in faults:
            ff = np.asarray(f["faces"], np.int64)
            nb = np.asarray(tree.query_ball_point(f["at"], f["radius"] + tol), np.int64)
            nearf[nb] = True
            a0 = A[ff].sum(); left = A[ff][L_out[ff] != L_true[ff]].sum()
            extra = A[nb][(L_out[nb] != L_true[nb]) & (L_in[nb] == L_true[nb])].sum()
            rows.append(dict(area_mm2=float(a0), left_mm2=float(left), repaired=float(1 - left / max(a0, 1e-9)),
                             new_wrong_near_mm2=float(extra), size=f.get("size")))
        rep["faults"] = rows
        rep["fault_mm2"] = float(sum(r["area_mm2"] for r in rows)); rep["fault_left_mm2"] = float(sum(r["left_mm2"] for r in rows))
        rep["repaired_share"] = 1 - rep["fault_left_mm2"] / max(rep["fault_mm2"], 1e-9)
        rep["faults_fixed_ge_80"] = int(sum(r["repaired"] >= 0.8 for r in rows)); rep["n_faults"] = len(rows)
        rep["collateral_mm2"] = float(A[m & ~nearf & (L_out != L_true) & (L_in == L_true)].sum())
        rep["collateral_near_mm2"] = float(sum(r["new_wrong_near_mm2"] for r in rows))
    else:
        rep["collateral_mm2"] = float(A[m & (L_out != L_true) & (L_in == L_true)].sum())
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inp"); ap.add_argument("out")
    ap.add_argument("--zone"); ap.add_argument("--band", type=float, default=0.6)
    ap.add_argument("--snap", type=float, default=0.17, help="an edge within this distance of a crease jumps onto it")
    ap.add_argument("--sigma", type=float, default=0.3); ap.add_argument("--drift", type=float, default=0.25)
    ap.add_argument("--crease-deg", type=float, default=18.0)
    ap.add_argument("--no-snap", action="store_true"); ap.add_argument("--no-smooth", action="store_true")
    ap.add_argument("--no-tex", action="store_true", help="ignore the per-face texture (frgb) even when the input has it")
    ap.add_argument("--tex-band", type=float, default=1.6, help="with texture: faces this far from an edge may change")
    ap.add_argument("--tau", type=float, default=20.0, help="weight of the texture evidence (per mm2; edge length = 1 per mm)")
    ap.add_argument("--stay", type=float, default=1.0, help="cost per mm2 of leaving the current colour")
    ap.add_argument("--trust", action="store_true", help="texture evidence only where the paint already follows the texture")
    ap.add_argument("--max-len", type=float, default=0.0, help="put back changed pieces longer than this (mm); 0 = off")
    ap.add_argument("--no-protect", action="store_true", help="ignore the input's protect mask")
    ap.add_argument("--truth"); ap.add_argument("--faults"); ap.add_argument("--cls")
    ap.add_argument("--json"); ap.add_argument("--dry", action="store_true", help="report only, write no OUT.npz")
    a = ap.parse_args(argv)
    P = CP.load_part(a.inp)
    zone = [float(x) for x in a.zone.split(",")] if a.zone else None
    prot = P.extra["protect"].astype(bool) if ("protect" in P.extra and not a.no_protect) else None
    L, c = edge_lock(P, prot, zone, a.band, a.snap, a.sigma, a.drift, a.crease_deg, not a.no_snap, not a.no_smooth,
                      use_tex=False if a.no_tex else None, tex_band=a.tex_band, tau=a.tau, stay=a.stay, trust=a.trust,
                      max_len=a.max_len)
    rep = dict(inp=str(a.inp), faces=int(len(P.F)), changed_faces=int((L != P.L).sum()), changed_mm2=float(P.area[L != P.L].sum()),
               params=dict(band=a.band, snap=a.snap, sigma=a.sigma, drift=a.drift, crease_deg=a.crease_deg))
    if a.truth:
        Lt = np.load(a.truth)["l"].astype(np.int64)
        faults = None
        if a.faults:
            faults = json.loads(Path(a.faults).read_text())["classes"][a.cls]["faults"]
        r = repair_report(P, P.L, L, Lt, faults, zone, c=c)
        rep["repair"] = {k: v for k, v in r.items() if k != "faults"}; rep["repair_faults"] = r.get("faults")
        s = f"  REPAIR: wrong {r['wrong_before_mm2']:.2f} -> {r['wrong_after_mm2']:.2f} mm2"
        s += (f" (printable, > {r['print_tol_mm']} mm from the accepted edge: {r['wrong_before_printable_mm2']:.2f} -> "
              f"{r['wrong_after_printable_mm2']:.2f}, new damage {r['damage_printable_mm2']:.2f})")
        if faults:
            s += (f"; faults repaired {r['repaired_share']:.2f} of the area, {r['faults_fixed_ge_80']}/{r['n_faults']} "
                  f"fixed >= 80 %; collateral {r['collateral_mm2']:.2f} mm2 away + {r['collateral_near_mm2']:.2f} near")
        else:
            s += f"; collateral (accepted paint changed) {r['collateral_mm2']:.2f} mm2"
        print(s)
    if a.json:
        Path(a.json).write_text(json.dumps(rep, indent=1))
    if not a.dry:
        z = np.load(a.inp, allow_pickle=False)
        keep = {k: z[k] for k in z.files}
        lk = [k for k in z.files if k.lower() == "l"][0]
        keep[lk] = L.astype(z[lk].dtype); keep["locked"] = L != P.L
        np.savez_compressed(a.out, **keep)
    return 0


if __name__ == "__main__":
    sys.exit(main())
