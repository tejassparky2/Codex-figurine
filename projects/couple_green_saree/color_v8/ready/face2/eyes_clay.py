"""eyes_clay.py: the eye WHITE fills the sculpted eye opening up to both lid rims and into the corners (owner circles
2026-12-15: skin / white wedges at the lower inner and outer corners of both eyes).  Per eye, in a front view: height
map of the clay, recess = grey closing (disk R mm) - height; the opening = recess > T connected to the iris; smoothed
at print resolution.  Inside the opening skin -> white; outside it white -> skin.  Black (iris, lash) is never touched.
fix(V, F, L, centres, ...) -> new L, debug images."""
import sys
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
ROOT = Path(r"C:/Users/tejas/Documents/figurines")
for p in ("scripts", "", "scripts/qa", "scripts/auto"):
    sys.path.insert(0, str(ROOT / p))
from qa_az import render as RD
from qa_az.core import Part
import face_features as FF


def opening(E, P, c, d, kappa, hw=2.8, hh=1.5, ppm=80.0, KV=0.6, grow=0.07, sig=0.05):
    """the eyeball = the convex piece inside the lid-margin VALLEY loop (clay_lines curvature, sigma 0.12): flood from
    the window centre (the iris) inside the loop, grown `grow` mm into the valley so the edge sits on its middle."""
    ids, fr = RD.ortho(E, P, d, c, hw, hh, ppm)
    ok = ids >= 0
    k = np.where(ok, kappa[np.clip(ids, 0, None)], 0.0)
    k = ndi.gaussian_filter(k, 1.0)
    cy, cx = np.array(ids.shape) // 2
    reg = None
    # the loosest seal that still closes the loop (the flood must not reach the window border)
    for kv in (KV, 0.45, 0.35, 0.25):
        for it in (1, 2, 3, 4):
            seal = ndi.binary_dilation((k < -kv) | ~ok, iterations=it)
            lab, n = ndi.label(~seal)
            if n == 0 or lab[cy, cx] == 0:
                continue
            r_ = lab == lab[cy, cx]
            if r_[0].any() or r_[-1].any() or r_[:, 0].any() or r_[:, -1].any():
                continue
            reg = ndi.binary_dilation(r_, iterations=it); used = (kv, it); break
        if reg is not None:
            break
    if reg is None:
        return None
    print(f"    eye opening: valley kappa < -{used[0]}, seal {used[1]} px, {reg.sum() / ppm ** 2:.2f} mm2")
    reg = ndi.binary_dilation(reg, iterations=1 + int(round(grow * ppm))) & ok
    reg = FF._smooth(ndi.binary_fill_holes(reg), sig * ppm) & ok
    return reg, ids, fr, k, None


def fix(P, E, L, centres, d, kappa, **kw):
    Lo = L.copy(); dbg = []
    for c in centres:
        got = opening(E, P, c, d, kappa, **kw)
        if got is None:
            continue
        op, ids, fr, rec, h = got
        rel = P.cent - fr["centre"]
        cand = np.flatnonzero((np.abs(rel @ fr["s"]) < fr["half_w"] * 0.98) & (np.abs(rel @ fr["u"]) < fr["half_h"] * 0.98) & (P.normal @ d < 0.15))
        px = np.round(RD.project(fr, P.cent[cand])).astype(int)
        inb = (px[:, 0] >= 0) & (px[:, 0] < ids.shape[1]) & (px[:, 1] >= 0) & (px[:, 1] < ids.shape[0])
        cand, px = cand[inb], px[inb]
        okp = ids >= 0
        dep = np.where(okp, (P.cent[np.clip(ids, 0, None)] - fr["centre"]) @ d, np.inf)
        dep = ndi.minimum_filter(dep, size=3)
        vis = ((P.cent[cand] - fr["centre"]) @ d - dep[px[:, 1], px[:, 0]]) < 0.15
        cand, px = cand[vis], px[vis]
        inside = op[px[:, 1], px[:, 0]]
        to_w = cand[inside & (Lo[cand] == 0)]
        to_s = cand[~inside & (Lo[cand] == 2)]
        Lo[to_w] = 2; Lo[to_s] = 0
        dbg.append(dict(c=c, op=op, ids=ids, fr=fr, rec=rec, to_w=len(to_w), to_s=len(to_s)))
    return Lo, dbg


def grow_white(P, E, L, centres, d, kappa, hw=2.8, hh=1.5, ppm=80.0, KR=0.35, reach=0.5, sig=0.04):
    """corners: the eye white grows (geodesically, at most `reach` mm) over SKIN that is not on a lid-rim RIDGE
    (clay curvature < KR), so it fills the corner wedges and meets the lid rims; black is never touched."""
    Lo = L.copy(); dbg = []
    for c in centres:
        ids, fr = RD.ortho(E, P, d, c, hw, hh, ppm)
        ok = ids >= 0
        lab = np.where(ok, L[np.clip(ids, 0, None)], -1)
        k = ndi.gaussian_filter(np.where(ok, kappa[np.clip(ids, 0, None)], 0.0), 1.0)
        w = ok & (lab == 2)
        # the eye almond: convex hull of the white + the black (iris, lash) touching it; the corners grow inside it only
        # (without it the white ran down the tear trough past the end of the lower lid rim)
        eyeb = ok & (lab == 1) & ndi.binary_dilation(w, iterations=int(round(0.4 * ppm)))
        from scipy.spatial import ConvexHull
        from PIL import Image as _I, ImageDraw as _D
        yy, xx = np.nonzero(w | eyeb)
        pts = np.stack([xx, yy], 1); hull = pts[ConvexHull(pts).vertices]
        hm = _I.new("L", (ids.shape[1], ids.shape[0]), 0); _D.Draw(hm).polygon([tuple(map(float, q)) for q in hull], fill=255)
        allowed = ok & (lab == 0) & (k < KR) & (np.asarray(hm) > 0)
        w = ndi.binary_opening(w, iterations=1) | (w & ~ndi.binary_erosion(w))  # keep thin white too
        g = w.copy()
        for _ in range(int(round(reach * ppm))):
            g2 = ndi.binary_dilation(g) & (allowed | w)
            if (g2 == g).all():
                break
            g = g2
        new = g & allowed
        # one smooth shape: the grown white with the old white, smoothed, never over black or a ridge
        sh = FF._smooth(ndi.binary_fill_holes(new | w), sig * ppm) & allowed
        rel = P.cent - fr["centre"]
        cand = np.flatnonzero((np.abs(rel @ fr["s"]) < fr["half_w"] * 0.98) & (np.abs(rel @ fr["u"]) < fr["half_h"] * 0.98) & (P.normal @ d < 0.15))
        px = np.round(RD.project(fr, P.cent[cand])).astype(int)
        inb = (px[:, 0] >= 0) & (px[:, 0] < ids.shape[1]) & (px[:, 1] >= 0) & (px[:, 1] < ids.shape[0])
        cand, px = cand[inb], px[inb]
        dep = ndi.minimum_filter(np.where(ok, (P.cent[np.clip(ids, 0, None)] - fr["centre"]) @ d, np.inf), size=3)
        vis = ((P.cent[cand] - fr["centre"]) @ d - dep[px[:, 1], px[:, 0]]) < 0.15
        cand, px = cand[vis], px[vis]
        hit = sh[px[:, 1], px[:, 0]] & (Lo[cand] == 0)
        Lo[cand[hit]] = 2
        dbg.append(dict(ids=ids, fr=fr, op=sh | w, to_w=int(hit.sum()), to_s=0))
    return Lo, dbg
