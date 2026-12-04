#!/usr/bin/env python3
"""Unified, scale-invariant 3D sculpt face-tracing engine (EXP-G1 + EXP-G2).

Replaces ad-hoc per-job face scripts with ONE general, geometry-first pipeline driven strictly
by job data (JOB.yaml / palette / style) and scale-normalized by each head's interocular
distance D (zero hardcoded millimetre coordinates):

  Stage 0  Multi-yaw sclera+iris eye localization + 3D bilateral symmetry face frame
  Stage 1  Dual-mode (Pixar + Semi-Real) sculpt eye solver:
             - scale-normalized IRLS eyeball sphere fit (immune to iris-dome trap)
             - crease-weighted 2D PyMaxflow min-cut for sharp pointed corners
             - vertical-convex almond regularization + smart L/R head-frame symmetry
             - auto catchlight side & gaze from texture, guaranteed inner/outer sclera wrap
             - nozzle-safe perpendicular upper lash + smooth closed outer wing
             - watertight conforming 3D contour cuts (`cut_split`)
  Stage 2  Intrinsic 3D relief brow solver + 3D pad-wall & tip completion:
             - harmonic-membrane relief + ridge seed strictly above the eye lid (isolates
               brows even when touching black hair)
             - concave foot-crease watershed + conforming 3D cut
             - orientation-aware 3D pad-wall & overhanging-tip grow (zero skin rims from
               above, below, or sides)
  Stage 3  Lip-aperture & normal-gated tooth-arch solver + moustache underside completion:
             - closed-lip recess + forward-normal tooth-arch min-cut (excludes upper lip
               and deep lower-lip shadow cavity)
             - corner-pinned smooth crescent + conforming 3D cut; zero black inside mouth
  Stage 4  Built-in self-audit flagging any head/feature requiring targeted fallback review.

Usage:
  python scripts/face_trace.py in.npz out.npz --palette palette.json --names skin,black,white,... \
      --style pixar [--labels init.npy] [--person person.npy] [--rgb face_rgb.npy] \
      [--frames measure.json] [--teeth dad,mom] [--glasses grandpa,grandma,boy] \
      [--stages eyes,brows,teeth] [--report trace_report.json] [--debug-dir dbg/]
"""
from __future__ import annotations

import argparse
import gc
import json
import math
import sys
import time
from pathlib import Path

import cv2
import maxflow
import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree
from skimage.morphology import convex_hull_image
from skimage.segmentation import watershed

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import meshops  # noqa: E402
from pipeline import model as MD  # noqa: E402
from pipeline import rules as RULES  # noqa: E402


# ------------------------------------------------------------------ conforming 3D contour cut ---
def cut_split(V, F, s, face_arrays, tmin=0.06):
    """Watertight conforming triangle split along zero level of per-vertex scalar field `s` (nan = skip).

    Snaps near-vertex intersections to [tmin, 1-tmin] so no degenerate slivers are created.
    Returns (V2, F2, arrays2, n_cut_faces).
    """
    s = np.asarray(s, np.float64).copy()
    s[s == 0.0] = 1e-9
    valid = np.isfinite(s)
    cand = np.flatnonzero(valid[F].sum(1) >= 2)
    if not len(cand):
        return V, F, face_arrays, 0
    Fc = F[cand]
    sc = s[Fc]
    sg = np.where(np.isfinite(sc), np.sign(sc), 0.0)
    cross = np.stack([sg[:, 0] * sg[:, 1] < 0, sg[:, 1] * sg[:, 2] < 0, sg[:, 2] * sg[:, 0] < 0], 1)
    nc = cross.sum(1)
    hit = nc > 0
    if not hit.any():
        return V, F, face_arrays, 0
    cand = cand[hit]; Fc = Fc[hit]; cross = cross[hit]; nc = nc[hit]
    nv = len(V)
    ei = np.stack([Fc[:, [0, 1]], Fc[:, [1, 2]], Fc[:, [2, 0]]], 1)
    lo = np.minimum(ei[..., 0], ei[..., 1])
    hi = np.maximum(ei[..., 0], ei[..., 1])
    key = lo.astype(np.int64) * nv + hi
    uk, inv = np.unique(key[cross], return_inverse=True)
    a = uk // nv
    b = uk % nv
    t = np.clip(s[a] / (s[a] - s[b]), tmin, 1.0 - tmin)
    newV = V[a] + (V[b] - V[a]) * t[:, None]
    vid = np.full(cross.shape, -1, np.int64)
    vid[cross] = nv + inv

    out_F, out_src = [], []
    m2 = nc == 2
    if m2.any():
        f = Fc[m2]; c = cross[m2]; v = vid[m2]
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

    keep = np.ones(len(F), bool)
    keep[cand] = False
    src = np.concatenate([np.flatnonzero(keep)] + out_src)
    F2 = np.concatenate([F[keep]] + out_F)
    V2 = np.concatenate([V, newV])
    return V2, F2, [x[src] for x in face_arrays], int(len(cand))


# ------------------------------------------------------------------ GPU orthographic rasterizer ---
_RVS = """#version 330
uniform vec3 O; uniform vec3 EU; uniform vec3 EV; uniform vec3 EN; uniform vec3 half_;
in vec3 pos; out float vh;
void main(){
  vec3 q = pos - O;
  vh = dot(q, EN);
  gl_Position = vec4(dot(q, EU) / half_.x, dot(q, EV) / half_.y, -vh / half_.z, 1.0);
}"""

_RFS = """#version 330
in float vh; out vec4 o;
void main(){ o = vec4(vh, float(gl_PrimitiveID + 1), 0.0, 1.0); }"""


def _ortho_raster(V, F, origin, eu, ev, en, half_u, half_v, ppm):
    """Exact GPU triangle-interpolated height map Hm (nan=bg) and face-id map ids (-1=bg)."""
    import moderngl as gl
    try:
        ctx = gl.create_standalone_context(backend="egl")
    except Exception:
        ctx = gl.create_standalone_context()
    prog = ctx.program(vertex_shader=_RVS, fragment_shader=_RFS)
    W = max(int(round(2 * half_u * ppm)), 16)
    H = max(int(round(2 * half_v * ppm)), 16)
    depth = float(np.linalg.norm(np.ptp(V, 0))) + 20.0
    for nm, val in (("O", origin), ("EU", eu), ("EV", ev), ("EN", en)):
        prog[nm].value = tuple(float(x) for x in val)
    prog["half_"].value = (float(half_u), float(half_v), depth)
    vbo = ctx.buffer(np.ascontiguousarray(V, np.float32).tobytes())
    ibo = ctx.buffer(np.ascontiguousarray(F, np.uint32).tobytes())
    vao = ctx.vertex_array(prog, [(vbo, "3f", "pos")], index_buffer=ibo, index_element_size=4)
    fb = ctx.framebuffer([ctx.texture((W, H), 4, dtype="f4")], ctx.depth_renderbuffer((W, H)))
    fb.use()
    ctx.enable(gl.DEPTH_TEST)
    ctx.disable(gl.CULL_FACE)
    fb.clear(0.0, 0.0, 0.0, 0.0, depth=1.0)
    vao.render()
    a = np.frombuffer(fb.read(components=4, dtype="f4"), np.float32).reshape(H, W, 4)[::-1]
    fb.release(); vao.release(); vbo.release(); ibo.release(); prog.release(); ctx.release()
    ids = np.rint(a[..., 1]).astype(np.int32) - 1
    hm = np.where(ids >= 0, a[..., 0], np.nan).astype(np.float32)
    return hm, ids


def _fill_nan(h):
    bad = ~np.isfinite(h)
    if not bad.any():
        return h.copy()
    if bad.all():
        return np.zeros_like(h)
    idx = ndi.distance_transform_edt(bad, return_distances=False, return_indices=True)
    return h[tuple(idx)]


def _submesh(V, F, fids):
    """Extract compact local submesh (Vs, Fs) for face indices `fids`."""
    Fs = F[fids]
    used, inv = np.unique(Fs, return_inverse=True)
    return V[used], inv.reshape(-1, 3).astype(np.int32), used


def _sample_img(img, a, b, half_u, half_v, ppm):
    H, W = img.shape[:2]
    x = (a + half_u) * ppm - 0.5
    y = (half_v - b) * ppm - 0.5
    return ndi.map_coordinates(img, [np.clip(y, 0, H - 1), np.clip(x, 0, W - 1)], order=1, mode="nearest")


def _mask_sdf(mask, ppm, smooth_mm=0.05):
    sd = ndi.distance_transform_edt(~mask) - ndi.distance_transform_edt(mask)
    if smooth_mm > 0:
        sd = ndi.gaussian_filter(sd.astype(np.float32), max(0.5, smooth_mm * ppm))
    return sd.astype(np.float32) / float(ppm)


def _crease_map(Hm, ppm, sigma_mm=0.08):
    """Positive Laplacian of smoothed height = concave fold strength."""
    h = _fill_nan(Hm).astype(np.float64)
    sm = cv2.GaussianBlur(h, (0, 0), max(0.8, sigma_mm * ppm))
    lap = cv2.Laplacian(sm, cv2.CV_64F, ksize=3) * (ppm * ppm) / 4.0
    return np.maximum(lap, 0.0).astype(np.float32)


def _harmonic_membrane(Hm, M, ds=2):
    """Dirichlet harmonic interpolation of Hm inside mask M from its surrounding boundary."""
    h = _fill_nan(Hm)[::ds, ::ds].astype(np.float64)
    m = M[::ds, ::ds].copy()
    m[0] = m[-1] = False
    m[:, 0] = m[:, -1] = False
    n = int(m.sum())
    if n < 4:
        return _fill_nan(Hm).astype(np.float32)
    idx = -np.ones(h.shape, np.int64)
    idx[m] = np.arange(n)
    ys, xs = np.nonzero(m)
    rows, cols, vals = [], [], []
    rhs = np.zeros(n, np.float64)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        j = idx[ys + dy, xs + dx]
        inside = j >= 0
        rows.append(np.arange(n)[inside])
        cols.append(j[inside])
        vals.append(-np.ones(int(inside.sum())))
        rhs[~inside] += h[ys + dy, xs + dx][~inside]
    rows.append(np.arange(n)); cols.append(np.arange(n)); vals.append(4.0 * np.ones(n))
    A = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n)).tocsr()
    out = h.copy()
    out[m] = spsolve(A, rhs)
    return cv2.resize(out.astype(np.float32), (Hm.shape[1], Hm.shape[0]), interpolation=cv2.INTER_LINEAR)


# ------------------------------------------------------------------ Stage 0: Head & Eye Localization ---
def _refine_symmetry_frame(V_head, org, eu, ev, en, D):
    """Refine head normal `en` (yaw) via robust 3D bilateral mirror symmetry on the central face."""
    d = V_head - org[None]
    u = d @ eu; v = d @ ev; h = d @ en
    # Central face (eyes, nose, cheeks, upper lip — avoids asymmetric hair!)
    sel = (np.abs(u) < 0.80 * D) & (v > -0.75 * D) & (v < 0.40 * D) & (h > -0.55 * D)
    P = V_head[sel]
    if len(P) < 400:
        return org, eu, ev, en
    step = max(1, len(P) // 2500)
    Ps = P[::step]
    tree = cKDTree(P)
    delta = 0.04 * D

    def sym_cost(yaw_rad, du):
        ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
        eu2 = ca * eu + sa * en
        en2 = -sa * eu + ca * en
        o2 = org + du * eu
        # Reflect Ps across plane through o2 with normal eu2
        q = Ps - o2[None]
        dist_plane = q @ eu2
        Pref = Ps - 2.0 * np.outer(dist_plane, eu2)
        dd, _ = tree.query(Pref, workers=1)
        # Huber robust loss so asymmetric bangs/strands don't pull the plane
        return float(np.where(dd < delta, 0.5 * dd * dd, delta * (dd - 0.5 * delta)).mean())

    best = (sym_cost(0.0, 0.0), 0.0, 0.0)
    for yaw_deg in np.linspace(-10.0, 10.0, 11):
        for du in (-0.04 * D, 0.0, 0.04 * D):
            c = sym_cost(math.radians(yaw_deg), du)
            if c < best[0]:
                best = (c, math.radians(yaw_deg), du)
    # Fine refinement around best yaw
    _, y0, du0 = best
    for yaw_rad in np.linspace(y0 - math.radians(2.5), y0 + math.radians(2.5), 11):
        c = sym_cost(yaw_rad, du0)
        if c < best[0]:
            best = (c, yaw_rad, du0)
    _, y_best, du_best = best
    ca, sa = math.cos(y_best), math.sin(y_best)
    eu_new = ca * eu + sa * en
    eu_new /= np.linalg.norm(eu_new)
    en_new = -sa * eu + ca * en
    en_new /= np.linalg.norm(en_new)
    ev_new = np.cross(en_new, eu_new)
    if ev_new[2] < 0:
        ev_new = -ev_new
    ev_new /= np.linalg.norm(ev_new)
    # Keep origin centered on eyes, only refine axes (small yaw adjustment <= 10 deg)
    return org, eu_new, ev_new, en_new


def detect_head_auto(V, F, L, face_rgb, pid_mask, skin_idx, black_idx, white_idx, style="pixar"):
    """Find ONE person's head frame & 2 eye seeds automatically via multi-yaw sclera+iris detection.

    Works on standing figures, wide gowns, busts, children, turned heads (yaw up to +-40 deg),
    and glasses wearers (bridges glasses-split forehead/cheek skin with fast OpenCV closing).
    """
    fids = np.flatnonzero(pid_mask)
    if not len(fids):
        return None
    Vs, Fs, _ = _submesh(V, F, fids)
    Ls = L[fids]
    Cs = face_rgb[fids] if face_rgb is not None else None
    lo, hi = Vs.min(0).astype(float), Vs.max(0).astype(float)
    H_per = float(hi[2] - lo[2])
    c_tri = Vs[Fs].mean(1)

    # Isolate HEAD tightly from top-most skin cluster (immune to wide gowns, arms, dresses, and busts!)
    top_sk = np.flatnonzero((Ls == skin_idx) & (c_tri[:, 2] >= hi[2] - 0.50 * H_per))
    if len(top_sk) < 50:
        return None
    z_sk_hi = float(np.percentile(c_tri[top_sk, 2], 99))
    upper_face = top_sk[c_tri[top_sk, 2] >= z_sk_hi - 0.18 * H_per]
    if len(upper_face) < 30:
        upper_face = top_sk
    h_xy = np.median(c_tri[upper_face, :2], axis=0)
    r_xy = float(np.percentile(np.linalg.norm(c_tri[upper_face, :2] - h_xy[None], axis=1), 90))
    r_head = float(np.clip(max(r_xy * 1.45, 0.09 * H_per), 10.0, 0.36 * H_per))
    z_head_bot = z_sk_hi - min(2.3 * r_head, 0.42 * H_per)
    hf = np.flatnonzero(
        (c_tri[:, 2] >= z_head_bot)
        & (np.linalg.norm(c_tri[:, :2] - h_xy[None], axis=1) <= 1.55 * r_head)
    )
    if len(hf) < 200:
        hf = np.flatnonzero(c_tri[:, 2] >= hi[2] - 0.45 * H_per)
    if len(hf) < 100:
        hf = np.arange(len(Fs))
    Vh, Fh, _ = _submesh(Vs, Fs, hf)
    Lh = Ls[hf]
    Ch = Cs[hf] if Cs is not None else None
    hlo, hhi = Vh.min(0).astype(float), Vh.max(0).astype(float)
    cen = 0.5 * (hlo + hhi)
    half_u = 0.58 * float(np.linalg.norm((hhi - hlo)[:2]))
    half_v = 0.55 * float(hhi[2] - hlo[2])
    ppm = float(np.clip(260.0 / max(half_u, 5.0), 8.0, 20.0))

    best_pair = None
    for yaw_deg in (-36.0, -24.0, -12.0, 0.0, 12.0, 24.0, 36.0):
        a = math.radians(yaw_deg)
        eu = np.array([math.cos(a), math.sin(a), 0.0])
        en = np.array([math.sin(a), -math.cos(a), 0.0])
        ev = np.array([0.0, 0.0, 1.0])
        hm, ids = _ortho_raster(Vh, Fh, cen, eu, ev, en, half_u, half_v, ppm)
        valid = ids >= 0
        if valid.sum() < 400:
            continue
        idc = np.where(valid, ids, 0)
        lm = np.where(valid, Lh[idc], -1)
        H_im, W_im = lm.shape

        # Fuse glasses-split face skin (forehead + cheeks/chin) via fast OpenCV closing (~3.5 mm radius)
        sk_raw = lm == skin_idx
        if sk_raw.sum() < 200:
            continue
        k_fcl = max(5, int(round(7.0 * ppm)) | 1)
        sk_closed = cv2.morphologyEx(sk_raw.astype(np.uint8), cv2.MORPH_CLOSE,
                                     cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_fcl, k_fcl))) > 0
        slb, sn = ndi.label(sk_closed)
        face_env = slb == (1 + int(np.argmax(ndi.sum(sk_raw, slb, range(1, sn + 1)))))
        sk = sk_raw & face_env
        if sk.sum() < 200:
            continue
        sy, sx = np.nonzero(face_env)
        fy0, fy1 = float(np.percentile(sy, 2)), float(np.percentile(sy, 98))
        fx0, fx1 = float(np.percentile(sx, 2)), float(np.percentile(sx, 98))
        fw = max(fx1 - fx0, 20.0)
        fh = max(fy1 - fy0, 20.0)

        wh = lm == white_idx
        blk = lm == black_idx
        if Ch is not None:
            rgb_im = np.where(valid[..., None], Ch[idc].astype(np.float32), 0.0)
            lum = rgb_im @ np.array([0.299, 0.587, 0.114], np.float32)
            chroma = rgb_im.max(2) - rgb_im.min(2)
            skin_lum = float(np.median(lum[sk]))
            wh_tex = valid & (lum > max(skin_lum + 8.0, 145.0)) & (chroma < 32.0)
            blk_tex = valid & (lum < min(skin_lum - 28.0, 85.0))
            if (wh & face_env).sum() < 30 or style == "semi_real":
                wh = wh | wh_tex
                blk = blk | blk_tex

        # Eye band strictly inside the fused face envelope (excludes white shirts/dresses/collars!)
        eye_band = np.zeros_like(valid)
        r_top = max(0, int(fy0 + 0.06 * fh))
        r_bot = min(H_im, int(fy0 + 0.72 * fh))
        c_lft = max(0, int(fx0 - 0.04 * fw))
        c_rgt = min(W_im, int(fx1 + 0.04 * fw))
        eye_band[r_top:r_bot, c_lft:c_rgt] = True
        k_fe = max(3, int(round(1.6 * ppm)) | 1)
        eye_band &= cv2.dilate(face_env.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_fe, k_fe))) > 0

        # Sclera pixels must touch dark (iris/lash) AND sit inside face_env!
        k_nd = max(3, int(round(0.9 * ppm)) | 1)
        near_dark = cv2.dilate(blk.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_nd, k_nd))) > 0
        sc_cand = wh & eye_band & near_dark
        if sc_cand.sum() < 6:
            continue

        # Group each eye's inner+outer sclera across its dark iris WITHOUT letting thin glasses bridges connect L & R
        k_sc = max(5, int(round(0.19 * fw)) | 1)
        sc_grp = cv2.morphologyEx(sc_cand.astype(np.uint8), cv2.MORPH_CLOSE,
                                  cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_sc, k_sc))) > 0
        blk_in = blk & eye_band
        k_er = max(3, int(round(0.056 * fw)) | 1)
        blk_core = cv2.morphologyEx(blk_in.astype(np.uint8), cv2.MORPH_OPEN,
                                    cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_er, k_er))) > 0
        blb, bn = ndi.label(blk_core)
        blk_iris = np.zeros_like(blk)
        if bn:
            bsz = np.bincount(blb.ravel())[1:]
            for bi in range(1, bn + 1):
                if bsz[bi - 1] < 0.14 * fw * fh:
                    blk_iris |= (blb == bi)
        k_ns = max(3, int(round(0.08 * fw)) | 1)
        near_sc = cv2.dilate(sc_cand.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_ns, k_ns))) > 0
        ilb, _ = ndi.label(blk_iris)
        keep_ir = np.unique(ilb[near_sc & (ilb > 0)])
        iris_touch = np.isin(ilb, keep_ir) if len(keep_ir) else np.zeros_like(blk)
        eye_blobs = sc_cand | (sc_grp & blk_in) | iris_touch

        lb, n = ndi.label(eye_blobs)
        cands = []
        for i in range(1, n + 1):
            m = lb == i
            w_cnt = int((m & sc_cand).sum())
            d_cnt = int((m & blk).sum())
            if w_cnt < max(4, int(0.22 * ppm * ppm)) or d_cnt < max(2, int(0.12 * ppm * ppm)):
                continue
            area_mm2 = float(m.sum() / (ppm * ppm))
            if area_mm2 > 180.0:
                continue
            ys, xs = np.nonzero(m)
            w_mm = (xs.max() - xs.min() + 1) / ppm
            if w_mm > 0.55 * fw / ppm:
                continue
            cx = 0.5 * (xs.min() + xs.max())
            cy = 0.5 * (ys.min() + ys.max())
            md = m & iris_touch
            if md.sum() >= 4:
                dy, dx = np.nonzero(md)
                cx = 0.55 * cx + 0.45 * float(dx.mean())
                cy = 0.55 * cy + 0.45 * float(dy.mean())
            cands.append((cx, cy, area_mm2, w_cnt, d_cnt))

        for i in range(len(cands)):
            for j in range(i + 1, len(cands)):
                a_, b_ = cands[i], cands[j]
                if a_[0] > b_[0]:
                    a_, b_ = b_, a_
                dx = b_[0] - a_[0]
                dy = abs(b_[1] - a_[1])
                if not (0.24 * fw < dx < 0.78 * fw) or dy > 0.28 * dx:
                    continue
                ar_ratio = min(a_[2], b_[2]) / max(a_[2], b_[2], 1e-6)
                if ar_ratio < 0.28:
                    continue
                mid_x = 0.5 * (a_[0] + b_[0])
                sym_center = 1.0 - abs(mid_x - 0.5 * (fx0 + fx1)) / max(fw, 1.0)
                yaw_pref = 1.0 - 0.12 * abs(yaw_deg) / 36.0
                score = (math.sqrt(a_[2] * b_[2]) * (dx / ppm) * (0.35 + 0.65 * ar_ratio)
                         * max(0.25, sym_center) * (1.0 - 0.5 * dy / max(dx, 1.0)) * yaw_pref)
                if best_pair is None or score > best_pair[0]:
                    pts3 = []
                    ok3 = True
                    for (px, py) in ((a_[0], a_[1]), (b_[0], b_[1])):
                        ix, iy = int(np.clip(round(px), 0, W_im - 1)), int(np.clip(round(py), 0, H_im - 1))
                        patch = hm[max(0, iy - 2):iy + 3, max(0, ix - 2):ix + 3]
                        fin = patch[np.isfinite(patch)]
                        if not len(fin):
                            ok3 = False; break
                        u_mm = (px + 0.5) / ppm - half_u
                        v_mm = half_v - (py + 0.5) / ppm
                        pts3.append(cen + u_mm * eu + v_mm * ev + float(np.median(fin)) * en)
                    if ok3:
                        best_pair = (score, pts3[0], pts3[1], en.copy(), yaw_deg)

    if best_pair is None:
        return None
    _, pL, pR, en_init, yaw_best = best_pair
    org = 0.5 * (pL + pR)
    eu = pR - pL
    D = float(np.linalg.norm(eu))
    if D < 3.0:
        return None
    eu /= D
    en = en_init - (en_init @ eu) * eu
    en /= max(float(np.linalg.norm(en)), 1e-9)
    ev = np.cross(en, eu)
    if ev[2] < 0:
        ev = -ev
    ev /= np.linalg.norm(ev)
    org, eu, ev, en = _refine_symmetry_frame(Vh, org, eu, ev, en, D)
    return {
        "origin": org, "right": eu, "up": ev, "normal": en, "interocular_mm": D,
        "eye_l_3d": pL, "eye_r_3d": pR, "detected_yaw_deg": float(yaw_best), "source": "auto_multiyaw",
    }


# ------------------------------------------------------------------ Glasses detection (scale-invariant) ---
def detect_glasses_keep(V, F, L, person, heads, person_order, glasses_people, skin_idx, white_idx):
    """Detect glasses frame faces in each glasses-wearer's head frame (zero hardcoded mm)."""
    out = np.zeros(len(F), bool)
    if not glasses_people:
        return out
    cen = V[F].mean(1)
    _, area = meshops.face_normals_areas(V, F)
    for pid, hd in heads.items():
        if pid not in glasses_people:
            continue
        pidx = person_order.index(pid) if (person_order and pid in person_order) else None
        org, eu, ev, en, D = hd["origin"], hd["right"], hd["up"], hd["normal"], hd["interocular_mm"]
        d = cen - org[None]
        u = d @ eu; v = d @ ev; h = d @ en
        pm = (person == pidx) if (person is not None and pidx is not None) else np.ones(len(F), bool)
        gbox = pm & (np.abs(u) < 1.35 * D) & (np.abs(v) < 0.65 * D) & (h > -0.60 * D)
        # Exclude faces right on the eyeball center (within 0.35*D of eye center AND low h)
        # Identify frame colour: most common non-skin, non-white colour protruding in front of the nose bridge / eye zone
        front_band = gbox & (np.abs(u) < 0.90 * D) & (np.abs(v) < 0.35 * D) & (L != skin_idx) & (L != white_idx)
        if not front_band.any():
            continue
        # Proud threshold: glasses sit clearly forward of eye centers!
        eye_h = 0.5 * ((hd["eye_l_3d"] - org) @ en + (hd["eye_r_3d"] - org) @ en)
        proud = front_band & (h > eye_h + 0.06 * D)
        if not proud.any():
            proud = front_band
        # Dominant colour among proud faces in front of the eyes = frame colour
        vals, cnts = np.unique(L[proud], return_counts=True)
        # Weight by area
        a_by = [float(area[proud & (L == c)].sum()) for c in vals]
        fcol = int(vals[int(np.argmax(a_by))])

        # Now take all faces of `fcol` inside the glasses box, excluding the eyeball interiors
        cand = gbox & (L == fcol)
        for ep in (hd["eye_l_3d"], hd["eye_r_3d"]):
            # Exclude iris/eyeball dome sitting behind the lens plane
            eh = (ep - org) @ en
            on_ball = (np.linalg.norm(cen - ep[None], axis=1) < 0.42 * D) & (h < eh + 0.08 * D)
            cand &= ~on_ball
        # Connected components of cand: keep frame pieces > 0.30 * D^2 that touch proud faces
        fids = np.flatnonzero(cand)
        if not len(fids):
            continue
        Fs = F[fids]
        fa, fb, _ = meshops.face_adjacency(Fs, len(V))
        nc, cc = connected_components(
            coo_matrix((np.ones(len(fa), np.int8), (fa, fb)), shape=(len(fids), len(fids))), directed=False
        )
        ca = np.bincount(cc, weights=area[fids], minlength=nc)
        has_proud = np.bincount(cc, weights=proud[fids].astype(float), minlength=nc) > 0
        min_frame_area = 0.25 * D * D
        keep_c = np.flatnonzero((ca >= min_frame_area) & has_proud)
        if len(keep_c):
            out[fids[np.isin(cc, keep_c)]] = True
    return out


# ------------------------------------------------------------------ Stage 1: Unified Sculpt Eye Solver ---
def _fit_sphere_irls(P, Nv, seed_c, eu, ev, en, D, style="pixar"):
    """Behind-surface physical eyeball sphere initializer + constrained IRLS polish.

    Strictly searches sphere centers BEHIND seed_c along `en` so flat/recessed iris domes or
    catchlight facets can never invert the sphere in front of the face.
    """
    r_min = (0.24 if style == "pixar" else 0.22) * D
    r_max = (0.44 if style == "pixar" else 0.60) * D
    r_search = 0.42 * D
    d_seed = np.linalg.norm(P - seed_c[None], axis=1)
    in_s = d_seed < r_search
    if in_s.sum() < 60:
        return None
    Ps = P[in_s]
    Ns = Nv[in_s]

    def fit_ls(Q):
        A = np.c_[2.0 * Q, np.ones(len(Q))]
        b = (Q ** 2).sum(1)
        x = np.linalg.lstsq(A, b, rcond=None)[0]
        c = x[:3]
        rad2 = x[3] + c @ c
        if rad2 <= 0:
            return c, -1.0
        return c, float(math.sqrt(rad2))

    # Phase 1: physical grid of sphere centers strictly behind the eye surface
    best_h = None
    tol0 = 0.022 * D
    r_hi_grid = (0.43 if style == "pixar" else 0.54) * D
    for R0 in np.linspace(0.26 * D, r_hi_grid, 6):
        for du in (-0.08 * D, 0.0, 0.08 * D):
            for dv in (-0.05 * D, 0.0, 0.05 * D):
                cs0 = seed_c + du * eu + dv * ev - R0 * en
                vec = Ps - cs0[None]
                dist = np.linalg.norm(vec, axis=1)
                ndot = ((vec / np.maximum(dist[:, None], 1e-9)) * Ns).sum(1)
                sel = (np.abs(dist - R0) < tol0) & (ndot > 0.85)
                cnt = int(sel.sum())
                if cnt < 40:
                    continue
                span = float(np.linalg.norm(np.ptp(Ps[sel], 0)))
                sc = cnt * min(span / (0.30 * D), 1.5)
                if best_h is None or sc > best_h[0]:
                    best_h = (sc, cs0, R0, sel)
    if best_h is None:
        return None

    # Phase 2: constrained IRLS polish enforcing physical depth behind the eye surface
    cands = []
    for dR in (-0.06 * D, 0.0, 0.06 * D):
        R_init = float(np.clip(best_h[2] + dR, r_min, r_max))
        cs0 = best_h[1] + (best_h[2] - R_init) * en
        vec = Ps - cs0[None]
        dist = np.linalg.norm(vec, axis=1)
        ndot = ((vec / np.maximum(dist[:, None], 1e-9)) * Ns).sum(1)
        sel = (np.abs(dist - R_init) < 0.024 * D) & (ndot > 0.86)
        if sel.sum() < 40:
            continue
        ok = True
        cs, rs = cs0, R_init
        for tol_f in (0.020, 0.014, 0.010, 0.008, 0.007):
            cs, rs = fit_ls(Ps[sel])
            depth = float((seed_c - cs) @ en)
            if not (r_min < rs < r_max) or depth < 0.12 * D:
                ok = False
                break
            vec = Ps - cs[None]
            dist = np.linalg.norm(vec, axis=1)
            ndot = ((vec / np.maximum(dist[:, None], 1e-9)) * Ns).sum(1)
            sel = (np.abs(dist - rs) < tol_f * D) & (ndot > 0.87)
            if sel.sum() < 40:
                ok = False
                break
        if ok:
            span = float(np.linalg.norm(np.ptp(Ps[sel], 0)))
            sc = float(sel.sum()) * min(span / (0.35 * D), 1.5)
            cands.append((sc, cs, rs, sel, span))

    if not cands:
        _, cs0, R0, sel = best_h
        span = float(np.linalg.norm(np.ptp(Ps[sel], 0)))
        return {"sc": cs0, "sr": R0, "inliers": int(sel.sum()), "span_D": span / D, "mean_pt": Ps[sel].mean(0)}
    cands.sort(key=lambda x: x[0], reverse=True)
    _, cs, rs, sel, span = cands[0]
    return {"sc": cs, "sr": rs, "inliers": int(sel.sum()), "span_D": span / D, "mean_pt": Ps[sel].mean(0)}


def _vertical_convex_almond(O):
    """Enforce clean almond shape: no concave notches biting into top/bottom lid curves."""
    # Convex hull of an eye opening removes lid-bump notches (couple bride L) while preserving sharp corners!
    if not O.any():
        return O
    return convex_hull_image(O)


def _trace_one_eye_opening(Hm, tex, lab, e_sph, c_eye, eu, ev, en, half, ppm, D, style, white_idx, black_idx, skin_idx):
    """Crease-weighted 2D PyMaxflow min-cut for one eye opening (works for Pixar & Semi-Real!)."""
    H, W = Hm.shape
    yy, xx = np.mgrid[0:H, 0:W]
    a = (xx + 0.5) / ppm - half
    b = half - (yy + 0.5) / ppm
    crease = _crease_map(Hm, ppm, sigma_mm=max(0.05, 0.005 * D))

    # Downsample to ~25-30 px/mm for blazing fast PyMaxflow (<0.05s) then upsample cleanly
    g = maxflow.Graph[float]()
    nodes = g.add_grid_nodes((H, W))

    # Smoothness edge weight: cheap in concave lid creases, expensive on flat eyeball/skin!
    T_c = max(0.8, float(np.percentile(crease[np.isfinite(Hm)], 90)) * 0.45) if np.isfinite(Hm).any() else 2.0
    c_norm = np.clip(crease / max(T_c, 1e-4), 0.0, 6.0)
    # Horizontal & vertical edge weights
    lam = 1.6 if style == "pixar" else 1.8
    w_lr = lam * np.exp(-np.maximum(c_norm[:, :-1], c_norm[:, 1:])) + 0.05
    w_ud = lam * np.exp(-np.maximum(c_norm[:-1, :], c_norm[1:, :])) + 0.05
    # Add edges (vectorized C++ maxflow!)
    g.add_grid_edges(nodes, weights=np.pad(w_lr, ((0, 0), (0, 1))), structure=np.array([[0, 0, 0], [0, 0, 1], [0, 0, 0]]), symmetric=True)
    g.add_grid_edges(nodes, weights=np.pad(w_ud, ((0, 1), (0, 0))), structure=np.array([[0, 0, 0], [0, 0, 0], [0, 1, 0]]), symmetric=True)

    # Unary terms
    BIG = 1e4
    cap_fg = np.zeros((H, W), np.float64)
    cap_bg = np.zeros((H, W), np.float64)

    # Anatomical outer ellipse limit (never leak into brow or nose!)
    ell_u = (0.44 if style == "pixar" else 0.36) * D
    ell_v = (0.34 if style == "pixar" else 0.16) * D
    r_ell = np.hypot(a / ell_u, b / ell_v)

    valid = np.isfinite(Hm)
    used_sphere = False
    res = np.full((H, W), 99.0, np.float32)
    t_in = (0.014 if style == "pixar" else 0.009) * D
    t_out = (0.024 if style == "pixar" else 0.016) * D
    t_hard = (0.042 if style == "pixar" else 0.026) * D

    if e_sph is not None and e_sph["inliers"] >= 100 and e_sph["span_D"] >= (0.42 if style == "pixar" else 0.14):
        used_sphere = True
        cs = e_sph["sc"] - c_eye
        ca, cb, cn = float(cs @ eu), float(cs @ ev), float(cs @ en)
        rs = float(e_sph["sr"])
        rr = rs * rs - (a - ca) ** 2 - (b - cb) ** 2
        in_hor = rr > (0.12 * rs) ** 2
        hs = np.where(rr > 0, cn + np.sqrt(np.maximum(rr, 0.0)), -99.0)
        res = np.where(valid & in_hor, Hm - hs, 99.0).astype(np.float32)

        # Precompute sclera mask so hard background NEVER chops off white sclera if sphere fit touched an iris dome!
        sc_guard = valid & (lab == white_idx) if lab is not None else np.zeros((H, W), bool)
        if tex is not None:
            lum_g = tex.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
            chr_g = tex.astype(np.float32).max(2) - tex.astype(np.float32).min(2)
            chk_g = valid & (b < -0.18 * D) & (b > -0.40 * D) & (np.abs(a) < 0.30 * D)
            sk_lg = float(np.median(lum_g[chk_g])) if chk_g.sum() > 20 else 150.0
            sc_guard = sc_guard | (valid & (lum_g > sk_lg + 8.0) & (chr_g < 28.0))
        sc_guard &= (r_ell < 0.92)

        # Soft unary from sphere residual
        on_ball = valid & in_hor & (res < t_in) & (res > -2.5 * t_out) & (r_ell < 1.0)
        cap_fg += np.where(on_ball, (2.4 if style == "pixar" else 2.2) * (1.0 - np.clip(np.abs(res) / max(t_in, 1e-6), 0.0, 0.85)), 0.0)
        cap_bg += np.where((res > t_in) & (~sc_guard), (3.8 if style == "pixar" else 4.5) * np.clip((res - t_in) / max(t_out - t_in, 1e-6), 0.0, 4.0), 0.0)
        cap_bg += np.where((res < -3.0 * t_out) & (~sc_guard), 2.2, 0.0)
        cap_bg += np.where((~valid) | (r_ell > 1.05) | (((~in_hor) | (res > t_hard)) & (~sc_guard)), BIG, 0.0)

        # Hard foreground core near eyeball center
        core = on_ball & (np.abs(res) < 0.65 * t_in) & (r_ell < 0.30)
        if core.sum() >= 15:
            cap_fg += np.where(core, BIG, 0.0)
        else:
            cap_fg[H // 2 - 2:H // 2 + 3, W // 2 - 2:W // 2 + 3] += BIG

    # Sclera & texture consistency cue (strictly gated by sphere overhang `res < t_out` when sphere succeeded!).
    # On Pixar models with sculpted iris/catchlight rings (like white_tee_jeans), white sclera across the eyeball
    # guarantees the min-cut crosses the interior iris ring and snaps to the TRUE outer eyelid crease!
    if tex is not None or lab is not None:
        is_sclera = valid & (lab == white_idx) if lab is not None else np.zeros((H, W), bool)
        is_iris = np.zeros((H, W), bool)
        is_skin_tex = np.zeros((H, W), bool)
        if tex is not None:
            lum = tex.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
            chroma = tex.astype(np.float32).max(2) - tex.astype(np.float32).min(2)
            cheek = valid & (b < -0.18 * D) & (b > -0.40 * D) & (np.abs(a) < 0.30 * D)
            skin_l = float(np.median(lum[cheek])) if cheek.sum() > 20 else 150.0
            skin_c = float(np.median(chroma[cheek])) if cheek.sum() > 20 else 45.0
            is_sclera = is_sclera | (valid & (lum > skin_l + 6.0) & (chroma < max(skin_c - 10.0, 26.0)))
            is_iris = valid & (lum < skin_l - 25.0)
            is_skin_tex = valid & (~is_sclera) & (~is_iris) & (lum > skin_l - 18.0) & (chroma > max(12.0, skin_c - 14.0))

        if style == "pixar" and used_sphere:
            # Sclera on the eyeball (not overhanging lid) reinforces full opening across any interior iris ring!
            sc_ok = is_sclera & (res < t_out) & (r_ell < 0.98)
            cap_fg += np.where(sc_ok, 2.2, 0.0)
            # Clear skin texture outside inner eyeball resists leaking past soft lower lids
            cap_bg += np.where(is_skin_tex & (res > 0.4 * t_in) & (r_ell > 0.35), 1.4, 0.0)
        elif style == "semi_real" or not used_sphere:
            ball_gate = (np.abs(res) < t_out) if used_sphere else (r_ell < 0.90)
            is_eye_tex = (is_sclera | is_iris) & (r_ell < 0.92) & ball_gate
            w_tex = 1.6 if used_sphere else 3.0
            cap_fg += np.where(is_eye_tex, w_tex, 0.0)
            cap_bg += np.where(is_skin_tex & (r_ell > 0.25), 1.2 * w_tex, 0.0)
            cap_bg += np.where((~is_eye_tex) & (r_ell > 0.38), 0.7 * w_tex, 0.0)
        if not used_sphere:
            cap_bg += np.where((~valid) | (r_ell > 1.0), BIG, 0.0)
            cap_fg[H // 2 - 2:H // 2 + 3, W // 2 - 2:W // 2 + 3] += BIG

    g.add_grid_tedges(nodes, cap_fg, cap_bg)
    g.maxflow()
    O = g.get_grid_segments(nodes) == False  # source side = foreground (True in PyMaxflow means sink!)
    # Wait: verify PyMaxflow convention: get_grid_segments returns False for source (cap_fg), True for sink (cap_bg)!
    O = ndi.binary_fill_holes(O)
    lb, n = ndi.label(O)
    if n == 0:
        return np.zeros((H, W), bool), used_sphere
    # Pick component nearest to center (H//2, W//2) with largest overlap
    cen_box = lb[H // 2 - int(0.1 * D * ppm):H // 2 + int(0.1 * D * ppm),
                 W // 2 - int(0.1 * D * ppm):W // 2 + int(0.1 * D * ppm)]
    cen_ids = cen_box[cen_box > 0]
    if len(cen_ids):
        pick = int(np.bincount(cen_ids).argmax())
    else:
        sz = ndi.sum(O, lb, range(1, n + 1))
        pick = 1 + int(np.argmax(sz))
    O = lb == pick
    # Tiny opening (0.006*D ~ 0.08mm) drops hairline leaks while preserving sharp pointed corners!
    r_op = max(1, int(round(0.006 * D * ppm)))
    O = ndi.binary_opening(O, iterations=r_op)
    lb, n = ndi.label(O)
    if n:
        O = lb == (1 + int(np.argmax(ndi.sum(O, lb, range(1, n + 1)))))
    # Vertical-convex almond hull removes local iris-lip/lid-bump notches cleanly!
    O = _vertical_convex_almond(O)
    # Light smooth (0.006*D ~ 0.08mm)
    O = ndi.gaussian_filter(O.astype(np.float32), max(1.0, 0.006 * D * ppm)) > 0.5
    return O, used_sphere


def _detect_tex_iris_and_catchlight(O, tex, lab, half, ppm, D, black_idx, white_idx):
    """Measure texture iris center & catchlight side (+1 right / -1 left) inside traced opening O."""
    H, W = O.shape
    ys, xs = np.nonzero(O)
    if not len(xs):
        return None, 0.0
    if tex is not None:
        lum = tex.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
        lo_vals = lum[O]
        # Iris = darkest ~45% inside opening (or below midpoint of bimodal sclera/iris luminance)
        p15, p85 = float(np.percentile(lo_vals, 15)), float(np.percentile(lo_vals, 85))
        thr = 0.5 * (p15 + p85)
        dark = O & (lum < thr)
        dark = ndi.binary_fill_holes(ndi.binary_opening(dark, iterations=max(1, int(0.01 * D * ppm))))
        lb, n = ndi.label(dark)
        if n:
            dark = lb == (1 + int(np.argmax(ndi.sum(dark, lb, range(1, n + 1)))))
            # Convex hull restores the full iris circle centroid even when a large catchlight bites the iris rim!
            dark_full = convex_hull_image(dark) & O
            iy, ix = ndi.center_of_mass(dark_full if dark_full.sum() >= 10 else dark)
            ia = (ix + 0.5) / ppm - half
            ib = half - (iy + 0.5) / ppm
            # Catchlight = brightest specular spot strictly inside the convex iris hull!
            ir_l = lum[dark_full] if dark_full.sum() >= 10 else lum[dark]
            bright = dark_full & (lum > max(float(np.percentile(ir_l, 88)), float(np.min(ir_l)) + 38.0))
            # Restrict to upper half of iris (catchlights sit in upper quadrants!)
            yy, xx = np.mgrid[0:H, 0:W]
            bright_up = bright & (yy < iy + 0.03 * D * ppm)
            catch_dx = 0.0
            if bright_up.sum() >= 3:
                _, cx_b = ndi.center_of_mass(bright_up)
                catch_dx = float((cx_b - ix) / ppm)
            return (float(ia), float(ib)), catch_dx
    # Fallback to existing black label inside O
    blk = O & (lab == black_idx)
    if blk.sum() >= 10:
        blk = ndi.binary_fill_holes(blk)
        iy, ix = ndi.center_of_mass(blk)
        return (float((ix + 0.5) / ppm - half), float(half - (iy + 0.5) / ppm)), 0.0
    return None, 0.0


def _build_lash_sdf(O, sd_open, Hm, cl, cr, lw, side, half, ppm, D, style):
    """Nozzle-safe perpendicular upper lash + smooth closed outer wing (no spiky dots!).

    side: -1 for viewer-left eye (outer = -u), +1 for viewer-right eye (outer = +u).
    """
    H, W = O.shape
    yy, xx = np.mgrid[0:H, 0:W]
    a = (xx + 0.5) / ppm - half
    b = half - (yy + 0.5) / ppm
    (a0, b0), (a1, b1) = cl, cr
    ow = max(a1 - a0, 1e-4)
    line = b - (b0 + (b1 - b0) * (a - a0) / ow)

    # Smooth taper toward inner corner (side=-1 -> inner is a1; side=+1 -> inner is a0)
    if side < 0:
        s_in = np.clip((a1 - a) / ow, 0.0, 1.0)     # 0 at inner corner, 1 at outer corner
        s_out = np.clip((a - a0) / ow, 0.0, 1.0)
    else:
        s_in = np.clip((a - a0) / ow, 0.0, 1.0)
        s_out = np.clip((a1 - a) / ow, 0.0, 1.0)

    if style == "pixar":
        # Full lash over outer 78%, smooth taper toward inner corner, dropped where < 0.25 mm (printable!)
        t_in = np.clip(s_in / 0.24, 0.0, 1.0) ** 0.65
        t_out = np.clip(s_out / 0.10, 0.0, 1.0) ** 0.5
        t_loc = lw * t_in * (0.65 + 0.35 * t_out)
        # True perpendicular band outside upper lid (sd_open > -0.04 mm, sd_open < t_loc)
        band = (sd_open > -0.04) & (sd_open < t_loc) & (t_loc >= 0.24) & (line > -0.02 * D)

        # Auto-detect sculpted outer lash wing ridges (top-hat on Hm connected to upper lid!)
        k = max(5, int(round(0.055 * D * ppm)) | 1)
        th = cv2.morphologyEx(_fill_nan(Hm).astype(np.float32), cv2.MORPH_TOPHAT,
                              cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        amid = 0.5 * (a0 + a1)
        outer = side * (a - amid) > -0.15 * ow
        comb = (th > max(0.045, 0.0035 * D)) & (sd_open > 0.25) & (sd_open < 0.17 * D) & (line > -0.045 * D) & outer
        comb = ndi.binary_opening(comb, iterations=max(1, int(0.04 * ppm)))
        lb, _ = ndi.label(comb | band)
        keep_l = np.unique(lb[band])
        Lmask = np.isin(lb, keep_l[keep_l > 0])
        # Close individual lash teeth into ONE solid smooth wing (0.42 mm closing disk!)
        rc = max(2, int(round(0.42 * ppm)))
        yk, xk = np.mgrid[-rc:rc + 1, -rc:rc + 1]
        Lmask = ndi.binary_closing(Lmask, structure=(yk * yk + xk * xk) <= rc * rc) & (sd_open > -0.04)
        # Drop thin sub-nozzle spikes (< 0.22 mm radius) while keeping core band
        ro = max(1, int(round(0.20 * ppm)))
        yk, xk = np.mgrid[-ro:ro + 1, -ro:ro + 1]
        Lmask = ndi.binary_opening(Lmask, structure=(yk * yk + xk * xk) <= ro * ro) | band
        Lmask = (ndi.gaussian_filter(Lmask.astype(np.float32), max(1.0, 0.12 * ppm)) > 0.5) & (sd_open > -0.04)
    else:
        # Semi-realistic (EXP-097): clean nozzle-safe 0.40 mm upper lid lash tapering to inner corner + short flick
        t_loc = lw * (0.45 + 0.55 * (s_in ** 0.8)) * (np.clip(s_in / 0.15, 0.0, 1.0) ** 0.6)
        band = (sd_open > -0.05) & (sd_open < t_loc) & (t_loc >= 0.20) & (line > -0.01 * D)
        # Short outer flick (0.50 mm past outer corner along lid tangent)
        outer_a, outer_b = (a0, b0) if side < 0 else (a1, b1)
        u_past = (a - outer_a) * side
        wing_len = 0.50
        b_wing = outer_b + np.clip(u_past / wing_len, 0.0, 1.0) * 0.10
        wing = (u_past >= -0.05) & (u_past < wing_len) & (b >= b_wing - 0.04) & (b <= b_wing + lw * (1.0 - np.clip(u_past / wing_len, 0.0, 1.0)))
        Lmask = (ndi.gaussian_filter((band | wing).astype(np.float32), max(0.8, 0.06 * ppm)) > 0.5) & (sd_open > -0.05)

    return _mask_sdf(Lmask, ppm, smooth_mm=0.04), float((Lmask & ~band).sum() / (ppm * ppm))


def stage1_eyes(V, F, L, arrays, heads, person, person_order, face_rgb, style,
                skin_idx, black_idx, white_idx, hair_keep, glasses_keep,
                overrides: dict | None = None, debug_dir: Path | None = None):
    """Trace and cut both eyes of every head cleanly into the 3D mesh."""
    prot = arrays["prot"]
    report = {}
    eye_info = {}
    overrides = overrides or {}

    for pid, hd in heads.items():
        ov = overrides.get(pid, {})
        pidx = person_order.index(pid) if (person_order and pid in person_order) else None
        org, eu, ev, en, D = hd["origin"], hd["right"], hd["up"], hd["normal"], hd["interocular_mm"]
        ppm = float(np.clip(560.0 / D, 40.0, 65.0))
        half = 0.56 * D

        # Compute vertex normals once on the local head submesh for sphere fitting
        # Always read LIVE arrays (previous heads' cut_split calls grow F/arrays!)
        per_cur = arrays["person"]
        gl_cur = arrays["glasses"]
        hk_cur = arrays["hair"]
        pm = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
        cen_all = V[F].mean(1)
        head_f = np.flatnonzero(pm & (np.linalg.norm(cen_all - org[None], axis=1) < 2.2 * D) & ~gl_cur)
        if not len(head_f):
            continue
        Vh, Fh, vh_map = _submesh(V, F, head_f)
        Nh, Ah = meshops.face_normals_areas(Vh, Fh)
        vnh = np.zeros_like(Vh)
        for k in range(3):
            np.add.at(vnh, Fh[:, k], Nh * Ah[:, None])
        vnh /= np.maximum(np.linalg.norm(vnh, axis=1, keepdims=True), 1e-12)
        Lh = L[head_f]
        Ch = face_rgb[arrays["parent"][head_f]] if (face_rgb is not None and arrays["parent"] is not None) else None
        hk_h = hk_cur[head_f]
        # Exclude large hair mass from eye height map so stray bangs don't break sphere/mincut
        non_hair = np.flatnonzero(~hk_h)
        if len(non_hair) > 200:
            Vnh_sub, Fnh_sub, _ = _submesh(Vh, Fh, non_hair)
            Lnh_sub = Lh[non_hair]
            Cnh_sub = Ch[non_hair] if Ch is not None else None
        else:
            Vnh_sub, Fnh_sub, Lnh_sub, Cnh_sub = Vh, Fh, Lh, Ch

        tree_h = cKDTree(Vh)
        # 1. Fit BOTH physical eyeball spheres FIRST, then refine head frame (eu, en, ev, D) from 3D eyeball centers!
        sph_pair = {}
        for side_nm, seed_3d in (("eye_l", hd["eye_l_3d"]), ("eye_r", hd["eye_r_3d"])):
            vi = np.array(tree_h.query_ball_point(seed_3d, 0.55 * D), dtype=np.int64)
            sph_pair[side_nm] = _fit_sphere_irls(Vh[vi], vnh[vi], seed_3d, eu, ev, en, D, style=style) if len(vi) >= 60 else None

        if sph_pair["eye_l"] is not None and sph_pair["eye_r"] is not None:
            sc_l, sc_r = sph_pair["eye_l"]["sc"], sph_pair["eye_r"]["sc"]
            d_sc = float(np.linalg.norm(sc_r - sc_l))
            if 0.70 * D <= d_sc <= 1.45 * D:
                eu_s = (sc_r - sc_l) / d_sc
                if float(eu_s @ eu) > 0.85:
                    eu = eu_s
                    D = d_sc
                    en = en - (en @ eu) * eu
                    en /= max(float(np.linalg.norm(en)), 1e-9)
                    ev = np.cross(en, eu)
                    if ev[2] < 0:
                        ev = -ev
                    ev /= np.linalg.norm(ev)
                    org = 0.5 * (sc_l + sc_r) + 0.5 * (sph_pair["eye_l"]["sr"] + sph_pair["eye_r"]["sr"]) * en
                    hd["origin"] = org
                    hd["right"] = eu
                    hd["up"] = ev
                    hd["normal"] = en
                    hd["interocular_mm"] = D
                    hd["eye_l_3d"] = sc_l + sph_pair["eye_l"]["sr"] * en
                    hd["eye_r_3d"] = sc_r + sph_pair["eye_r"]["sr"] * en
                    ppm = float(np.clip(560.0 / D, 40.0, 65.0))
                    half = 0.56 * D

        traced = {}
        for side_nm, seed_3d, side_sgn in (("eye_l", hd["eye_l_3d"], -1), ("eye_r", hd["eye_r_3d"], 1)):
            e_sph = sph_pair[side_nm]
            if e_sph is not None:
                c_eye = e_sph["sc"] + e_sph["sr"] * en
            else:
                c_eye = seed_3d.copy()
            # 2. Exact GPU orthographic height/label/texture maps in the SHARED eyeball-locked head-normal frame!
            Hm, ids = _ortho_raster(Vnh_sub, Fnh_sub, c_eye, eu, ev, en, half, half, ppm)
            valid = ids >= 0
            idc = np.where(valid, ids, 0)
            lab_m = np.where(valid, Lnh_sub[idc], -1)
            tex_m = np.where(valid[..., None], Cnh_sub[idc], 0) if Cnh_sub is not None else None

            O, used_sph = _trace_one_eye_opening(
                Hm, tex_m, lab_m, e_sph, c_eye, eu, ev, en, half, ppm, D, style, white_idx, black_idx, skin_idx
            )
            # General iris-dome collapse guard: a Pixar eye opening is NEVER narrower than 0.36 * D!
            # If sphere fit locked onto an interior sculpted iris dome, immediately re-trace with concave-crease + sclera!
            if style == "pixar" and used_sph and O.any():
                _, ox_t = np.nonzero(O)
                if (ox_t.max() - ox_t.min() + 1) / ppm < 0.36 * D:
                    O2, _ = _trace_one_eye_opening(
                        Hm, tex_m, lab_m, None, c_eye, eu, ev, en, half, ppm, D, style, white_idx, black_idx, skin_idx
                    )
                    if O2.sum() > O.sum():
                        O, used_sph = O2, False
            if O.sum() < 20:
                traced[side_nm] = None
                continue
            sd0 = _mask_sdf(O, ppm, smooth_mm=max(0.04, 0.004 * D))
            cm = np.array(ndi.center_of_mass(O))
            iris_tex, catch_dx = _detect_tex_iris_and_catchlight(O, tex_m, lab_m, half, ppm, D, black_idx, white_idx)
            traced[side_nm] = {
                "c": c_eye, "sph": e_sph, "used_sph": used_sph, "Hm": Hm, "tex": tex_m, "lab": lab_m,
                "O0": O, "sd0": sd0, "cm": cm, "iris_tex": iris_tex, "catch_dx": catch_dx, "side": side_sgn,
            }

        if traced.get("eye_l") is None or traced.get("eye_r") is None:
            report[pid] = {"status": "FAIL", "reason": "eye opening trace failed"}
            continue

        # Bilateral collapse guard: if one Pixar eye is < 65% the area of its partner, re-trace the smaller eye without sphere!
        aL0, aR0 = float(traced["eye_l"]["O0"].sum()), float(traced["eye_r"]["O0"].sum())
        if style == "pixar" and min(aL0, aR0) < 0.65 * max(aL0, aR0):
            small_k = "eye_l" if aL0 < aR0 else "eye_r"
            A_s = traced[small_k]
            if A_s["used_sph"]:
                O2, _ = _trace_one_eye_opening(
                    A_s["Hm"], A_s["tex"], A_s["lab"], None, A_s["c"], eu, ev, en, half, ppm, D, style, white_idx, black_idx, skin_idx
                )
                if O2.sum() > A_s["O0"].sum():
                    A_s["O0"] = O2
                    A_s["used_sph"] = False
                    A_s["sd0"] = _mask_sdf(O2, ppm, smooth_mm=max(0.04, 0.004 * D))
                    A_s["cm"] = np.array(ndi.center_of_mass(O2))
                    A_s["iris_tex"], A_s["catch_dx"] = _detect_tex_iris_and_catchlight(O2, A_s["tex"], A_s["lab"], half, ppm, D, black_idx, white_idx)

        # 3. Smart Bilateral Mirroring in the shared head frame!
        # Align mirrored partner SDF to this eye's centroid; blend fully when close (<= 0.045 D),
        # otherwise cap deviation at +-0.018 D so it never floats off an asymmetric sculpt!
        for me, other in (("eye_l", "eye_r"), ("eye_r", "eye_l")):
            A, B = traced[me], traced[other]
            sd1, cm1 = A["sd0"], A["cm"]
            W_im = sd1.shape[1]
            sd2_m = B["sd0"][:, ::-1]
            cm2_m = np.array([B["cm"][0], W_im - 1.0 - B["cm"][1]])
            sd2_al = ndi.shift(sd2_m, cm1 - cm2_m, order=1, mode="nearest")
            near_edge = np.abs(sd1) < 0.03 * D
            dev = float(np.percentile(np.abs(sd1 - sd2_al)[near_edge], 95)) / 2.0 if near_edge.any() else 0.0
            if dev <= 0.045 * D:
                sd_sym = 0.5 * (sd1 + sd2_al)
            else:
                delta = np.clip(0.5 * (sd2_al - sd1), -0.018 * D, 0.018 * D)
                sd_sym = sd1 + delta
            # Semi-real narrow smiling eye: gentle 0.16 mm lower-lid drop at center so opening doesn't collapse
            O_fin = sd_sym < 0.0
            ys, xs = np.nonzero(O_fin)
            if not len(xs):
                O_fin = A["O0"]; sd_sym = sd1; ys, xs = np.nonzero(O_fin)
            iL, iR = int(xs.argmin()), int(xs.argmax())
            cl = ((xs[iL] + 0.5) / ppm - half, half - (ys[xs == xs[iL]].mean() + 0.5) / ppm)
            cr = ((xs[iR] + 0.5) / ppm - half, half - (ys[xs == xs[iR]].mean() + 0.5) / ppm)
            ow = float((xs.max() - xs.min() + 1) / ppm)
            oh = float((ys.max() - ys.min() + 1) / ppm)
            if style == "semi_real" and oh < 1.85:
                # Gently widen narrow smiling slit downward by 0.18 mm * sin(pi*t) (EXP-097)
                H_im = sd_sym.shape[0]
                yy, xx = np.mgrid[0:H_im, 0:W_im]
                aa = (xx + 0.5) / ppm - half
                bb = half - (yy + 0.5) / ppm
                t_u = np.clip((aa - cl[0]) / max(cr[0] - cl[0], 1e-4), 0.0, 1.0)
                mid_b = 0.5 * (cl[1] + cr[1])
                drop = np.where((bb < mid_b) & (aa > cl[0]) & (aa < cr[0]), 0.18 * np.sin(np.pi * t_u), 0.0)
                sd_sym = sd_sym - drop
                O_fin = sd_sym < 0.0
                ys, xs = np.nonzero(O_fin)
                oh = float((ys.max() - ys.min() + 1) / ppm)
            A.update(sd=sd_sym, O=O_fin, cl=cl, cr=cr, ow=ow, oh=oh, area=float(O_fin.sum() / (ppm * ppm)), sym_dev=dev)

        # 4. Shared Iris Radius, Symmetric Gaze, Auto Catchlight Side, & Nozzle-Safe Lash!
        mean_oh = 0.5 * (traced["eye_l"]["oh"] + traced["eye_r"]["oh"])
        mean_ow = 0.5 * (traced["eye_l"]["ow"] + traced["eye_r"]["ow"])

        if style == "pixar":
            # RULES 4.9 + r15 refinement: iris cleanly kisses both lids while leaving crisp white on BOTH sides
            R_iris = float(ov.get("iris_k", 0.47)) * mean_oh
            inner_gap = max(0.45, 0.038 * D)
            outer_gap = max(0.28, 0.024 * D)
            # Ensure R_iris leaves room for inner + outer sclera margins
            max_R_fit = 0.5 * (mean_ow - inner_gap - outer_gap)
            if max_R_fit > 0.30 * mean_oh:
                R_iris = min(R_iris, max_R_fit)
            lw = float(ov.get("lash_w", max(0.48, 0.062 * D)))
            # Auto catchlight side from texture highlights across both eyes (+1 upper-right, -1 upper-left)
            if "catch_x" in ov:
                catch_x = float(ov["catch_x"])
            else:
                cdx = [traced[k]["catch_dx"] for k in ("eye_l", "eye_r") if abs(traced[k]["catch_dx"]) > 0.04 * R_iris]
                catch_x = -1.0 if (cdx and np.mean(cdx) < 0.0) else 1.0
            dot_r = float(ov.get("dot_r", max(0.42 if 0.32 * R_iris >= 0.42 else 0.30 * R_iris, 0.30 * R_iris)))
            # Auto common gaze offset from convex-hull texture irises (same direction on both eyes!)
            if "gaze_x" in ov:
                g_common = float(ov["gaze_x"])
            else:
                g_vals = []
                for k in ("eye_l", "eye_r"):
                    if traced[k]["iris_tex"] is not None:
                        mid_a = 0.5 * (traced[k]["cl"][0] + traced[k]["cr"][0])
                        g_vals.append((traced[k]["iris_tex"][0] - mid_a) / max(traced[k]["ow"], 1e-4))
                g_common = float(np.clip(np.mean(g_vals), -0.09, 0.09)) if g_vals else 0.0
                # Deadband for frontal gaze: tiny < 3.5% drift snaps to clean symmetrical dead-center!
                if abs(g_common) < 0.035:
                    g_common = 0.0
        else:
            # Semi-realistic (RULES 4.10 + EXP-097 narrow smiling eye refinement)
            iris_k = float(ov.get("iris_k", 0.58 if mean_oh < 2.2 else 0.78))
            R_iris = iris_k * mean_oh
            inner_gap = max(0.55, 0.045 * D)
            outer_gap = max(0.45, 0.035 * D)
            lw = float(ov.get("lash_w", 0.40))
            catch_x = float(ov.get("catch_x", 0.0))
            dot_r = float(ov.get("dot_r", 0.0))
            g_common = float(ov.get("gaze_x", 0.0))

        # 5. Cut & paint BOTH eyes into the 3D mesh cleanly!
        zone_mm = 0.19 * D
        eye_rep = {}
        eye_info[pid] = {}
        for side_nm in ("eye_l", "eye_r"):
            A = traced[side_nm]
            c_eye = A["c"]
            mid_a = 0.5 * (A["cl"][0] + A["cr"][0])
            ia = mid_a + g_common * A["ow"]
            # Clamp ia so BOTH inner and outer sclera margins are guaranteed!
            cin = A["cr"] if A["side"] < 0 else A["cl"]
            cout = A["cl"] if A["side"] < 0 else A["cr"]
            col0 = int(np.clip(round((ia + half) * ppm), 0, A["O"].shape[1] - 1))
            rows0 = np.nonzero(A["O"][:, col0])[0]
            if not len(rows0):
                rows0 = np.nonzero(A["O"])[0]
            top_b = half - (rows0.min() + 0.5) / ppm
            bot_b = half - (rows0.max() + 0.5) / ppm
            ib = 0.5 * (top_b + bot_b) if style == "pixar" else (bot_b + R_iris - 0.06)

            for _ in range(160):
                if math.hypot(cin[0] - ia, cin[1] - ib) - R_iris >= inner_gap:
                    break
                ia += -0.02 if A["side"] < 0 else 0.02
            for _ in range(160):
                if math.hypot(cout[0] - ia, cout[1] - ib) - R_iris >= outer_gap:
                    break
                ia += 0.02 if A["side"] < 0 else -0.02
            col1 = int(np.clip(round((ia + half) * ppm), 0, A["O"].shape[1] - 1))
            rows1 = np.nonzero(A["O"][:, col1])[0]
            if len(rows1):
                top_b = half - (rows1.min() + 0.5) / ppm
                bot_b = half - (rows1.max() + 0.5) / ppm
                ib = 0.5 * (top_b + bot_b) if style == "pixar" else (bot_b + R_iris - 0.06)

            lash_sd, wing_mm2 = _build_lash_sdf(A["O"], A["sd"], A["Hm"], A["cl"], A["cr"], lw, A["side"], half, ppm, D, style)
            dc_a = ia + catch_x * 0.38 * R_iris
            dc_b = ib + 0.38 * R_iris
            # Ensure catchlight sits cleanly inside the upper lid opening (never clipped into a sliver!)
            if dot_r > 0.0:
                for _ in range(25):
                    sd_c = float(_sample_img(A["sd"], np.array([dc_a]), np.array([dc_b]), half, half, ppm)[0])
                    if sd_c <= -(dot_r + 0.06):
                        break
                    dc_b -= 0.04
                    dc_a = ia + 0.92 * (dc_a - ia)
            dc = (dc_a, dc_b)

            def eval_eye(P):
                d = P - c_eye[None]
                aa = d @ eu; bb = d @ ev; hh = d @ en
                inb = (np.abs(aa) < half - 0.25) & (np.abs(bb) < half - 0.25)
                dd = np.full(len(aa), 99.0, np.float32)
                top = np.full(len(aa), -99.0, np.float32)
                ls = np.full(len(aa), 99.0, np.float32)
                if inb.any():
                    dd[inb] = _sample_img(A["sd"], aa[inb], bb[inb], half, half, ppm)
                    top[inb] = _sample_img(_fill_nan(A["Hm"]), aa[inb], bb[inb], half, half, ppm)
                    ls[inb] = _sample_img(lash_sd, aa[inb], bb[inb], half, half, ppm)
                ok = inb & (dd < zone_mm) & (hh - top < 0.05 * D) & (hh - top > -0.15 * D)
                fi = np.hypot(aa - ia, bb - ib) - R_iris
                fields = [dd, ls, fi]
                cls = np.full(len(aa), skin_idx, np.int16)
                cls[(dd > 0.0) & (ls < 0.0)] = black_idx
                cls[dd <= 0.0] = white_idx
                cls[(dd <= 0.0) & (fi < 0.0)] = black_idx
                if dot_r > 0.0:
                    fd = np.hypot(aa - dc[0], bb - dc[1]) - dot_r
                    fields.append(fd)
                    cls[(dd <= 0.0) & (fi < 0.0) & (fd < 0.0)] = white_idx
                return ok, fields, cls, dd

            # Conforming 3D cuts along all contour fields (skip glasses_keep and hair_keep!)
            n_fields = 4 if dot_r > 0.0 else 3
            arr_keys = list(arrays.keys())
            for fk in range(n_fields):
                per_cur = arrays["person"]
                gl_cur = arrays["glasses"]
                hk_cur = arrays["hair"]
                pm_c = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
                v_ok = np.zeros(len(V), bool)
                v_ok[F[pm_c].ravel()] = True
                v_ok[F[gl_cur | hk_cur].ravel()] = False
                vm = np.flatnonzero((np.linalg.norm(V - c_eye[None], axis=1) < 0.65 * D) & v_ok)
                if not len(vm):
                    continue
                ok, fields, _, _ = eval_eye(V[vm])
                s = np.full(len(V), np.nan, np.float64)
                s[vm[ok]] = fields[fk][ok]
                arr_list = [L] + [arrays[k] for k in arr_keys if arrays[k] is not None]
                non_null_keys = [k for k in arr_keys if arrays[k] is not None]
                V, F, arr_out, _ = cut_split(V, F, s, arr_list, tmin=0.06)
                L = arr_out[0]
                for idx_k, k_nm in enumerate(non_null_keys):
                    arrays[k_nm] = arr_out[1 + idx_k]

            # Paint face labels cleanly inside the eye zone (protecting glasses & hair!)
            cen = V[F].mean(1)
            per_cur = arrays["person"]
            gl_cur = arrays["glasses"]
            hk_cur = arrays["hair"]
            pm_c = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
            fsel = np.flatnonzero((np.linalg.norm(cen - c_eye[None], axis=1) < 0.65 * D) & pm_c & ~gl_cur & ~hk_cur)
            if len(fsel):
                ok, _, cls, dd = eval_eye(cen[fsel])
                # Never overwrite brows sitting above the lash zone: keep skin-ring clear strictly below top of lash + 0.04*D
                L[fsel[ok]] = cls[ok]
                # Protect ONLY the traced eye opening & upper lash (NOT bare forehead skin 2 mm above the eye,
                # which overlaps close-set semi-real brows like teal_shirt_bust!)
                arrays["prot"][fsel[ok & ((dd <= 0.0) | (cls == black_idx))]] = True
                # Clean any old stray white flecks in outer eye ring (e.g., lash flick white bleed!)
                stray_w = ok & (dd > 0.05) & (L[fsel] == white_idx)
                L[fsel[stray_w]] = skin_idx

            # Store eye geometry for Stage 2 brow lower-bound exclusion!
            ys_o, xs_o = np.nonzero(A["O"])
            top_v_eye = float(half - ys_o.min() / ppm)
            eye_info[pid][side_nm] = {
                "c": c_eye, "top_v_world": c_eye + top_v_eye * ev, "ow": A["ow"], "oh": A["oh"], "lw": lw,
            }
            eye_rep[side_nm] = {
                "open_w": round(A["ow"], 2), "open_h": round(A["oh"], 2), "area_mm2": round(A["area"], 2),
                "iris_r": round(R_iris, 2), "dot_r": round(dot_r, 2), "catch_x": catch_x,
                "lash_w": round(lw, 2), "wing_mm2": round(wing_mm2, 2), "used_sphere": bool(A["used_sph"]),
                "sym_dev_mm": round(A["sym_dev"], 3),
            }
            if debug_dir is not None:
                debug_dir.mkdir(parents=True, exist_ok=True)
                vis = cv2.cvtColor(np.clip(128 + _crease_map(A["Hm"], ppm) * 25, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
                cn, _ = cv2.findContours(A["O"].astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
                cv2.drawContours(vis, cn, -1, (0, 220, 0), 1)
                cn2, _ = cv2.findContours((lash_sd < 0).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
                cv2.drawContours(vis, cn2, -1, (255, 100, 0), 1)
                ix_p = int(round((ia + half) * ppm)); iy_p = int(round((half - ib) * ppm))
                cv2.circle(vis, (ix_p, iy_p), int(round(R_iris * ppm)), (0, 0, 255), 1)
                cv2.imwrite(str(debug_dir / f"eye_{pid}_{side_nm}.jpg"), vis)

        report[pid] = eye_rep
        print(f"  [eyes] {pid}: L={eye_rep['eye_l']['open_w']}x{eye_rep['eye_l']['open_h']} "
              f"R={eye_rep['eye_r']['open_w']}x{eye_rep['eye_r']['open_h']} "
              f"iris_r={R_iris:.2f} catch_x={catch_x:+.0f} sph={eye_rep['eye_l']['used_sphere']}/{eye_rep['eye_r']['used_sphere']}",
              flush=True)
    return V, F, L, arrays, report, eye_info


# ------------------------------------------------------------------ Stage 2: 3D Relief Brows + Pad-Wall Completion ---
def _trace_one_brow_plateau(Hm, tex, lab, eye_top_b, half, ppm, D, black_idx, skin_idx, style, hk_m=None):
    """Quadratic skull-baseline 3D brow plateau + concave foot-crease PyMaxflow min-cut (hair-touching safe!)."""
    H, W = Hm.shape
    yy, xx = np.mgrid[0:H, 0:W]
    a = (xx + 0.5) / ppm - half
    b = half - (yy + 0.5) / ppm
    valid = np.isfinite(Hm)
    if valid.sum() < 400:
        return None
    if hk_m is None:
        hk_m = np.zeros((H, W), bool)

    # Strict anatomical brow band: just above upper lid+lash (low margin keeps arched outer tails!), below hairline
    b_lo = eye_top_b + 0.10
    b_hi = eye_top_b + 0.48 * D
    band = valid & (~hk_m) & (b > b_lo) & (b < b_hi) & (np.abs(a) < 0.54 * D)
    if band.sum() < 100:
        return None

    # Scale-normalized morphological top-hat (disk radius ~0.18*D = brow width scale -> follows curved skull/temples!)
    ds = 2
    h_ds = _fill_nan(Hm)[::ds, ::ds].astype(np.float32)
    r_th = max(3, int(round(0.18 * D * ppm / ds)))
    yk, xk = np.mgrid[-r_th:r_th + 1, -r_th:r_th + 1]
    fp = (yk * yk + xk * xk) <= r_th * r_th
    th_ds = h_ds - ndi.grey_opening(h_ds, footprint=fp)
    th = cv2.resize(th_ds, (W, H), interpolation=cv2.INTER_LINEAR)

    # Combine sculpted relief ridge + dark texture/label signal inside the anatomical brow band
    rel_thr = max(0.08, 0.008 * D) if style == "pixar" else max(0.05, 0.004 * D)
    cand_geo = band & (th > rel_thr)
    cand_col = band & (lab == black_idx)
    is_bright_skin = valid & (lab == skin_idx)
    if tex is not None:
        lum = tex.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
        sk_ref = valid & (~hk_m) & (b < b_lo) & (b > eye_top_b - 0.15 * D)
        if sk_ref.sum() < 50:
            sk_ref = valid & (~hk_m) & (lab == skin_idx)
        skin_l = float(np.median(lum[sk_ref])) if sk_ref.sum() > 20 else 150.0
        col_thr = 22.0 if style == "pixar" else 11.0
        cand_col = cand_col | (band & (lum < skin_l - col_thr))
        is_bright_skin = valid & (~cand_col) & (lum > skin_l - (14.0 if style == "pixar" else 7.0))

    # Best seed: overlap of relief AND dark colour (or colour/relief fallback)
    seed0 = cand_geo & cand_col
    if style == "semi_real" and cand_col.sum() > int(1.5 * ppm * ppm):
        seed0 = cand_col
    elif seed0.sum() < int(1.5 * ppm * ppm):
        seed0 = cand_col if cand_col.sum() > int(1.5 * ppm * ppm) else cand_geo
    seed0 = ndi.binary_opening(seed0, iterations=max(1, int(0.07 * ppm)))
    lb, n = ndi.label(seed0)
    if n == 0:
        return None

    # Score candidate brow components: centered horizontally above eye, horizontal elongation, strong relief
    best = None
    for i in range(1, n + 1):
        m = lb == i
        sz = float(m.sum() / (ppm * ppm))
        if sz < 0.012 * D * D or sz > 0.45 * D * D:
            continue
        ys, xs = np.nonzero(m)
        w_mm = (xs.max() - xs.min() + 1) / ppm
        h_mm = (ys.max() - ys.min() + 1) / ppm
        if w_mm < 0.22 * D:
            continue
        cx_mm = (xs.mean() + 0.5) / ppm - half
        touch_top = (ys.min() <= int((half - b_hi) * ppm) + 3)
        rel_med = float(np.median(th[m]))
        sc = sz * (1.0 + 3.0 * rel_med) * max(0.2, 1.0 - abs(cx_mm) / (0.45 * D)) * (0.35 if touch_top else 1.0)
        if w_mm > 1.2 * h_mm:
            sc *= 1.4
        if best is None or sc > best[0]:
            best = (sc, m, rel_med)
    if best is None:
        return None
    seed = best[1]

    # Tight Local Quadratic Skull-Curvature-Cancelled Baseline:
    # Fit strictly on bare forehead skin in a narrow collar (0.06*D .. 0.24*D) around `seed` ABOVE the eye socket
    # so curved temples/eye sockets never bias the baseline!
    Hm_sm = cv2.GaussianBlur(_fill_nan(Hm).astype(np.float32), (0, 0), max(0.8, 0.025 * ppm))
    k_in = max(5, int(round(0.12 * D * ppm)) | 1)
    k_out = max(9, int(round(0.32 * D * ppm)) | 1)
    d_in = cv2.dilate(seed.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_in, k_in))) > 0
    d_out = cv2.dilate(seed.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_out, k_out))) > 0
    fit_ring = d_out & (~d_in) & valid & (~hk_m) & is_bright_skin & (b > eye_top_b + 0.04 * D)
    if fit_ring.sum() < 100:
        fit_ring = d_out & (~d_in) & valid & (~hk_m) & (b > eye_top_b + 0.02 * D)
    if fit_ring.sum() >= 30:
        fa_r = a[fit_ring].astype(np.float64)
        fb_r = b[fit_ring].astype(np.float64)
        fh_r = Hm_sm[fit_ring].astype(np.float64)
        step = max(1, len(fa_r) // 3000)
        fa_s, fb_s, fh_s = fa_r[::step], fb_r[::step], fh_r[::step]
        X_s = np.column_stack([np.ones_like(fa_s), fa_s, fb_s, fa_s * fa_s, fa_s * fb_s, fb_s * fb_s])
        w_ir = np.ones(len(fa_s), np.float64)
        coef = np.zeros(6, np.float64)
        for _ in range(3):
            sw = np.sqrt(w_ir)[:, None]
            coef = np.linalg.lstsq(X_s * sw, fh_s * sw[:, 0], rcond=None)[0]
            r_fit = fh_s - X_s @ coef
            w_ir = 1.0 / np.maximum(np.abs(r_fit) / 0.12, 1.0)
        q_base = (coef[0] + coef[1] * a + coef[2] * b + coef[3] * a * a + coef[4] * a * b + coef[5] * b * b).astype(np.float32)
        rel = Hm_sm - q_base
    else:
        rel = th.copy()

    core = ndi.binary_erosion(seed, iterations=max(1, int(0.07 * ppm)))
    # Cap plateau estimate with local top-hat so curved temples can never falsely inflate `pl`!
    pl_q = float(np.percentile(rel[core], 75)) if core.sum() > 20 else float(np.percentile(rel[seed], 75))
    pl_th = float(np.percentile(th[core], 80)) if core.sum() > 20 else float(np.percentile(th[seed], 80))
    pl = max(0.0, min(pl_q, 1.6 * max(pl_th, 0.08)))

    # 2-label PyMaxflow Min-Cut on Quadratic-Baseline Relief + Local Top-Hat + Colour + Concave Foot Crease!
    cr = np.clip(_crease_map(Hm_sm, ppm, sigma_mm=max(0.05, 0.005 * D)), 0.0, 12.0)
    k_zone = max(7, int(round(0.22 * D * ppm)) | 1)
    zone = (cv2.dilate(seed.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_zone, k_zone))) > 0) & band
    g = maxflow.Graph[float]()
    nodes = g.add_grid_nodes((H, W))
    T_c = max(0.5, float(np.percentile(cr[zone], 90)) * 0.32) if zone.any() else 1.5
    cn = np.clip(cr / T_c, 0.0, 6.0)
    lam_b = 1.8 if (style == "pixar" and pl >= 0.10) else 2.2
    w_lr = lam_b * np.exp(-np.maximum(cn[:, :-1], cn[:, 1:])) + 0.04
    w_ud = lam_b * np.exp(-np.maximum(cn[:-1, :], cn[1:, :])) + 0.04
    g.add_grid_edges(nodes, weights=np.pad(w_lr, ((0, 0), (0, 1))), structure=np.array([[0, 0, 0], [0, 0, 1], [0, 0, 0]]), symmetric=True)
    g.add_grid_edges(nodes, weights=np.pad(w_ud, ((0, 1), (0, 0))), structure=np.array([[0, 0, 0], [0, 0, 0], [0, 1, 0]]), symmetric=True)

    BIG = 1e4
    cap_fg = np.zeros((H, W), np.float64)
    cap_bg = np.zeros((H, W), np.float64)
    th_flat = max(0.075, 0.006 * D)
    if style == "pixar" and pl >= 0.10:
        # Raised sculpted Pixar brow pad: combine rel & local top-hat th (temple-curvature proof!)
        t_lo = max(0.06, 0.24 * pl)
        t_hi = max(0.14, 0.50 * pl)
        cap_fg += np.where(zone & (rel > t_lo) & (th > 0.05), 2.2 * np.clip((rel - t_lo) / max(t_hi - t_lo, 1e-4) + 0.25, 0.25, 1.5), 0.0)
        cap_fg += np.where(zone & cand_col & (th > 0.03), 1.8, 0.0)
        cap_bg += np.where(zone & (rel < t_lo), 2.4 * np.clip((t_lo - rel) / max(t_lo, 1e-4) + 0.35, 0.35, 2.0), 0.0)
        # Bare forehead/temple skin (no local ridge!) is ALWAYS strong background -> kills temple bulge!
        cap_bg += np.where(zone & is_bright_skin & (th < th_flat), 3.2, 0.0)
        cap_bg += np.where(zone & is_bright_skin & (rel < max(0.14, 0.45 * pl)), 2.2, 0.0)
        core_b = ndi.binary_erosion(seed & (th > 0.06), iterations=max(1, int(0.07 * ppm)))
        if core_b.sum() >= 10:
            cap_fg += np.where(core_b, BIG, 0.0)
    else:
        # Semi-real / subtle brow: dark brow texture + gentle relief with strong smooth crease-snapping boundary!
        cap_fg += np.where(zone & cand_col, 2.5, 0.0) + np.where(zone & (th > 0.07) & (~is_bright_skin), 0.8, 0.0)
        cap_bg += np.where(zone & is_bright_skin & (th < th_flat), 3.0, 0.0)
        cap_bg += np.where(zone & is_bright_skin, 1.8, 0.0)
        cap_bg += np.where(zone & (~cand_col) & (~is_bright_skin), 1.0, 0.0)
        core_b = ndi.binary_erosion(seed, iterations=max(1, int(0.06 * ppm)))
        if core_b.sum() >= 10:
            cap_fg += np.where(core_b, BIG, 0.0)
    cap_bg += np.where((~zone) | hk_m, BIG, 0.0)
    g.add_grid_tedges(nodes, cap_fg, cap_bg)
    g.maxflow()
    B_cut = g.get_grid_segments(nodes) == False
    Bmask = ndi.binary_fill_holes(B_cut) if B_cut.sum() >= int(1.0 * ppm * ppm) else seed.copy()

    # Clean opening & smooth
    Bmask = ndi.binary_opening(Bmask, iterations=max(1, int(round(0.07 * ppm))))
    lb3, k3 = ndi.label(Bmask)
    if not k3:
        return None
    ov3 = ndi.sum(seed, lb3, range(1, k3 + 1))
    pick3 = 1 + int(np.argmax(ov3)) if ov3.max() > 0 else (1 + int(np.argmax(ndi.sum(Bmask, lb3, range(1, k3 + 1)))))
    Bmask = lb3 == pick3
    # For raised Pixar brow pads, push the conforming cut 0.14 mm into the concave foot-crease trough
    # so the smooth cut itself covers the steep bevel rim without needing jagged raw-triangle growing!
    if style == "pixar" and pl >= 0.14:
        r_foot = max(1, int(round(0.14 * ppm)))
        Bmask = (cv2.dilate(Bmask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_foot + 1, 2 * r_foot + 1))) > 0) & band
    Bmask = ndi.gaussian_filter(Bmask.astype(np.float32), max(1.0, 0.08 * ppm)) > 0.5
    ys, xs = np.nonzero(Bmask)
    if not len(xs):
        return None
    return {
        "B": Bmask, "plateau_mm": float(pl),
        "len_mm": float((xs.max() - xs.min() + 1) / ppm),
        "area_mm2": float(Bmask.sum() / (ppm * ppm)),
    }


def _smooth_cut_3d_mask(V, F, L, arrays, seed_mask, grown_mask, allowed_mask, paint_idx, smooth_iters=3):
    """Turn a 3D geodesic overhang grow into a watertight, smooth conforming 3D cut (zero sawtooth!).

    Smooths the binary target indicator on free local mesh vertices via 3-step graph Laplacian,
    splits crossing triangles at the 0.5 contour via `cut_split`, and paints faces strictly inside.
    """
    if not grown_mask.any():
        return V, F, L, arrays, 0
    # Local submesh covering seed + grown + 1-ring margin inside allowed_mask
    loc = np.flatnonzero(allowed_mask | seed_mask | grown_mask)
    if len(loc) < 10:
        return V, F, L, arrays, 0
    Fl = F[loc]
    used_v, inv = np.unique(Fl, return_inverse=True)
    Fl_loc = inv.reshape(-1, 3)
    nv_loc = len(used_v)

    tgt_f = (seed_mask[loc] | grown_mask[loc]).astype(np.float64)
    # Vertex indicator = mean of incident local faces' target values
    v_sum = np.zeros(nv_loc, np.float64)
    v_cnt = np.zeros(nv_loc, np.float64)
    for k in range(3):
        np.add.at(v_sum, Fl_loc[:, k], tgt_f)
        np.add.at(v_cnt, Fl_loc[:, k], 1.0)
    u = v_sum / np.maximum(v_cnt, 1.0)

    # Pin vertices belonging to seed (stay 1) or outside allowed_mask (stay 0) so we NEVER cross into eyes/glasses/hair!
    pin_out = np.zeros(nv_loc, bool)
    outside_loc = ~allowed_mask[loc] & ~seed_mask[loc]
    if outside_loc.any():
        pin_out[Fl_loc[outside_loc].ravel()] = True
    # Also pin protected/glasses/hair vertices!
    for pk in ("glasses", "hair"):
        if arrays.get(pk) is not None and arrays[pk][loc].any():
            pin_out[Fl_loc[arrays[pk][loc]].ravel()] = True
    # Vertices strictly inside seed stay >= 0.8 (only smooth the newly grown outer edge!)
    pin_in = np.zeros(nv_loc, bool)
    seed_only = seed_mask[loc]
    if seed_only.any():
        # vertices where ALL incident faces in loc are seed -> deep interior
        s_cnt = np.zeros(nv_loc, np.float64)
        for k in range(3):
            np.add.at(s_cnt, Fl_loc[:, k], seed_only.astype(np.float64))
        pin_in = s_cnt >= v_cnt - 1e-6

    # Build local vertex-vertex edge list for fast vectorized Laplacian smoothing
    e01 = np.concatenate([Fl_loc[:, [0, 1]], Fl_loc[:, [1, 2]], Fl_loc[:, [2, 0]]], axis=0)
    ea = np.concatenate([e01[:, 0], e01[:, 1]])
    eb = np.concatenate([e01[:, 1], e01[:, 0]])
    deg = np.bincount(ea, minlength=nv_loc).astype(np.float64)
    u[pin_out] = 0.0
    for _ in range(smooth_iters):
        nbr = np.bincount(ea, weights=u[eb], minlength=nv_loc) / np.maximum(deg, 1.0)
        u = 0.45 * u + 0.55 * nbr
        u[pin_out] = 0.0
        u[pin_in] = 1.0

    # Cut along s = 0.35 - u (negative = inside target; 0.35 preserves thin overhanging brow/moustache tips!)
    s = np.full(len(V), np.nan, np.float64)
    s[used_v] = 0.35 - u
    arr_keys = list(arrays.keys())
    non_null_keys = [k for k in arr_keys if arrays[k] is not None]
    # Carry an `allowed_f` and `seed_f` flag through cut_split so we paint ONLY allowed faces!
    arr_list = [L, allowed_mask.astype(np.int8), seed_mask.astype(np.int8)] + [arrays[k] for k in non_null_keys]
    nv_old = len(V)
    V2, F2, arr_out, n_cut = cut_split(V, F, s, arr_list, tmin=0.07)
    L2 = arr_out[0]
    allow2 = arr_out[1].astype(bool)
    seed2 = arr_out[2].astype(bool)
    for idx_k, k_nm in enumerate(non_null_keys):
        arrays[k_nm] = arr_out[3 + idx_k]

    # Evaluate s on vertices of F2 (new cut vertices sit right at s = 0.0!)
    s2 = np.zeros(len(V2), np.float64)
    s2[:nv_old] = np.where(np.isfinite(s), s, 1.0)
    # Paint faces in allow2 whose mean vertex scalar < 0 (strictly inside the smooth 3D contour!)
    sf = s2[F2].mean(1)
    paint = allow2 & (~seed2) & (sf < 0.0)
    if arrays.get("glasses") is not None:
        paint &= ~arrays["glasses"]
    if arrays.get("hair") is not None:
        paint &= ~arrays["hair"]
    L2[paint] = paint_idx
    return V2, F2, L2, arrays, int(paint.sum())


def _grow_pad_walls_3d(V, F, L, seed_mask, allowed_mask, head_n, head_u, head_v,
                       paint_idx, skin_idx, D, crease_deg=24.0, max_rings=6,
                       underside_only=False):
    """3D orientation-aware geodesic grow covering ONLY strictly overhanging undersides & vertical tips!

    Stops strictly at concave base creases (> crease_deg) and never floods onto gently curved brow-bone/forehead.
    """
    cand_ids = np.flatnonzero(allowed_mask & ((L == skin_idx) | seed_mask))
    if not len(cand_ids):
        return np.zeros(len(F), bool)
    Fs = F[cand_ids]
    fa, fb, ev_e = meshops.face_adjacency(Fs, len(V))
    if not len(fa):
        return np.zeros(len(F), bool)
    N, _ = meshops.face_normals_areas(V, Fs)
    cen = V[Fs].mean(1)
    n1, n2 = N[fa], N[fb]
    ang = np.degrees(np.arccos(np.clip((n1 * n2).sum(1), -1.0, 1.0)))
    concave = ((cen[fb] - cen[fa]) * n1).sum(1) > 0
    passable = (~concave) | (ang < crease_deg)

    n_front = N @ head_n
    n_up = N @ head_v
    if underside_only:
        wall_ok = n_up < -0.18
    else:
        # Strictly overhanging undersides or steep vertical brow pad walls ONLY (never smooth forehead/temple!)
        wall_ok = (n_up < -0.20) | (n_front < 0.52)

    cur = seed_mask[cand_ids].copy()
    is_skin = (L[cand_ids] == skin_idx)
    added = np.zeros(len(cand_ids), bool)

    for _ in range(max_rings):
        hit = np.zeros(len(cand_ids), bool)
        k1 = passable & cur[fa] & (~cur[fb]) & is_skin[fb] & wall_ok[fb]
        k2 = passable & cur[fb] & (~cur[fa]) & is_skin[fa] & wall_ok[fa]
        hit[fb[k1]] = True
        hit[fa[k2]] = True
        if not hit.any():
            break
        cur |= hit
        added |= hit

    out = np.zeros(len(F), bool)
    out[cand_ids[added]] = True
    return out


def stage2_brows(V, F, L, arrays, heads, eye_info, person_order, face_rgb, style,
                 skin_idx, black_idx, debug_dir: Path | None = None):
    """Trace & cut 3D sculpted brow plateaus + complete their 3D raised pad walls."""
    report = {}
    for pid, hd in heads.items():
        if pid not in eye_info or "eye_l" not in eye_info[pid] or "eye_r" not in eye_info[pid]:
            continue
        pidx = person_order.index(pid) if (person_order and pid in person_order) else None
        org, eu, ev, en, D = hd["origin"], hd["right"], hd["up"], hd["normal"], hd["interocular_mm"]
        ppm = float(np.clip(520.0 / D, 38.0, 60.0))
        half = 0.62 * D
        brow_rep = {}

        for side_nm in ("eye_l", "eye_r"):
            ei = eye_info[pid][side_nm]
            c_brow = ei["c"] + 0.34 * D * ev
            eye_top_b = float((ei["top_v_world"] - c_brow) @ ev) + ei["lw"]

            per_cur = arrays["person"]
            gl_cur = arrays["glasses"]
            pm = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
            cen = V[F].mean(1)
            loc_f = np.flatnonzero(pm & (np.linalg.norm(cen - c_brow[None], axis=1) < 0.95 * D) & ~gl_cur)
            if len(loc_f) < 100:
                continue
            Vl, Fl, _ = _submesh(V, F, loc_f)
            Ll = L[loc_f]
            Hkl = arrays["hair"][loc_f]
            Cl = face_rgb[arrays["parent"][loc_f]] if (face_rgb is not None and arrays["parent"] is not None) else None

            Hm, ids = _ortho_raster(Vl, Fl, c_brow, eu, ev, en, half, half, ppm)
            valid = ids >= 0
            idc = np.where(valid, ids, 0)
            lab_m = np.where(valid, Ll[idc], -1)
            hk_m = np.where(valid, Hkl[idc], False)
            tex_m = np.where(valid[..., None], Cl[idc], 0) if Cl is not None else None

            res = _trace_one_brow_plateau(Hm, tex_m, lab_m, eye_top_b, half, ppm, D, black_idx, skin_idx, style, hk_m=hk_m)
            if res is None:
                brow_rep[side_nm] = {"status": "skipped"}
                continue
            sd = _mask_sdf(res["B"], ppm, smooth_mm=max(0.04, 0.004 * D))
            Hm_fill = _fill_nan(Hm)

            def eval_brow(P):
                d = P - c_brow[None]
                aa = d @ eu; bb = d @ ev; hh = d @ en
                inb = (np.abs(aa) < half - 0.25) & (np.abs(bb) < half - 0.25)
                dd = np.full(len(aa), 99.0, np.float32)
                top = np.full(len(aa), -99.0, np.float32)
                if inb.any():
                    dd[inb] = _sample_img(sd, aa[inb], bb[inb], half, half, ppm)
                    top[inb] = _sample_img(Hm_fill, aa[inb], bb[inb], half, half, ppm)
                ok = inb & (hh - top < 0.06 * D) & (hh - top > -0.14 * D)
                return ok, dd

            # Conforming 3D cut along brow foot-crease!
            arr_keys = list(arrays.keys())
            per_cur = arrays["person"]
            gl_cur = arrays["glasses"]
            pr_cur = arrays["prot"]
            pm_c = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
            v_ok = np.zeros(len(V), bool)
            v_ok[F[pm_c].ravel()] = True
            v_ok[F[gl_cur | pr_cur].ravel()] = False
            vm = np.flatnonzero((np.linalg.norm(V - c_brow[None], axis=1) < 0.85 * D) & v_ok)
            if len(vm):
                ok, dd = eval_brow(V[vm])
                s = np.full(len(V), np.nan, np.float64)
                s[vm[ok & (np.abs(dd) < 0.20 * D)]] = dd[ok & (np.abs(dd) < 0.20 * D)]
                non_null_keys = [k for k in arr_keys if arrays[k] is not None]
                arr_list = [L] + [arrays[k] for k in non_null_keys]
                V, F, arr_out, _ = cut_split(V, F, s, arr_list, tmin=0.06)
                L = arr_out[0]
                for idx_k, k_nm in enumerate(non_null_keys):
                    arrays[k_nm] = arr_out[1 + idx_k]

            # Paint brow plateau + clean stray non-hair dark flecks in lower/side skin ring
            cen = V[F].mean(1)
            per_cur = arrays["person"]
            gl_cur = arrays["glasses"]
            hk_cur = arrays["hair"]
            pr_cur = arrays["prot"]
            pm_c = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
            fsel = np.flatnonzero((np.linalg.norm(cen - c_brow[None], axis=1) < 0.85 * D) & pm_c & ~gl_cur)
            brow_seed = np.zeros(len(F), bool)
            wall_zone = np.zeros(len(F), bool)
            if len(fsel):
                ok, dd = eval_brow(cen[fsel])
                inside = ok & (dd < 0.0) & ~pr_cur[fsel]
                L[fsel[inside]] = black_idx
                brow_seed[fsel[inside]] = True
                # Clear stray black specks in a tight skin ring around brow (never touching hair mass or eyes!)
                ring = ok & (dd >= 0.0) & (dd < 0.085 * D) & ~hk_cur[fsel] & ~pr_cur[fsel] & (L[fsel] == black_idx)
                L[fsel[ring]] = skin_idx
                wall_zone[fsel[ok & (dd < 0.095 * D) & ~pr_cur[fsel] & ~hk_cur[fsel]]] = True

            # Smooth Conforming 3D Overhang/Pad-Wall Cut (covers occluded overhanging brow undersides WITHOUT sawtooth!)
            n_wall_painted = 0
            if res["plateau_mm"] >= 0.14 and brow_seed.any():
                wall_added = _grow_pad_walls_3d(
                    V, F, L, brow_seed, wall_zone, en, eu, ev,
                    black_idx, skin_idx, D, crease_deg=26.0, max_rings=7, underside_only=False
                )
                if wall_added.any():
                    V, F, L, arrays, n_wall_painted = _smooth_cut_3d_mask(
                        V, F, L, arrays, brow_seed, wall_added, wall_zone, black_idx, smooth_iters=2
                    )
            # Mark all painted brow faces protected
            cen_p = V[F].mean(1)
            per_cur = arrays["person"]
            pm_p = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
            bf_fin = np.flatnonzero((np.linalg.norm(cen_p - c_brow[None], axis=1) < 0.85 * D) & pm_p & (L == black_idx) & ~arrays["glasses"] & ~arrays["hair"])
            arrays["prot"][bf_fin] = True

            _, area_cur = meshops.face_normals_areas(V, F[bf_fin]) if len(bf_fin) else (None, np.array([]))
            brow_rep[side_nm] = {
                "len_mm": round(res["len_mm"], 2), "area_2d_mm2": round(res["area_mm2"], 2),
                "plateau_mm": round(res["plateau_mm"], 2), "wall_faces_added": int(n_wall_painted),
                "area_3d_mm2": round(float(area_cur.sum()), 2) if len(area_cur) else 0.0,
            }
            if debug_dir is not None:
                debug_dir.mkdir(parents=True, exist_ok=True)
                vis = cv2.cvtColor(np.clip(128 + _crease_map(Hm, ppm) * 25, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
                cn, _ = cv2.findContours(res["B"].astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
                cv2.drawContours(vis, cn, -1, (0, 0, 255), 1)
                cv2.imwrite(str(debug_dir / f"brow_{pid}_{side_nm}.jpg"), vis)

        report[pid] = brow_rep
        print(f"  [brows] {pid}: {brow_rep}", flush=True)
    return V, F, L, arrays, report


# ------------------------------------------------------------------ Stage 3: Lip-Aperture Teeth & Moustache Underside ---
def _fit_teeth_crescent(Tmask, half_u, half_v, ppm):
    """Fit a smooth corner-pinned degree-4 crescent to the traced tooth-arch mask."""
    H, W = Tmask.shape
    cols = np.where(Tmask.any(0))[0]
    if len(cols) < 12:
        return Tmask
    xs = (cols + 0.5) / ppm - half_u
    tu = np.array([half_v - (np.where(Tmask[:, c])[0][0] + 0.5) / ppm for c in cols])
    tl = np.array([half_v - (np.where(Tmask[:, c])[0][-1] + 0.5) / ppm for c in cols])
    # Robustly smooth column bounds before fitting
    tu = ndi.median_filter(tu, size=max(3, len(cols) // 15 | 1))
    tl = ndi.median_filter(tl, size=max(3, len(cols) // 15 | 1))
    xa, xb = float(xs[0]), float(xs[-1])
    za = 0.5 * (tu[0] + tl[0])
    zb = 0.5 * (tu[-1] + tl[-1])
    deg = min(4, max(2, len(xs) // 8))

    def fit_poly(zs):
        w = np.ones(len(xs) + 2)
        w[-2:] = 200.0
        return np.polyfit(np.r_[xs, xa, xb], np.r_[zs, za, zb], deg, w=w)

    cu, cl = fit_poly(tu), fit_poly(tl)
    yy, xx = np.mgrid[0:H, 0:W]
    aa = (xx + 0.5) / ppm - half_u
    bb = half_v - (yy + 0.5) / ppm
    top_v = np.polyval(cu, np.clip(aa, xa, xb))
    bot_v = np.polyval(cl, np.clip(aa, xa, xb))
    cres = (aa > xa) & (aa < xb) & (bb < top_v) & (bb > bot_v)
    return cres


def stage3_teeth_and_mouth(V, F, L, arrays, heads, person_order, face_rgb, teeth_people,
                           skin_idx, black_idx, white_idx, debug_dir: Path | None = None):
    """Lip-aperture & normal-gated tooth-arch solver + moustache overhanging-underside completion."""
    report = {}
    for pid, hd in heads.items():
        pidx = person_order.index(pid) if (person_order and pid in person_order) else None
        org, eu, ev, en, D = hd["origin"], hd["right"], hd["up"], hd["normal"], hd["interocular_mm"]
        # Mouth center estimate in head frame
        c_mouth = org - 0.88 * D * ev
        per_cur = arrays["person"]
        pm = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
        cen = V[F].mean(1)
        loc_f = np.flatnonzero(pm & (np.linalg.norm(cen - c_mouth[None], axis=1) < 0.95 * D))
        if len(loc_f) < 100:
            continue

        # 1. Teeth tracing (when person has teeth!)
        has_teeth = (pid in teeth_people) if teeth_people is not None else False
        if has_teeth:
            ppm = float(np.clip(640.0 / D, 48.0, 68.0))
            half_u, half_v = 0.72 * D, 0.48 * D
            Vl, Fl, _ = _submesh(V, F, loc_f)
            Nl, _ = meshops.face_normals_areas(Vl, Fl)
            Ll = L[loc_f]
            Cl = face_rgb[arrays["parent"][loc_f]] if (face_rgb is not None and arrays["parent"] is not None) else None

            Hm, ids = _ortho_raster(Vl, Fl, c_mouth, eu, ev, en, half_u, half_v, ppm)
            valid = ids >= 0
            idc = np.where(valid, ids, 0)
            lab_m = np.where(valid, Ll[idc], -1)
            n_en = np.where(valid, Nl[idc] @ en, 0.0)
            n_ev = np.where(valid, Nl[idc] @ ev, 0.0)
            tex_m = np.where(valid[..., None], Cl[idc], 0) if Cl is not None else None

            # Seed: bright low-chroma teeth in texture OR existing white label in mouth box
            H_im, W_im = Hm.shape
            wh_seed = valid & (lab_m == white_idx)
            if tex_m is not None:
                lum = tex_m.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
                chroma = tex_m.astype(np.float32).max(2) - tex_m.astype(np.float32).min(2)
                sk = valid & (lab_m == skin_idx)
                sk_l = float(np.median(lum[sk])) if sk.sum() > 50 else 145.0
                wh_tex = valid & (lum > max(sk_l + 6.0, 145.0)) & (chroma < 34.0)
                if wh_tex.sum() > int(1.0 * ppm * ppm):
                    wh_seed = wh_tex if wh_seed.sum() < int(1.0 * ppm * ppm) else (wh_seed | wh_tex)

            # Keep largest central white blob inside mouth window
            wh_seed = ndi.binary_fill_holes(ndi.binary_opening(wh_seed, iterations=max(1, int(0.06 * ppm))))
            lb, k = ndi.label(wh_seed)
            if k:
                # Score blobs by size and centrality
                best_t = None
                for i in range(1, k + 1):
                    m = lb == i
                    sz = float(m.sum() / (ppm * ppm))
                    if sz < 0.8:
                        continue
                    ys, xs = np.nonzero(m)
                    cx = (xs.mean() + 0.5) / ppm - half_u
                    cy = half_v - (ys.mean() + 0.5) / ppm
                    sc = sz * max(0.2, 1.0 - abs(cx) / (0.6 * D)) * max(0.2, 1.0 - abs(cy) / (0.45 * D))
                    if best_t is None or sc > best_t[0]:
                        best_t = (sc, m)
                if best_t is not None:
                    seed = best_t[1]
                    # Compute lip-envelope recess (closing across lips minus Hm)
                    ds = 2
                    h_ds = _fill_nan(Hm)[::ds, ::ds].astype(np.float32)
                    r_cl = max(4, int(round(0.20 * D * ppm / ds)))
                    yk, xk = np.mgrid[-r_cl:r_cl + 1, -r_cl:r_cl + 1]
                    fp = (yk * yk + xk * xk) <= r_cl * r_cl
                    rec_ds = ndi.grey_closing(h_ds, footprint=fp) - h_ds
                    recess = cv2.resize(rec_ds, (W_im, H_im), interpolation=cv2.INTER_LINEAR)

                    # Normal-gated forward-facing tooth arch:
                    # excludes steep downward-facing upper lip overhang (n_ev < -0.58),
                    # upward-facing lower lip rim (n_ev > +0.38),
                    # and deep oral cavity behind tooth tips, while keeping curved side teeth (n_en > 0.14)!
                    tooth_med_rec = float(np.median(recess[seed]))
                    fwd_tooth = valid & (n_en > 0.14) & (n_ev > -0.58) & (n_ev < 0.38)
                    not_cavity = recess < max(2.0, 2.5 * max(tooth_med_rec, 0.25))
                    # Height-step gradient (strong at upper lip -> teeth step and lower lip -> teeth step)
                    h_s = cv2.GaussianBlur(_fill_nan(Hm).astype(np.float32), (0, 0), max(1.0, 0.03 * ppm))
                    gx = cv2.Sobel(h_s, cv2.CV_64F, 1, 0, ksize=3) * ppm / 8.0
                    gy = cv2.Sobel(h_s, cv2.CV_64F, 0, 1, ksize=3) * ppm / 8.0
                    grad = np.hypot(gx, gy)

                    # PyMaxflow 2D min-cut on mouth map
                    g = maxflow.Graph[float]()
                    nodes = g.add_grid_nodes((H_im, W_im))
                    Tg = max(0.5, float(np.percentile(grad[valid], 88)) * 0.45)
                    gn = np.clip(grad / Tg, 0.0, 6.0)
                    w_lr = 1.4 * np.exp(-np.maximum(gn[:, :-1], gn[:, 1:])) + 0.06
                    w_ud = 1.4 * np.exp(-np.maximum(gn[:-1, :], gn[1:, :])) + 0.06
                    g.add_grid_edges(nodes, weights=np.pad(w_lr, ((0, 0), (0, 1))), structure=np.array([[0, 0, 0], [0, 0, 1], [0, 0, 0]]), symmetric=True)
                    g.add_grid_edges(nodes, weights=np.pad(w_ud, ((0, 1), (0, 0))), structure=np.array([[0, 0, 0], [0, 0, 0], [0, 1, 0]]), symmetric=True)

                    BIG = 1e4
                    kx_t = max(5, int(round(0.28 * D * ppm)) | 1)
                    ky_t = max(5, int(round(0.16 * D * ppm)) | 1)
                    band_t = cv2.dilate(seed.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kx_t, ky_t))) > 0
                    rec_ok = recess > max(0.04, 0.14 * tooth_med_rec)
                    cap_fg = np.where(seed & fwd_tooth & not_cavity, 3.0, 0.0) + np.where(band_t & rec_ok & fwd_tooth & not_cavity, 1.3, 0.0)
                    cap_bg = np.where((~rec_ok) & (~seed), 2.5, 0.0) + np.where((~fwd_tooth) | (~not_cavity), 3.0, 0.0)
                    cap_bg += np.where((~valid) | (~band_t), BIG, 0.0)
                    # Eroded core of seed = hard foreground
                    core = ndi.binary_erosion(seed & fwd_tooth & not_cavity, iterations=max(1, int(0.08 * ppm)))
                    if core.sum() >= 10:
                        cap_fg += np.where(core, BIG, 0.0)
                    g.add_grid_tedges(nodes, cap_fg, cap_bg)
                    g.maxflow()
                    T = g.get_grid_segments(nodes) == False
                    T = ndi.binary_fill_holes(ndi.binary_opening(T, iterations=max(1, int(0.08 * ppm))))
                    tlb, tk = ndi.label(T)
                    if tk:
                        ov = ndi.sum(seed, tlb, range(1, tk + 1))
                        T = tlb == (1 + int(np.argmax(ov)))
                        # Smooth corner-pinned degree-4 crescent!
                        T_cres = _fit_teeth_crescent(T, half_u, half_v, ppm)
                        if T_cres.sum() >= int(0.8 * ppm * ppm):
                            T = T_cres
                        sd_t = _mask_sdf(T, ppm, smooth_mm=max(0.04, 0.004 * D))
                        Hm_fill = _fill_nan(Hm)

                        def eval_teeth(P):
                            d = P - c_mouth[None]
                            aa = d @ eu; bb = d @ ev; hh = d @ en
                            inb = (np.abs(aa) < half_u - 0.25) & (np.abs(bb) < half_v - 0.25)
                            dd = np.full(len(aa), 99.0, np.float32)
                            top = np.full(len(aa), -99.0, np.float32)
                            if inb.any():
                                dd[inb] = _sample_img(sd_t, aa[inb], bb[inb], half_u, half_v, ppm)
                                top[inb] = _sample_img(Hm_fill, aa[inb], bb[inb], half_u, half_v, ppm)
                            ok = inb & (hh - top < 0.05 * D) & (hh - top > -0.22 * D)
                            return ok, dd

                        # Conforming 3D cut along teeth crescent!
                        arr_keys = list(arrays.keys())
                        per_cur = arrays["person"]
                        pm_c = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
                        v_ok = np.zeros(len(V), bool)
                        v_ok[F[pm_c].ravel()] = True
                        vm = np.flatnonzero((np.linalg.norm(V - c_mouth[None], axis=1) < 0.90 * D) & v_ok)
                        if len(vm):
                            ok, dd = eval_teeth(V[vm])
                            s = np.full(len(V), np.nan, np.float64)
                            s[vm[ok & (np.abs(dd) < 0.20 * D)]] = dd[ok & (np.abs(dd) < 0.20 * D)]
                            non_null_keys = [k for k in arr_keys if arrays[k] is not None]
                            arr_list = [L] + [arrays[k] for k in non_null_keys]
                            V, F, arr_out, _ = cut_split(V, F, s, arr_list, tmin=0.06)
                            L = arr_out[0]
                            for idx_k, k_nm in enumerate(non_null_keys):
                                arrays[k_nm] = arr_out[1 + idx_k]

                        cen = V[F].mean(1)
                        per_cur = arrays["person"]
                        pm_c = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
                        fsel = np.flatnonzero((np.linalg.norm(cen - c_mouth[None], axis=1) < 0.90 * D) & pm_c)
                        if len(fsel):
                            ok, dd = eval_teeth(cen[fsel])
                            inside = ok & (dd < 0.0)
                            ring = ok & (dd >= 0.0) & (dd < 0.22 * D) & (L[fsel] == white_idx)
                            L[fsel[inside]] = white_idx
                            L[fsel[ring]] = skin_idx
                            arrays["prot"][fsel[inside | ring]] = True

                            # Mouth-box single-component white cleanup: eliminates hidden oral-cavity white islands
                            # (fixes couple objects.json bride.teeth|lips & family_70th r13-dad-2 fragments!)
                            d_mb = cen - org[None]
                            umb = d_mb @ eu; vmb = d_mb @ ev; hmb = d_mb @ en
                            mbox = pm_c & (np.abs(umb) < 0.72 * D) & (vmb > -1.16 * D) & (vmb < -0.50 * D) & (hmb > -0.45 * D)
                            wh_mb = np.flatnonzero(mbox & (L == white_idx))
                            if len(wh_mb) > 10:
                                Fw = F[wh_mb]
                                fa_w, fb_w, _ = meshops.face_adjacency(Fw, len(V))
                                ncw, ccw = connected_components(
                                    coo_matrix((np.ones(len(fa_w), np.int8), (fa_w, fb_w)), shape=(len(wh_mb), len(wh_mb))),
                                    directed=False,
                                )
                                if ncw > 1:
                                    # Keep ONLY the teeth crescent component overlapping `fsel[inside]` (never white shirts!)
                                    in_set = np.zeros(len(F), bool)
                                    in_set[fsel[inside]] = True
                                    ov_w = np.bincount(ccw, weights=in_set[wh_mb].astype(float), minlength=ncw)
                                    main_c = int(np.argmax(ov_w))
                                    # Never clear huge collar/shirt components touching the bottom of mbox (> 40 mm2)
                                    _, aw = meshops.face_normals_areas(V, Fw)
                                    caw = np.bincount(ccw, weights=aw, minlength=ncw)
                                    drop_c = [ci for ci in range(ncw) if ci != main_c and caw[ci] < 18.0]
                                    if drop_c:
                                        L[wh_mb[np.isin(ccw, drop_c)]] = skin_idx
                            # Also fill any small enclosed skin hole (< 3.0 mm2) trapped inside the white teeth!
                            sk_mb = np.flatnonzero(mbox & (L == skin_idx))
                            if len(sk_mb) > 10:
                                Fs_m = F[sk_mb]
                                fa_s, fb_s, _ = meshops.face_adjacency(Fs_m, len(V))
                                ncs, ccs = connected_components(
                                    coo_matrix((np.ones(len(fa_s), np.int8), (fa_s, fb_s)), shape=(len(sk_mb), len(sk_mb))),
                                    directed=False,
                                )
                                if ncs > 1:
                                    _, a_sm = meshops.face_normals_areas(V, Fs_m)
                                    cas = np.bincount(ccs, weights=a_sm, minlength=ncs)
                                    main_sk = int(np.argmax(cas))
                                    fill_c = [ci for ci in range(ncs) if ci != main_sk and cas[ci] < 3.0]
                                    if fill_c:
                                        L[sk_mb[np.isin(ccs, fill_c)]] = white_idx

                        ty, tx = np.nonzero(T)
                        report[pid] = {
                            "teeth_w_mm": round(float((tx.max() - tx.min() + 1) / ppm), 2),
                            "teeth_h_mm": round(float(2 * ndi.distance_transform_edt(T).max() / ppm), 2),
                            "teeth_area_mm2": round(float(T.sum() / (ppm * ppm)), 2),
                        }
                        if debug_dir is not None:
                            debug_dir.mkdir(parents=True, exist_ok=True)
                            vis = cv2.cvtColor(np.clip(grad * 50, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
                            for m_, col in ((seed, (255, 140, 0)), (T, (0, 0, 255))):
                                cn, _ = cv2.findContours(m_.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
                                cv2.drawContours(vis, cn, -1, col, 1)
                            cv2.imwrite(str(debug_dir / f"teeth_{pid}.jpg"), vis)
                        print(f"  [teeth] {pid}: {report[pid]}", flush=True)

        # 2. Moustache overhanging-underside completion (fixes white_tee_jeans r2-moustache-corner-L!)
        # Only runs if the person actually has a black moustache above the mouth corners!
        cen = V[F].mean(1)
        per_cur = arrays["person"]
        pr_cur = arrays["prot"]
        pm_c = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
        d_m = cen - org[None]
        um = d_m @ eu; vm_c = d_m @ ev; hm_c = d_m @ en
        mous_box = pm_c & (np.abs(um) < 0.65 * D) & (vm_c > -1.15 * D) & (vm_c < -0.45 * D) & (hm_c > -0.35 * D) & ~pr_cur
        # Require substantial moustache black in the upper-lip band directly above the mouth
        mous_black = mous_box & (L == black_idx)
        if mous_black.sum() > 200:
            # Corner zones (|u| in [0.18*D, 0.58*D]) where moustache turns down past the mouth corners
            corner_zone = mous_box & (np.abs(um) > 0.18 * D) & (np.abs(um) < 0.58 * D)
            m_added = _grow_pad_walls_3d(
                V, F, L, mous_black, corner_zone | mous_black, en, eu, ev,
                black_idx, skin_idx, D, crease_deg=30.0, max_rings=9, underside_only=True
            )
            if m_added.any():
                V, F, L, arrays, n_m = _smooth_cut_3d_mask(
                    V, F, L, arrays, mous_black, m_added, corner_zone | mous_black, black_idx, smooth_iters=2
                )
                report.setdefault(pid, {})["moustache_underside_faces"] = int(n_m)
                print(f"  [moustache] {pid}: {int(n_m)} underside faces -> black (smooth cut)", flush=True)

    return V, F, L, arrays, report


# ------------------------------------------------------------------ Post-cut local micro-island cleanup ---
def _clean_face_micro_islands(V, F, L, arrays, heads, person_order, max_area_mm2=0.10):
    """Eliminate tiny (< 0.10 mm2) cut-boundary sliver specks in the edited face zones.

    Never touches catchlight dots (every Pixar catchlight has radius >= 0.30 mm -> area >= 0.28 mm2).
    """
    cen = V[F].mean(1)
    _, area = meshops.face_normals_areas(V, F)
    per = arrays["person"]
    gl = arrays["glasses"]
    total_fixed = 0
    for pid, hd in heads.items():
        pidx = person_order.index(pid) if (person_order and pid in person_order) else None
        pm = (per == pidx) if (per is not None and pidx is not None) else np.ones(len(F), bool)
        fids = np.flatnonzero(pm & (np.linalg.norm(cen - hd["origin"][None], axis=1) < 1.9 * hd["interocular_mm"]) & ~gl)
        if len(fids) < 20:
            continue
        Fs = F[fids]
        fa, fb, ev = meshops.face_adjacency(Fs, len(V))
        if not len(fa):
            continue
        elen = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
        Lf = L[fids].copy()
        af = area[fids]
        # Repeat 2 passes in case two adjacent micro-slivers merge into one
        for _ in range(2):
            same = Lf[fa] == Lf[fb]
            nc, cc = connected_components(
                coo_matrix((np.ones(int(same.sum()), np.int8), (fa[same], fb[same])), shape=(len(fids), len(fids))),
                directed=False,
            )
            ca = np.bincount(cc, weights=af, minlength=nc)
            # Exclude submesh boundary components
            nb = np.bincount(np.r_[fa, fb], minlength=len(fids))
            edge_c = np.unique(cc[nb < 3])
            small = (ca < max_area_mm2) & (ca > 0.0)
            small[edge_c] = False
            sids = np.flatnonzero(small)
            if not len(sids):
                break
            # Build boundary edge lengths from each small component to each neighboring label
            diff = ~same
            da, db, dl = fa[diff], fb[diff], elen[diff]
            ca_d, cb_d = cc[da], cc[db]
            la_d, lb_d = Lf[da], Lf[db]
            flipped = 0
            # Map component -> best neighbor label by shared edge length
            small_set = set(sids.tolist())
            nbr_len = {}
            for c1, c2, l1, l2, el in zip(ca_d.tolist(), cb_d.tolist(), la_d.tolist(), lb_d.tolist(), dl.tolist()):
                if c1 in small_set:
                    d = nbr_len.setdefault(c1, {})
                    d[l2] = d.get(l2, 0.0) + el
                if c2 in small_set:
                    d = nbr_len.setdefault(c2, {})
                    d[l1] = d.get(l1, 0.0) + el
            for cid, d in nbr_len.items():
                best_l = max(d.items(), key=lambda kv: kv[1])[0]
                m = cc == cid
                Lf[m] = best_l
                flipped += int(m.sum())
            if not flipped:
                break
            total_fixed += flipped
        L[fids] = Lf
    return total_fixed


# ------------------------------------------------------------------ main pipeline ---
def run_face_trace(V, F, L, palette_hexes, names, style="pixar", person=None, person_order=None,
                   face_rgb=None, parent=None, ref_heads=None, teeth_people=None, glasses_people=None,
                   stages=("eyes", "brows", "teeth"), overrides: dict | None = None,
                   debug_dir: Path | None = None):
    """Run the unified face-tracing pipeline on an in-memory mesh -> (V2, F2, L2, arrays, report)."""
    t0 = time.time()
    V = np.asarray(V, np.float64)
    F = np.asarray(F, np.int64)
    L = np.asarray(L, np.int16).copy()
    if parent is None:
        parent = np.arange(len(F), dtype=np.int32)
    else:
        parent = np.asarray(parent, np.int32)
    skin_idx = names.index("skin")
    black_idx = names.index("black")
    white_idx = names.index("white")

    # Stage 0: Find or validate head frames
    heads = {}
    if ref_heads:
        heads = {k: {**v} for k, v in ref_heads.items()}
    else:
        if person is not None and person_order:
            for pidx, pid in enumerate(person_order):
                hd = detect_head_auto(V, F, L, face_rgb, person == pidx, skin_idx, black_idx, white_idx, style=style)
                if hd is not None:
                    heads[pid] = hd
        else:
            hd = detect_head_auto(V, F, L, face_rgb, np.ones(len(F), bool), skin_idx, black_idx, white_idx, style=style)
            if hd is not None:
                heads["person1"] = hd

    if not heads:
        raise RuntimeError("No heads detected; supply --frames or check skin/white/black labels.")

    # Detect glasses frames & large hair masses (scale-invariant!)
    glasses_keep = detect_glasses_keep(V, F, L, person, heads, person_order, glasses_people or set(), skin_idx, white_idx)
    # Hair mass per person = large connected non-skin/non-white hair components (> 1.5 * D^2) NOT inside brow band!
    # Wait: for Stage 1 eyes we protect huge hair components (> 150 mm2 scaled by (D/14)^2) that are NOT glasses
    _, area = meshops.face_normals_areas(V, F)
    hair_keep = np.zeros(len(F), bool)
    for pid, hd in heads.items():
        pidx = person_order.index(pid) if (person_order and pid in person_order) else None
        D = hd["interocular_mm"]
        pm = (person == pidx) if (person is not None and pidx is not None) else np.ones(len(F), bool)
        # Hair colour = dominant non-skin/white colour at top of head (z > origin.z + 0.6*D)
        cen = V[F].mean(1)
        top_h = pm & ((cen - hd["origin"][None]) @ hd["up"] > 0.65 * D) & (L != skin_idx) & (L != white_idx) & ~glasses_keep
        if not top_h.any():
            continue
        vals = np.unique(L[top_h])
        hcol = int(vals[int(np.argmax([float(area[top_h & (L == c)].sum()) for c in vals]))])
        fids = np.flatnonzero(pm & (L == hcol) & ~glasses_keep)
        if not len(fids):
            continue
        fa, fb, _ = meshops.face_adjacency(F[fids], len(V))
        nc, cc = connected_components(
            coo_matrix((np.ones(len(fa), np.int8), (fa, fb)), shape=(len(fids), len(fids))), directed=False
        )
        ca = np.bincount(cc, weights=area[fids], minlength=nc)
        big = np.flatnonzero(ca > 0.85 * D * D)
        if len(big):
            hk_p = np.zeros(len(F), bool)
            hk_p[fids[np.isin(cc, big)]] = True
            # Never let a hair mass swallow a hair-touching sculpted brow inside the central brow band!
            d_hk = cen - hd["origin"][None]
            uh = d_hk @ hd["right"]; vh = d_hk @ hd["up"]; hh = d_hk @ hd["normal"]
            in_brow_zone = pm & (np.abs(uh) < 0.85 * D) & (vh > 0.14 * D) & (vh < 0.62 * D) & (hh > -0.15 * D)
            hk_p[in_brow_zone] = False
            hair_keep |= hk_p

    arrays = {
        "parent": parent,
        "person": person.copy() if person is not None else None,
        "prot": np.zeros(len(F), bool),
        "glasses": glasses_keep,
        "hair": hair_keep,
    }
    report = {
        "style": style,
        "heads_detected": list(heads.keys()),
        "glasses_faces": int(glasses_keep.sum()),
        "hair_faces": int(hair_keep.sum()),
    }
    eye_info = {}
    if "eyes" in stages:
        V, F, L, arrays, rep_e, eye_info = stage1_eyes(
            V, F, L, arrays, heads, arrays["person"], person_order, face_rgb, style,
            skin_idx, black_idx, white_idx, arrays["hair"], arrays["glasses"],
            overrides=overrides, debug_dir=debug_dir,
        )
        report["eyes"] = rep_e
    if "brows" in stages:
        V, F, L, arrays, rep_b = stage2_brows(
            V, F, L, arrays, heads, eye_info, person_order, face_rgb, style,
            skin_idx, black_idx, debug_dir=debug_dir,
        )
        report["brows"] = rep_b
    if "teeth" in stages:
        V, F, L, arrays, rep_t = stage3_teeth_and_mouth(
            V, F, L, arrays, heads, person_order, face_rgb, teeth_people,
            skin_idx, black_idx, white_idx, debug_dir=debug_dir,
        )
        report["teeth"] = rep_t

    # Post-cut local micro-island sweep inside edited face zones (< 0.10 mm2; safe for all catchlights!)
    report["micro_slivers_cleaned"] = _clean_face_micro_islands(V, F, L, arrays, heads, person_order, max_area_mm2=0.10)

    # Stage 4: Self-audit (topology + symmetry + flags for targeted fallback if anything looks off!)
    _, _, cnt = meshops.unique_edges(F, len(V))
    _, a_fin = meshops.face_normals_areas(V, F)
    flags = []
    if int((cnt == 1).sum()) > 0:
        flags.append(f"open_edges={int((cnt == 1).sum())}")
    if int((cnt > 2).sum()) > 0:
        flags.append(f"nonmanifold_edges={int((cnt > 2).sum())}")
    for pid, er in (report.get("eyes") or {}).items():
        if isinstance(er, dict) and "eye_l" in er and "eye_r" in er:
            aL, aR = er["eye_l"]["area_mm2"], er["eye_r"]["area_mm2"]
            diff = abs(aL - aR) / max(aL, aR, 1e-6) * 100.0
            if diff > 5.0:
                flags.append(f"{pid}: eye opening area diff {diff:.1f}% > 5%")
            if max(er["eye_l"]["sym_dev_mm"], er["eye_r"]["sym_dev_mm"]) > 0.55:
                flags.append(f"{pid}: sculpt L/R eye lid shift > 0.55 mm")
        else:
            flags.append(f"{pid}: eye trace failed")

    report["topology"] = {
        "faces": int(len(F)), "vertices": int(len(V)),
        "open_edges": int((cnt == 1).sum()), "nonmanifold_edges": int((cnt > 2).sum()),
        "micro_faces": int((a_fin < 1e-8).sum()),
    }
    report["self_audit"] = {"ok": len(flags) == 0, "flags": flags}
    report["elapsed_s"] = round(time.time() - t0, 1)
    return V, F, L, arrays, report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", type=Path, help="input .npz (v, f[, l, parent, rgb])")
    ap.add_argument("dst", type=Path, help="output .npz (v, f, l, parent, protect[, person])")
    ap.add_argument("--palette", required=True, help="palette.json or comma hex list")
    ap.add_argument("--names", required=True, help="comma colour names in label order (must include skin,black,white)")
    ap.add_argument("--style", choices=("pixar", "semi_real"), default="pixar")
    ap.add_argument("--labels", type=Path, help="optional separate initial labels .npy")
    ap.add_argument("--person", type=Path, help="optional per-face person id .npy")
    ap.add_argument("--person-order", help="comma list of person ids matching person.npy indices")
    ap.add_argument("--rgb", type=Path, help="optional per-base-face RGB .npy")
    ap.add_argument("--frames", type=Path, help="optional JSON head frames (else auto-detected via multi-yaw)")
    ap.add_argument("--teeth", default="", help="comma list of person ids that show teeth")
    ap.add_argument("--glasses", default="", help="comma list of person ids wearing glasses")
    ap.add_argument("--stages", default="eyes,brows,teeth")
    ap.add_argument("--overrides", type=Path, help="optional per-head JSON overrides when self-audit flags a fallback")
    ap.add_argument("--report", type=Path)
    ap.add_argument("--debug-dir", type=Path)
    args = ap.parse_args(argv)

    z = np.load(args.src)
    V = np.asarray(z["v"], np.float64)
    F = np.asarray(z["f"], np.int64)
    L = np.load(args.labels).astype(np.int16) if args.labels else np.asarray(z["l"], np.int16)
    parent = np.asarray(z["parent"], np.int32) if "parent" in z.files else np.arange(len(F), dtype=np.int32)
    person = None
    if args.person:
        pb = np.load(args.person).astype(np.int8)
        person = pb if len(pb) == len(F) else pb[parent]
    elif "person" in z.files:
        person = np.asarray(z["person"], np.int8)
    face_rgb = None
    if args.rgb and args.rgb.is_file():
        face_rgb = np.load(args.rgb)
    elif "rgb" in z.files:
        rv = np.asarray(z["rgb"])
        face_rgb = rv if len(rv) == len(F) else rv[F].mean(1).astype(np.uint8)

    hexes = MD.read_palette(args.palette)
    names = [x.strip() for x in args.names.split(",")]
    person_order = [x.strip() for x in args.person_order.split(",")] if args.person_order else None
    teeth_set = {x.strip() for x in args.teeth.split(",") if x.strip()}
    glasses_set = {x.strip() for x in args.glasses.split(",") if x.strip()}
    stages = tuple(x.strip() for x in args.stages.split(",") if x.strip())

    ref_heads = None
    if args.frames and args.frames.is_file():
        d = json.loads(args.frames.read_text(encoding="utf-8"))
        ref_heads = {k: {kk: (np.asarray(vv, float) if isinstance(vv, list) else vv) for kk, vv in v.items()} for k, v in d.items()}

    overrides = json.loads(args.overrides.read_text(encoding="utf-8")) if (args.overrides and args.overrides.is_file()) else None

    V2, F2, L2, arrays, report = run_face_trace(
        V, F, L, hexes, names, style=args.style, person=person, person_order=person_order,
        face_rgb=face_rgb, parent=parent, ref_heads=ref_heads, teeth_people=teeth_set,
        glasses_people=glasses_set, stages=stages, overrides=overrides, debug_dir=args.debug_dir,
    )

    args.dst.parent.mkdir(parents=True, exist_ok=True)
    save_kw = dict(v=V2.astype(np.float32), f=F2.astype(np.int32), l=L2.astype(np.uint8),
                   parent=arrays["parent"].astype(np.int32), protect=arrays["prot"].astype(bool))
    if arrays["person"] is not None:
        save_kw["person"] = arrays["person"].astype(np.int8)
    np.savez(args.dst, **save_kw)
    print(f"wrote {args.dst} ({len(F2):,} faces, elapsed {report['elapsed_s']}s, audit_ok={report['self_audit']['ok']})")
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
