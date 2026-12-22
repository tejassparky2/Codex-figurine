"""edge_cut.py: make colour edges smooth by CUTTING the triangles along a smoothed line (experimental, reusable).

Why: a colour edge that follows triangle sides is stair-stepped (sawtooth) wherever the designed line crosses the
triangles.  The cleanest edges on record came from a signed-distance field + a conforming cut (docs/perfect_colour/
DEEP_READ_2026-12-15.md: notches 81 -> 0, wiggle .267 -> .101).  This tool does that for ANY colour pair, in 3D, with no
camera: per pair a|b
  1 signed distance of every face to the a|b edge inside a band (+ on a, - on b)
  2 smooth it on the mesh (heat equation, sigma mm); faces beside a clay crease are pinned: an edge on a crease stays
  3 the zero line of the smoothed field is cut into the triangles (pipeline/conforming_cut.split: watertight, weld-safe)
  4 faces within --drift mm of the old edge take the side of the new line
Only faces marked free may change (default: everything not in `protect`; --near REF.npz = only near faces whose label
differs from REF; --zone box).  Output has more faces: `parent` maps each face to the input face.

usage: python scripts/auto/edge_cut.py IN.npz OUT.npz [--near REF.npz] [--reach 1.0] [--zone x0,x1,y0,y1,z0,z1]
       [--sigma 0.25] [--drift 0.35] [--band 0.7] [--pairs skin:black,...] --palette "skin=#..,..."   (palette only with --pairs)
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "qa"))
sys.path.insert(0, str(ROOT / "scripts" / "auto"))


def _fields(c, L, free, band, sigma, pairs=None, min_len=1.0, pin_mm=0.12):
    """per colour pair: (a, b, face idx, signed distance, smoothed field, pinned)"""
    import speed
    P = c.P
    be = L[c.fa] != L[c.fb]
    a_ = np.minimum(L[c.fa[be]], L[c.fb[be]]); b_ = np.maximum(L[c.fa[be]], L[c.fb[be]])
    K = int(L.max()) + 1
    key = a_ * K + b_
    eidx = np.flatnonzero(be)
    out = []
    for kk in np.unique(key):
        a, b = int(kk // K), int(kk % K)
        if pairs is not None and (a, b) not in pairs:
            continue
        e = eidx[key == kk]
        e = e[free[c.fa[e]] | free[c.fb[e]]]
        if len(e) == 0 or c.el[e].sum() < min_len:
            continue
        cand = np.flatnonzero((L == a) | (L == b))
        d, _ = cKDTree(c.mid[e]).query(P.cent[cand], distance_upper_bound=band, workers=-1)
        m = np.isfinite(d)
        idx, d = cand[m], d[m]
        if len(idx) < 8:
            continue
        sd = np.where(L[idx] == a, d, -d)
        loc = np.full(len(L), -1, np.int64); loc[idx] = np.arange(len(idx))
        ke = (loc[c.fa] >= 0) & (loc[c.fb] >= 0)
        fa, fb = loc[c.fa[ke]], loc[c.fb[ke]]
        wl = c.el[ke] / c.dc[ke]
        n = len(idx)
        Lap = sparse.coo_matrix((np.r_[wl, wl, -wl, -wl], (np.r_[fa, fb, fa, fb], np.r_[fa, fb, fb, fa])), shape=(n, n)).tocsr()
        pin = (~free[idx]) | (d > band * 0.85)
        ce = e[c.crease[e]]
        if len(ce):
            pin |= np.isfinite(cKDTree(c.mid[ce]).query(P.cent[idx], distance_upper_bound=pin_mm, workers=-1)[0])
        Aw = P.area[idx] * np.where(pin, 1e4, 1.0)
        M = (sparse.diags(Aw) + (sigma ** 2 / 2.0) * Lap).tocsr()
        x = speed.solve_spd(M, Aw * sd, x0=sd, maxiter=200, rtol=1e-5)
        out.append((a, b, idx, sd, np.asarray(x, np.float64), pin))
    return out


def cut_smooth(V, F, L, free, sigma=0.25, drift=0.35, band=0.7, pairs=None, crease_deg=18.0, valley_k0=0.6, valley_sigma=0.12, log=print, cover=None):
    """-> V2, F2, L2, parent (index into F).  Faces outside `free` never change colour.
    cover(a, b) -> mm: how far colour a reaches past the edge into b (negative: b into a); a raised dark part then covers its whole foot."""
    import edge_lock as ELK
    from pipeline import conforming_cut as CC
    from qa_az.core import Part
    P = Part(V, F, L)
    c = ELK.Ctx(P, crease_deg)
    if valley_k0:                                   # an edge that lies in a clay valley stays there (clay_snap put it there)
        import clay_lines as CL
        ke = CL.curvature(P, valley_sigma)[1]
        if len(ke) == len(c.crease):
            c.crease = c.crease | (ke < -valley_k0)
    fl = _fields(c, L, free, band, sigma, pairs)
    nv = len(V)
    V2, F2, L2 = V, F, L.copy()
    parent = np.arange(len(F))
    moved_mm2 = 0.0; ncut = 0
    for a, b, idx, sd, x, pin in fl:
        if cover is not None:
            x = x + float(cover(a, b))
        # face field -> vertex field (area weighted), nan away from the band
        num = np.zeros(nv); den = np.zeros(nv)
        w = P.area[idx]
        for k in range(3):
            np.add.at(num, F[idx, k], w * x); np.add.at(den, F[idx, k], w)
        s = np.full(len(V2), np.nan); ok = den > 0
        s[:nv][ok] = num[ok] / den[ok]
        may = np.zeros(len(F), bool); may[idx[(~pin) & (np.abs(sd) <= drift)]] = True
        # vertices that touch a face that may not move are not cut through
        hold = np.zeros(nv, bool); hold[F[idx[pin]].ravel()] = True
        s0 = s.copy(); s[:nv][hold] = np.nan
        V3, F3, (L3, par3), n = CC.split(V2, F2, s, [L2, parent])
        s3 = np.concatenate([s0, np.zeros(len(V3) - len(V2))])       # new vertices lie on the zero line
        fs = np.nanmean(s3[F3], axis=1)
        sel = may[par3] & np.isin(L3, (a, b)) & np.isfinite(fs) & (np.abs(fs) > 1e-6)
        new = np.where(fs > 0, a, b)
        ch = sel & (new != L3)
        if ch.any():
            tri = V3[F3[ch]]
            moved_mm2 += float(np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1).sum() / 2)
        L3 = np.where(sel, new, L3)
        V2, F2, L2, parent = V3, F3, L3, par3; ncut += n
    log(f"  edge_cut: {len(fl)} colour pairs, {ncut} triangles cut, {moved_mm2:.2f} mm2 changed side, faces {len(F)} -> {len(F2)}")
    return V2, F2, L2, parent


def cut_region(V, F, L, free, margin=2.0, **kw):
    """the same on a crop round the free faces, spliced back (fast on big meshes; the crop rim is never cut)."""
    idx = np.flatnonzero(free)
    if not len(idx):
        return V, F, L.copy(), np.arange(len(F))
    cent = V[F].mean(1)
    lo, hi = cent[idx].min(0) - margin, cent[idx].max(0) + margin
    box = np.flatnonzero(((cent >= lo) & (cent <= hi)).all(1))
    vid, inv = np.unique(F[box].ravel(), return_inverse=True)
    Fq = inv.reshape(-1, 3)
    # faces at the rim of the crop stay as they are (their neighbours outside are not cut)
    rim_v = np.zeros(len(V), bool); out = np.ones(len(F), bool); out[box] = False; rim_v[F[out].ravel()] = True
    fq = free[box] & ~rim_v[F[box]].any(1)
    Vq, Fq2, Lq, parq = cut_smooth(V[vid], Fq, L[box], fq, **kw)
    nvq = len(vid)
    gmap = np.concatenate([vid, len(V) + np.arange(len(Vq) - nvq)])
    V2 = np.concatenate([V, Vq[nvq:]])
    F2 = np.concatenate([F[out], gmap[Fq2]])
    L2 = np.concatenate([L[out], Lq])
    parent = np.concatenate([np.flatnonzero(out), box[parq]])
    return V2, F2, L2, parent


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inp"); ap.add_argument("out")
    ap.add_argument("--near"); ap.add_argument("--reach", type=float, default=1.0); ap.add_argument("--zone")
    ap.add_argument("--sigma", type=float, default=0.25); ap.add_argument("--drift", type=float, default=0.35)
    ap.add_argument("--band", type=float, default=0.7); ap.add_argument("--pairs"); ap.add_argument("--palette")
    ap.add_argument("--no-protect", action="store_true")
    a = ap.parse_args(argv)
    t0 = time.time()
    z = dict(np.load(a.inp))
    V, F, L = z["v"].astype(np.float64), z["f"].astype(np.int64), z["l"].astype(np.int64)
    cent = V[F].mean(1)
    free = np.ones(len(F), bool)
    if "protect" in z and not a.no_protect:
        free &= ~z["protect"].astype(bool)
    if a.zone:
        q = np.array([float(x) for x in a.zone.split(",")]).reshape(3, 2)
        free &= ((cent >= q[:, 0]) & (cent <= q[:, 1])).all(1)
    if a.near:
        ch = np.flatnonzero(np.load(a.near)["l"].astype(np.int64) != L)
        free &= np.isfinite(cKDTree(cent[ch]).query(cent, distance_upper_bound=a.reach)[0]) if len(ch) else False
    pairs = None
    if a.pairs:
        from qa_az.core import Palette
        nm = list(Palette.parse(a.palette).names)
        pairs = {tuple(sorted((nm.index(x), nm.index(y)))) for x, y in (p.split(":") for p in a.pairs.split(","))}
    V2, F2, L2, par = cut_region(V, F, L, free, sigma=a.sigma, drift=a.drift, band=a.band, pairs=pairs)
    nF = len(F)
    out = {}
    for k, v in z.items():
        if k in ("v", "f", "l", "parent"):
            continue
        out[k] = v[par] if getattr(v, "shape", None) and len(v) == nF else v
    out.update(v=V2.astype(np.float32) if z["v"].dtype == np.float32 else V2, f=F2.astype(z["f"].dtype), l=L2.astype(z["l"].dtype),
               parent=(z["parent"][par] if "parent" in z and len(z["parent"]) == nF else par))
    np.savez(a.out, **out)
    print(f"{a.out}: {len(F2)} faces, {time.time() - t0:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
