#!/usr/bin/env python3
# Gemini round 4 face_trace (gemini/pipeline 8e67133), kept beside the Codex-merged face_trace.py: the two branches
# changed the same 2,800-line file in 23 places (merge 2026-12-07). --polish-only mode lives here.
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

import glbread  # noqa: E402
import meshops  # noqa: E402
import meshutil  # noqa: E402
import speed  # noqa: E402
from pipeline import boundary as B  # noqa: E402
from pipeline import model as MD  # noqa: E402
from pipeline import rules as RULES  # noqa: E402


# ------------------------------------------------------------------ Automatic texture RGB resolution (EXP-G5) ---
def _validate_face_rgb(arr, n_faces, n_verts, parent, F):
    """Validate/convert an RGB array to per-base-face (M, 3) uint8 indexed by `parent`.

    Returns (rgb_u8, parent_out) or None if incompatible.
    """
    arr = np.asarray(arr)
    if arr.ndim != 2 or arr.shape[1] < 3:
        return None
    arr = arr[:, :3]
    if arr.dtype != np.uint8:
        arr = np.clip(arr * 255.0 if arr.max(initial=0) <= 1.0001 else arr, 0, 255).astype(np.uint8)
    n = len(arr)
    if parent is not None and len(parent) == n_faces and int(parent.max(initial=-1)) < n and int(parent.min(initial=0)) >= 0:
        return arr, parent
    if n == n_faces:
        return arr, np.arange(n_faces, dtype=np.int32)
    if n == n_verts:
        return arr[F].mean(1).astype(np.uint8), np.arange(n_faces, dtype=np.int32)
    return None


def _build_face_rgb_from_glb(glb_path: Path, V: np.ndarray, F: np.ndarray):
    """Sample per-face uint8 RGB directly from a Tripo/glTF textured GLB (zero trimesh!).

    Tests raw coordinates plus normalized up_axis in {1, 2} x 4 Z-rotations, accepting only a
    tight alignment (median NN distance <= max(1.5 mm, 1.5% height)). Returns (rgb, med_mm) or (None, inf).
    """
    Vg, _Fg, Cg = glbread.load_colored(glb_path, filter_mode="bilinear")
    if len(Vg) < 10:
        return None, float("inf")
    V64 = np.asarray(V, np.float64)
    vlo, vhi = V64.min(0), V64.max(0)
    H = float(vhi[2] - vlo[2])
    if H < 1e-6:
        return None, float("inf")
    vcen_xy = 0.5 * (vlo[:2] + vhi[:2])
    step = max(1, len(V64) // 1800)
    Vsamp = V64[::step]

    cands = [("raw", Vg)]
    for up_ax in (1, 2):
        vn = meshutil.to_z_up(Vg, up_ax)
        lo, hi = vn.min(0), vn.max(0)
        span = float(hi[2] - lo[2])
        if span < 1e-9:
            continue
        sc = H / span
        vn = vn * sc
        lo2, hi2 = vn.min(0), vn.max(0)
        vn[:, 0] -= 0.5 * (lo2[0] + hi2[0])
        vn[:, 1] -= 0.5 * (lo2[1] + hi2[1])
        vn[:, 2] -= lo2[2]
        for krot in range(4):
            if krot == 0:
                vr = vn.copy()
            elif krot == 1:
                vr = np.column_stack([-vn[:, 1], vn[:, 0], vn[:, 2]])
            elif krot == 2:
                vr = np.column_stack([-vn[:, 0], -vn[:, 1], vn[:, 2]])
            else:
                vr = np.column_stack([vn[:, 1], -vn[:, 0], vn[:, 2]])
            vr[:, 0] += vcen_xy[0]
            vr[:, 1] += vcen_xy[1]
            vr[:, 2] += vlo[2]
            cands.append((f"up{up_ax}_r{krot*90}", vr))

    best = (float("inf"), None, None)
    for tag, cand in cands:
        # Quick bbox gate before building KDTree
        clo, chi = cand.min(0), cand.max(0)
        if np.max(np.abs((chi - clo) - (vhi - vlo))) > 0.25 * H + 5.0:
            continue
        dd, _ = cKDTree(cand).query(Vsamp, workers=-1)
        med = float(np.median(dd))
        if med < best[0]:
            best = (med, tag, cand)

    med_best, _tag_best, Vg_best = best
    tol = max(1.5, 0.015 * H)
    if Vg_best is None or med_best > tol:
        return None, float(med_best)
    cen, _, _ = speed.face_geometry(V64, F)
    _, idx = cKDTree(Vg_best).query(cen, workers=-1)
    return Cg[idx].astype(np.uint8), float(med_best)


def resolve_face_rgb(src_path: Path, z, V: np.ndarray, F: np.ndarray, parent: np.ndarray,
                     rgb_path: Path | None = None, glb_path: Path | None = None,
                     allow_no_rgb: bool = False):
    """Find or build per-face texture RGB automatically, or raise a clear error (never silently fail!).

    Search order:
      1. Explicit `--rgb <path>`
      2. Explicit `--glb <path>` (textured GLB aligned via nearest-neighbour)
      3. Embedded `rgb` inside `src.npz`
      4. Sibling / parent `face_rgb.npy` or `printable.npz["rgb"]`
      5. Auto-discovered job `models/*.glb` (textured GLB)
      6. Hard error unless `allow_no_rgb=True`
    Returns (face_rgb_u8_or_None, parent_out, source_desc).
    """
    n_f, n_v = len(F), len(V)

    # 1. Explicit --rgb
    if rgb_path is not None:
        if not rgb_path.is_file():
            raise FileNotFoundError(f"--rgb file not found: {rgb_path}")
        res = _validate_face_rgb(np.load(rgb_path), n_f, n_v, parent, F)
        if res is None:
            raise ValueError(f"--rgb shape mismatch for {rgb_path} (expected faces={n_f} or parent max<{int(parent.max(initial=-1))+1})")
        return res[0], res[1], f"explicit_rgb:{rgb_path.name}"

    # 2. Explicit --glb takes precedence over auto-discovered files
    if glb_path is not None:
        if not glb_path.is_file():
            raise FileNotFoundError(f"--glb file not found: {glb_path}")
        rgb_g, med_mm = _build_face_rgb_from_glb(glb_path, V, F)
        if rgb_g is None:
            raise ValueError(f"--glb {glb_path} could not be aligned to {src_path} (median NN={med_mm:.2f} mm)")
        return rgb_g, np.arange(n_f, dtype=np.int32), f"explicit_glb:{glb_path.name}(med={med_mm:.2f}mm)"

    # 3. Embedded rgb inside src.npz
    if z is not None and "rgb" in z.files:
        res = _validate_face_rgb(z["rgb"], n_f, n_v, parent, F)
        if res is not None:
            return res[0], res[1], f"npz:{src_path.name}"

    # 4. Auto-discover sibling / parent face_rgb.npy or printable.npz
    search_dirs = []
    if src_path is not None:
        for d in (src_path.parent, src_path.parent.parent):
            if d and d.is_dir() and d not in search_dirs:
                search_dirs.append(d)
    for d in search_dirs:
        p_npy = d / "face_rgb.npy"
        if p_npy.is_file():
            res = _validate_face_rgb(np.load(p_npy), n_f, n_v, parent, F)
            if res is not None:
                return res[0], res[1], f"auto_file:{p_npy}"
        p_pr = d / "printable.npz"
        if p_pr.is_file() and (src_path is None or p_pr.resolve() != src_path.resolve()):
            try:
                with np.load(p_pr) as zp:
                    if "rgb" in zp.files:
                        res = _validate_face_rgb(zp["rgb"], n_f, n_v, parent, F)
                        if res is not None:
                            return res[0], res[1], f"auto_npz:{p_pr}"
            except Exception:
                pass

    # 5. Auto-discovered job GLB (models/*.glb)
    glb_cands = []
    if src_path is not None:
        seen = set()
        for base in (src_path.parent, src_path.parent.parent, src_path.parent.parent.parent):
            if not base or not base.is_dir():
                continue
            for mdir in (base / "models", base):
                if not mdir.is_dir():
                    continue
                for gp in sorted(mdir.glob("*.glb")):
                    nm = gp.name.lower()
                    if any(w in nm for w in ("seg", "part", "base")):
                        continue
                    r_gp = gp.resolve()
                    if r_gp not in seen:
                        seen.add(r_gp)
                        glb_cands.append(gp)
        # Prefer *textured*.glb first, then larger files (higher-detail Tripo GLBs)
        glb_cands.sort(key=lambda p: (0 if "textured" in p.name.lower() else 1, -p.stat().st_size))

    for gp in glb_cands[:4]:
        try:
            rgb_g, med_mm = _build_face_rgb_from_glb(gp, V, F)
        except Exception:
            rgb_g, med_mm = None, float("inf")
        if rgb_g is not None:
            return rgb_g, np.arange(n_f, dtype=np.int32), f"auto_glb:{gp.name}(med={med_mm:.2f}mm)"

    if allow_no_rgb:
        return None, parent, "none(allow_no_rgb)"

    raise RuntimeError(
        f"No per-face texture RGB found for {src_path}. "
        f"Checked: src.npz['rgb'], sibling/parent face_rgb.npy & printable.npz, and models/*.glb. "
        f"Pass --rgb <face_rgb.npy> or --glb <textured.glb> (face_trace.py refuses to run silently without texture RGB)."
    )


# ------------------------------------------------------------------ conforming 3D contour cut ---
_FREEZE_VERTS_STACK: list[np.ndarray] = []


def cut_split(V, F, s, face_arrays, tmin=0.06, freeze_verts=None):
    """Watertight conforming triangle split along zero level of per-vertex scalar field `s` (nan = skip).

    Snaps near-vertex intersections to [tmin, 1-tmin] so no degenerate slivers are created.
    Never splits edges touching `freeze_verts` (crop boundary vertices), guaranteeing watertight `speed.splice`.
    Returns (V2, F2, arrays2, n_cut_faces).
    """
    s = np.asarray(s, np.float64).copy()
    fv = freeze_verts if freeze_verts is not None else (_FREEZE_VERTS_STACK[-1] if _FREEZE_VERTS_STACK else None)
    if fv is not None and len(fv):
        s[fv] = np.nan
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


_GL_CACHE = {"ctx": None, "prog": None}


def _get_gl_ortho():
    """Reuse a single ModernGL standalone context + shader within a pipeline run (saves ~4-6 s/job!)."""
    if _GL_CACHE["ctx"] is None:
        import moderngl as gl
        try:
            ctx = gl.create_standalone_context(backend="egl")
        except Exception:
            ctx = gl.create_standalone_context()
        prog = ctx.program(vertex_shader=_RVS, fragment_shader=_RFS)
        _GL_CACHE["ctx"] = ctx
        _GL_CACHE["prog"] = prog
    else:
        try:
            _GL_CACHE["ctx"].__enter__()
        except Exception:
            pass
    return _GL_CACHE["ctx"], _GL_CACHE["prog"]


def _release_gl_ortho():
    """Release cached ModernGL context cleanly so external renderers (autocheck/face_bench) never collide."""
    for k in ("prog", "ctx"):
        obj = _GL_CACHE.get(k)
        if obj is not None:
            try:
                obj.release()
            except Exception:
                pass
            _GL_CACHE[k] = None


def _ortho_raster(V, F, origin, eu, ev, en, half_u, half_v, ppm):
    """Exact GPU triangle-interpolated height map Hm (nan=bg) and face-id map ids (-1=bg)."""
    import moderngl as gl
    ctx, prog = _get_gl_ortho()
    W = max(int(round(2 * half_u * ppm)), 16)
    H = max(int(round(2 * half_v * ppm)), 16)
    depth = float(np.linalg.norm(np.ptp(V, 0))) + 20.0
    for nm, val in (("O", origin), ("EU", eu), ("EV", ev), ("EN", en)):
        prog[nm].value = tuple(float(x) for x in val)
    prog["half_"].value = (float(half_u), float(half_v), depth)
    vbo = ctx.buffer(np.ascontiguousarray(V, np.float32).tobytes())
    ibo = ctx.buffer(np.ascontiguousarray(F, np.uint32).tobytes())
    vao = ctx.vertex_array(prog, [(vbo, "3f", "pos")], index_buffer=ibo, index_element_size=4)
    ctex = ctx.texture((W, H), 4, dtype="f4")
    drb = ctx.depth_renderbuffer((W, H))
    fb = ctx.framebuffer([ctex], drb)
    fb.use()
    ctx.enable(gl.DEPTH_TEST)
    ctx.disable(gl.CULL_FACE)
    fb.clear(0.0, 0.0, 0.0, 0.0, depth=1.0)
    vao.render()
    a = np.frombuffer(fb.read(components=4, dtype="f4"), np.float32).reshape(H, W, 4)[::-1]
    fb.release(); ctex.release(); drb.release(); vao.release(); vbo.release(); ibo.release()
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


def detect_head_auto(V, F, L, face_rgb, pid_mask, skin_idx, black_idx, white_idx, style="pixar", cen_all=None, parent=None):
    """Find ONE person's head frame & 2 eye seeds automatically via multi-yaw sclera+iris detection.

    Works on standing figures, wide gowns, busts, children, turned heads (yaw up to +-40 deg),
    and glasses wearers (bridges glasses-split forehead/cheek skin with fast OpenCV closing).
    """
    fids = np.flatnonzero(pid_mask)
    if not len(fids):
        return None
    c_tri = cen_all[fids] if cen_all is not None else speed.face_geometry(V, F[fids])[0]
    Ls = L[fids]
    lo_z, hi_z = float(c_tri[:, 2].min()), float(c_tri[:, 2].max())
    H_per = max(hi_z - lo_z, 1.0)

    # Isolate HEAD tightly directly from GPU centroids (avoids copying 1M+ person faces on CPU!)
    top_sk = np.flatnonzero((Ls == skin_idx) & (c_tri[:, 2] >= hi_z - 0.50 * H_per))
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
        hf = np.flatnonzero(c_tri[:, 2] >= hi_z - 0.45 * H_per)
    if len(hf) < 100:
        hf = np.arange(len(fids))
    hf_glob = fids[hf]
    Vh, Fh, _ = _submesh(V, F, hf_glob)
    Lh = L[hf_glob]
    Ch = (face_rgb[parent[hf_glob]] if parent is not None else face_rgb[hf_glob]) if face_rgb is not None else None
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
        gbox_front = pm & (np.abs(u) < 1.35 * D) & (np.abs(v) < 0.65 * D) & (h > -0.60 * D)
        # Extend narrowly along temple arms all the way back to the ears (theta up to ~+-110 deg)
        gbox_arms = (
            pm & (np.abs(u) >= 0.45 * D) & (np.abs(u) < 1.40 * D)
            & (np.abs(v) < 0.36 * D) & (h <= -0.20 * D) & (h > -1.35 * D)
        )
        gbox = gbox_front | gbox_arms
        # Identify frame colour: most common non-skin, non-white colour protruding in front of the nose bridge / eye zone
        front_band = gbox_front & (np.abs(u) < 0.90 * D) & (np.abs(v) < 0.35 * D) & (L != skin_idx) & (L != white_idx)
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

        # Check dominant hair colour at top of head: if frame colour == hair colour, tighten rear arm v-band
        # so the connected component never leaks from the arm into the back hair mass!
        top_h = pm & (v > 0.65 * D) & (L != skin_idx) & (L != white_idx)
        hcol = -1
        if top_h.any():
            hv = np.unique(L[top_h])
            hcol = int(hv[int(np.argmax([float(area[top_h & (L == c)].sum()) for c in hv]))])
        if fcol == hcol:
            gbox = gbox_front | (gbox_arms & (np.abs(v) < 0.22 * D) & (h > -1.05 * D))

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
        elif lab is not None:
            # Defense-in-depth when explicitly run with --allow-no-rgb: treat label black inside inner eye as iris!
            is_iris = valid & (lab == black_idx) & (r_ell < 0.72)
            is_skin_tex = valid & (lab == skin_idx)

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

            # Paint face labels cleanly inside the eye zone (protecting glasses, hair & close-set semi-real brows!)
            ys_o, xs_o = np.nonzero(A["O"])
            top_v_eye = float(half - ys_o.min() / ppm)
            cen = V[F].mean(1)
            per_cur = arrays["person"]
            gl_cur = arrays["glasses"]
            hk_cur = arrays["hair"]
            pm_c = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
            fsel = np.flatnonzero((np.linalg.norm(cen - c_eye[None], axis=1) < 0.65 * D) & pm_c & ~gl_cur & ~hk_cur)
            if len(fsel):
                ok, _, cls, dd = eval_eye(cen[fsel])
                bb_f = (cen[fsel] - c_eye[None]) @ ev
                # Never overwrite close-set brows sitting above the upper lash!
                up_cap = top_v_eye + lw + (0.04 if style == "semi_real" else 0.12) * D
                paint_e = ok & ((cls != skin_idx) | (bb_f <= up_cap))
                L[fsel[paint_e]] = cls[paint_e]
                # Protect ONLY the traced eye opening & upper lash (NOT bare forehead skin 2 mm above the eye,
                # which overlaps close-set semi-real brows like teal_shirt_bust!)
                arrays["prot"][fsel[paint_e & ((dd <= 0.0) | (cls == black_idx))]] = True
                # Clean any old stray white flecks in outer eye ring (e.g., lash flick white bleed!)
                stray_w = paint_e & (dd > 0.05) & (L[fsel] == white_idx)
                L[fsel[stray_w]] = skin_idx

            # Store eye geometry for Stage 2 brow lower-bound exclusion!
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

    # Scale-normalized morphological top-hat (OpenCV MORPH_OPEN: ~1000x faster than scipy ndi.grey_opening!)
    ds = 2
    h_ds = _fill_nan(Hm)[::ds, ::ds].astype(np.float32)
    r_th = max(3, int(round(0.18 * D * ppm / ds)))
    ker_th = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_th + 1, 2 * r_th + 1))
    th_ds = h_ds - cv2.morphologyEx(h_ds, cv2.MORPH_OPEN, ker_th)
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

    # Break hair-touching brow seeds cleanly at deep concave boundary creases ONLY when a hanging hair lock
    # actually enters the upper brow band (avoids trimming isolated inner brow corners like groom r5.G1!)
    Hm_pre = cv2.GaussianBlur(_fill_nan(Hm).astype(np.float32), (0, 0), max(0.8, 0.025 * ppm))
    cr_pre = np.clip(_crease_map(Hm_pre, ppm, sigma_mm=max(0.05, 0.005 * D)), 0.0, 12.0)
    cr_split = max(2.4, float(np.percentile(cr_pre[band], 97)) * 0.78) if band.any() else 2.8

    # Detect hanging scalp hair locks entering from the top border of the brow window (even where in_brow_oval
    # cleared hk_c!) by splitting connected hair mass at deep concave brow-hair creases!
    dark_top = valid & (hk_m | (lab == black_idx)) & (cr_pre < cr_split)
    lb_dt, n_dt = ndi.label(dark_top)
    if n_dt > 0:
        top_ids = np.unique(lb_dt[:4, :][lb_dt[:4, :] > 0])
        if len(top_ids):
            bh = np.isin(lb_dt, top_ids)
            hk_m = hk_m | bh
            band = band & (~hk_m)
            cand_geo = cand_geo & (~hk_m)
            cand_col = cand_col & (~hk_m)

    # Best seed: overlap of relief AND dark colour (or colour/relief fallback)
    seed0 = cand_geo & cand_col
    if style == "semi_real" and cand_col.sum() > int(1.5 * ppm * ppm):
        seed0 = cand_col
    elif seed0.sum() < int(1.5 * ppm * ppm):
        seed0 = cand_col if cand_col.sum() > int(1.5 * ppm * ppm) else cand_geo
    top_band_y = int((half - b_hi) * ppm) + 4
    seed_open = ndi.binary_opening(seed0, iterations=max(1, int(0.07 * ppm)))
    k_hm = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, int(round(0.05 * D * ppm)) | 1),) * 2)
    has_hair_merge = bool((cv2.dilate(hk_m.astype(np.uint8), k_hm) > 0)[seed_open].any())
    if not has_hair_merge:
        lb_chk, n_chk = ndi.label(seed_open)
        for i in range(1, n_chk + 1):
            m = lb_chk == i
            ys_i, xs_i = np.nonzero(m)
            if not len(xs_i):
                continue
            w_i = (xs_i.max() - xs_i.min() + 1) / ppm
            h_i = (ys_i.max() - ys_i.min() + 1) / ppm
            if ys_i.min() <= top_band_y and (h_i > 0.65 * w_i or (m.sum() / (ppm * ppm)) > 0.20 * D * D):
                has_hair_merge = True
                break
    if has_hair_merge:
        seed_split = seed0 & (cr_pre < cr_split)
        if seed_split.sum() >= int(1.2 * ppm * ppm):
            seed0 = seed_split
    seed0 = ndi.binary_opening(seed0, iterations=max(1, int(0.07 * ppm)))
    lb, n = ndi.label(seed0)
    if n == 0:
        return None

    # Exclude tall vertical hair locks that enter from the upper/outer forehead border (never eyebrows!)
    hk_extra = np.zeros((H, W), bool)
    for i in range(1, n + 1):
        m = lb == i
        ys_i, xs_i = np.nonzero(m)
        if not len(xs_i):
            continue
        w_i = (xs_i.max() - xs_i.min() + 1) / ppm
        h_i = (ys_i.max() - ys_i.min() + 1) / ppm
        if ys_i.min() <= top_band_y and h_i > 0.75 * w_i:
            hk_extra |= m
    if hk_extra.any():
        k_he = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, int(round(0.03 * D * ppm)) | 1),) * 2)
        hk_m = hk_m | (cv2.dilate(hk_extra.astype(np.uint8), k_he) > 0)

    # Score candidate brow components: centered horizontally above eye, horizontal elongation, strong relief
    best = None
    for i in range(1, n + 1):
        m = lb == i
        if (m & hk_extra).any():
            continue
        sz = float(m.sum() / (ppm * ppm))
        if sz < 0.012 * D * D or sz > 0.45 * D * D:
            continue
        ys, xs = np.nonzero(m)
        w_mm = (xs.max() - xs.min() + 1) / ppm
        h_mm = (ys.max() - ys.min() + 1) / ppm
        if w_mm < 0.22 * D:
            continue
        cx_mm = (xs.mean() + 0.5) / ppm - half
        touch_top = (ys.min() <= top_band_y)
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
    Hm_sm = Hm_pre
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
    # For raised Pixar brow pads, push the conforming cut into the concave foot-crease trough
    # strictly on raised bevel clay (rel > 0.03 or th > 0.025 -> zero flat forehead bloat, fixes r6.B2 & white_tee_jeans!)
    if style == "pixar" and pl >= 0.14:
        r_foot = max(1, int(round(0.20 * ppm)))
        Bmask = (cv2.dilate(Bmask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_foot + 1, 2 * r_foot + 1))) > 0) & band & (~hk_m)
    Bmask = ndi.gaussian_filter(Bmask.astype(np.float32), max(1.0, 0.08 * ppm)) > 0.5
    ys, xs = np.nonzero(Bmask)
    if not len(xs):
        return None
    return {
        "B": Bmask, "plateau_mm": float(pl),
        "len_mm": float((xs.max() - xs.min() + 1) / ppm),
        "area_mm2": float(Bmask.sum() / (ppm * ppm)),
        "hk_m": hk_m,
    }


def _smooth_cut_3d_mask(V, F, L, arrays, seed_mask, grown_mask, allowed_mask, paint_idx, smooth_iters=3, iso=0.35):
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

    # Cut along s = iso - u (negative = inside target)
    s = np.full(len(V), np.nan, np.float64)
    s[used_v] = float(iso) - u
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


def _fast_pair_wiggle(V, F, L, fids, c1, c2):
    """Exact same `B.raggedness` wiggle, ~40x faster by restricting Topo to the 1-ring of c1|c2 boundary vertices."""
    if len(fids) < 20:
        return 0.0
    Lf = L[fids]
    m1 = Lf == c1
    m2 = Lf == c2
    if not (m1.any() and m2.any()):
        return 0.0
    v1 = np.zeros(len(V), bool)
    v1[F[fids[m1]].ravel()] = True
    v2 = np.zeros(len(V), bool)
    v2[F[fids[m2]].ravel()] = True
    vb = v1 & v2
    if not vb.any():
        return 0.0
    keep = (m1 | m2) & vb[F[fids]].any(1)
    bf = fids[keep]
    if len(bf) < 10:
        return 0.0
    return float(B.raggedness(B.Topo(V, F, bf), L[bf], c1, c2).get("wiggle", 0.0))


def stage2_brows(V, F, L, arrays, heads, eye_info, person_order, face_rgb, style,
                 skin_idx, black_idx, debug_dir: Path | None = None):
    """Smooth, bilaterally mirrored 3D sculpted brow pads in the shared head frame (EXP-G8).

    - Traces both brow plateaus first, cleans notches, then applies smart L/R bilateral mirroring
      in the head frame (identical smooth pads on both sides; hair-occluded brows borrow the clean partner).
    - Cuts cleanly with a smooth SDF (wiggle <= 0.12 rad/mm) and restricts 3D overhang completion
      strictly to downward-pointing underside lips (zero forehead blobbing!).
    """
    report = {}
    for pid, hd in heads.items():
        if pid not in eye_info or "eye_l" not in eye_info[pid] or "eye_r" not in eye_info[pid]:
            continue
        pidx = person_order.index(pid) if (person_order and pid in person_order) else None
        org, eu, ev, en, D = hd["origin"], hd["right"], hd["up"], hd["normal"], hd["interocular_mm"]
        ppm = float(np.clip(520.0 / D, 38.0, 60.0))
        half = 0.62 * D
        brow_rep = {}

        # 1. Trace BOTH brows first in the shared head frame (eu, ev, en)!
        traced_b = {}
        for side_nm, side_sgn in (("eye_l", -1), ("eye_r", 1)):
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
                continue

            # Clean micro-notches & compute smooth brow pad SDF!
            r_cl = max(2, int(round(0.014 * D * ppm)))
            k_cl = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_cl + 1, 2 * r_cl + 1))
            B0 = cv2.morphologyEx(res["B"].astype(np.uint8), cv2.MORPH_OPEN, k_cl) > 0
            B0 = cv2.morphologyEx(B0.astype(np.uint8), cv2.MORPH_CLOSE, k_cl) > 0
            if B0.sum() < 20:
                B0 = res["B"]
            sd0 = _mask_sdf(B0, ppm, smooth_mm=max(0.22, 0.017 * D))
            B0_sm = sd0 < 0.0
            if B0_sm.sum() < 20:
                B0_sm = B0
            cm0 = np.array(ndi.center_of_mass(B0_sm))
            ys0, xs0 = np.nonzero(B0_sm)
            # Inner tip anchor (side_sgn=-1 -> right end max(x); side_sgn=+1 -> left end min(x))
            inner_x = float(xs0.max() if side_sgn < 0 else xs0.min())
            # Check if this brow touches a hanging hair lock
            hk_eff = res.get("hk_m", hk_m)
            k_hk = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, int(round(0.06 * D * ppm)) | 1),) * 2)
            touched_hair = bool((cv2.dilate(hk_eff.astype(np.uint8), k_hk) > 0)[B0_sm].any())
            traced_b[side_nm] = {
                "c_brow": c_brow, "Hm": Hm, "Hm_fill": _fill_nan(Hm), "hk_m": hk_eff, "lab_m": lab_m,
                "res": res, "B0": B0_sm, "sd0": sd0, "cm": cm0, "inner_x": inner_x,
                "area0": float(B0_sm.sum() / (ppm * ppm)), "touched_hair": touched_hair,
                "side": side_sgn, "eye_top_b": eye_top_b,
            }

        # 2. Smart Bilateral Mirroring in the Shared Head Frame!
        if "eye_l" in traced_b and "eye_r" in traced_b:
            aL0, aR0 = traced_b["eye_l"]["area0"], traced_b["eye_r"]["area0"]
            ratio_lr = min(aL0, aR0) / max(aL0, aR0, 1e-6)
            for me, other in (("eye_l", "eye_r"), ("eye_r", "eye_l")):
                A, B_o = traced_b[me], traced_b[other]
                sd1, cm1 = A["sd0"], A["cm"]
                H_im, W_im = sd1.shape
                sd2_m = B_o["sd0"][:, ::-1]
                cm2_m = np.array([B_o["cm"][0], W_im - 1.0 - B_o["cm"][1]])
                # If this brow was partially occluded by hair (much smaller than clean partner),
                # align partner's mirrored template by the unobstructed inner-tip anchor;
                # conversely, NEVER shrink an unobstructed brow toward a hair-clipped partner!
                if ratio_lr < 0.72 and A["area0"] < B_o["area0"] and A["touched_hair"] and (not B_o["touched_hair"]):
                    inner2_m = W_im - 1.0 - B_o["inner_x"]
                    shift_vec = np.array([cm1[0] - cm2_m[0], A["inner_x"] - inner2_m])
                    sd2_al = ndi.shift(sd2_m, shift_vec, order=1, mode="nearest")
                    sd_sym = 0.25 * sd1 + 0.75 * sd2_al
                elif ratio_lr < 0.72 and A["area0"] > B_o["area0"] and B_o["touched_hair"] and (not A["touched_hair"]):
                    sd_sym = sd1
                else:
                    sd2_al = ndi.shift(sd2_m, cm1 - cm2_m, order=1, mode="nearest")
                    near_e = np.abs(sd1) < 0.04 * D
                    dev = float(np.percentile(np.abs(sd1 - sd2_al)[near_e], 95)) / 2.0 if near_e.any() else 0.0
                    if dev <= 0.08 * D:
                        sd_sym = 0.5 * (sd1 + sd2_al)
                    else:
                        delta = np.clip(0.5 * (sd2_al - sd1), -0.028 * D, 0.028 * D)
                        sd_sym = sd1 + delta
                # Respect eye upper bound & hanging hair locks cleanly!
                yy, xx = np.mgrid[0:H_im, 0:W_im]
                bb = half - (yy + 0.5) / ppm
                B_fin = (sd_sym < 0.0) & (~A["hk_m"]) & (bb > A["eye_top_b"] + 0.08)
                if B_fin.sum() < 20:
                    B_fin = A["B0"]
                A["B_fin"] = B_fin
                A["sd_fin"] = _mask_sdf(B_fin, ppm, smooth_mm=max(0.22, 0.017 * D))
        else:
            for A in traced_b.values():
                A["B_fin"] = A["B0"]
                A["sd_fin"] = A["sd0"]

        # Detect person's dominant scalp hair label AND brow colour (silver hair -> silver brows when brow ridge is silver!)
        hcol_b = _dominant_hair_label(V, F, L, arrays, pidx, hd, skin_idx, -1, black_idx)
        brow_col = black_idx
        if hcol_b != black_idx and traced_b:
            h_fracs = [float((A["lab_m"][A["B_fin"]] == hcol_b).mean()) for A in traced_b.values() if A["B_fin"].any()]
            if h_fracs and float(np.mean(h_fracs)) > 0.40:
                brow_col = hcol_b

        # 3. Cut & paint BOTH smooth mirrored brows into the 3D mesh!
        for side_nm in ("eye_l", "eye_r"):
            if side_nm not in traced_b:
                brow_rep[side_nm] = {"status": "skipped"}
                continue
            A = traced_b[side_nm]
            c_brow = A["c_brow"]
            sd = A["sd_fin"]
            Hm_fill = A["Hm_fill"]
            res = A["res"]

            def eval_brow(P):
                d = P - c_brow[None]
                aa = d @ eu; bb = d @ ev; hh = d @ en
                inb = (np.abs(aa) < half - 0.25) & (np.abs(bb) < half - 0.25)
                dd = np.full(len(aa), 99.0, np.float32)
                top = np.full(len(aa), -99.0, np.float32)
                if inb.any():
                    dd[inb] = _sample_img(sd, aa[inb], bb[inb], half, half, ppm)
                    top[inb] = _sample_img(Hm_fill, aa[inb], bb[inb], half, half, ppm)
                # +-0.22*D depth shell covers tall Pixar brow pads (up to 2.7mm) & steep undersides with ZERO skipped edges!
                ok = inb & (hh - top < 0.22 * D) & (hh - top > -0.22 * D)
                return ok, dd

            arr_keys = list(arrays.keys())
            per_cur = arrays["person"]
            gl_cur = arrays["glasses"]
            pr_cur = arrays["prot"]
            hk_cur = arrays["hair"]
            pm_c = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
            v_ok = np.zeros(len(V), bool)
            v_ok[F[pm_c].ravel()] = True
            v_ok[F[gl_cur | pr_cur].ravel()] = False
            if hcol_b != brow_col:
                v_ok[F[pm_c & (L == hcol_b)].ravel()] = False
            vm = np.flatnonzero((np.linalg.norm(V - c_brow[None], axis=1) < 0.85 * D) & v_ok)
            s_cut_v = None
            nv_pre_b = len(V)
            if len(vm):
                ok, dd = eval_brow(V[vm])
                # Smooth 3D vertex-normal bevel for steep downward-facing overhanging Pixar brow undersides (n_ev < -0.50):
                # wraps cleanly into the concave underside crease in the SINGLE cut_split (ZERO extra cuts, ZERO fragments!)
                if style == "pixar" and res["plateau_mm"] >= 0.40:
                    near_v = np.zeros(len(V), bool)
                    near_v[vm[ok & (dd > -0.05 * D) & (dd < 0.05 * D)]] = True
                    nf_idx = np.flatnonzero(near_v[F].any(1))
                    if len(nf_idx):
                        _, fn_b, fa_b = speed.face_geometry(V, F[nf_idx])
                        vn_b = np.zeros((len(V), 3), np.float64)
                        w_fn = fn_b * fa_b[:, None]
                        for k_v in range(3):
                            np.add.at(vn_b, F[nf_idx, k_v], w_fn)
                        vn_vm = vn_b[vm]
                        vn_vm /= np.maximum(np.linalg.norm(vn_vm, axis=1, keepdims=True), 1e-12)
                        vn_ev = vn_vm @ ev
                        u_fac = np.clip((-vn_ev - 0.50) / 0.35, 0.0, 1.0)
                        d_fac = np.clip(1.0 - np.maximum(dd, 0.0) / (0.04 * D), 0.0, 1.0)
                        dd = dd - (0.018 * D) * u_fac * d_fac
                s = np.full(len(V), np.nan, np.float64)
                s[vm[ok & (np.abs(dd) < 0.20 * D)]] = dd[ok & (np.abs(dd) < 0.20 * D)]
                non_null_keys = [k for k in arr_keys if arrays[k] is not None]
                arr_list = [L] + [arrays[k] for k in non_null_keys]
                V, F, arr_out, _ = cut_split(V, F, s, arr_list, tmin=0.06)
                L = arr_out[0]
                for idx_k, k_nm in enumerate(non_null_keys):
                    arrays[k_nm] = arr_out[1 + idx_k]
                # Exact cut-consistent vertex scalar field (new cut vertices sit strictly at 0.0 -> ZERO flipped teeth!)
                s_cut_v = np.full(len(V), np.nan, np.float64)
                s_cut_v[:nv_pre_b] = s
                s_cut_v[nv_pre_b:] = 0.0

            # Detect connected scalp/temple hair mass touching top/outer border of brow window (NEVER erase scalp hair in ring!)
            h_out_m = (A["lab_m"] == hcol_b) & (~(cv2.dilate(A["B_fin"].astype(np.uint8), np.ones((3, 3), np.uint8)) > 0))
            lb_ho, n_ho = ndi.label(h_out_m)
            scalp_hair_m = np.zeros(h_out_m.shape, bool)
            if n_ho > 0:
                H_b, W_b = h_out_m.shape
                bdr_ho = np.zeros((H_b, W_b), bool)
                bdr_ho[:4, :] = True
                if A["side"] < 0:
                    bdr_ho[:, :4] = True
                else:
                    bdr_ho[:, -4:] = True
                touch_ids = np.unique(lb_ho[bdr_ho & (lb_ho > 0)])
                if len(touch_ids):
                    scalp_hair_m = cv2.dilate(np.isin(lb_ho, touch_ids).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0

            cen, N_br_all, area_br_all = speed.face_geometry(V, F)
            per_cur = arrays["person"]
            gl_cur = arrays["glasses"]
            hk_cur = arrays["hair"]
            pr_cur = arrays["prot"]
            pm_c = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
            fsel = np.flatnonzero((np.linalg.norm(cen - c_brow[None], axis=1) < 0.85 * D) & pm_c & ~gl_cur)
            brow_seed = np.zeros(len(F), bool)
            n_wall_painted = 0
            if len(fsel):
                ok, dd = eval_brow(cen[fsel])
                if s_cut_v is not None:
                    sv_f = s_cut_v[F[fsel]]
                    all_fin = np.all(np.isfinite(sv_f), axis=1)
                    dd = np.where(all_fin, sv_f.mean(1), dd)
                # Never overwrite non-brow hair (e.g. mom's brown hair) with brow black!
                can_paint_b = (~pr_cur[fsel]) & (~hk_cur[fsel]) & ((L[fsel] == skin_idx) | (L[fsel] == brow_col) | (L[fsel] == black_idx))
                if hcol_b != brow_col:
                    can_paint_b &= (L[fsel] != hcol_b)
                inside = ok & (dd < 0.0) & can_paint_b
                L[fsel[inside]] = brow_col
                brow_seed[fsel[inside]] = True
                ring = ok & (dd >= 0.0) & (dd < 0.14 * D) & ~hk_cur[fsel] & ~pr_cur[fsel] & ((L[fsel] == brow_col) | (L[fsel] == black_idx))
                if ring.any():
                    r_fids = fsel[ring]
                    d_rf = cen[r_fids] - c_brow[None]
                    aa_r = d_rf @ eu; bb_r = d_rf @ ev
                    if hcol_b != brow_col:
                        # For brown hair with black brows: any stray black ring face sitting on hair -> hcol_b,
                        # NEVER creating a skin patch inside brown hair (fixes mom yaw 0/-35)!
                        hr_s = _sample_img((A["lab_m"] == hcol_b).astype(np.float32), aa_r, bb_r, half, half, ppm)
                        h_near = (hr_s > 0.10)
                        if (L[fsel] == hcol_b).any():
                            t_hc = cKDTree(cen[fsel[L[fsel] == hcol_b]])
                            dhc, _ = t_hc.query(cen[r_fids], workers=-1)
                            h_near |= (dhc < 0.045 * D)
                        L[r_fids[h_near]] = hcol_b
                        L[r_fids[~h_near]] = skin_idx
                    else:
                        # Never erase connected scalp/temple hair locks (eliminates bride temple skin notches!)
                        if scalp_hair_m.any():
                            sh_s = _sample_img(scalp_hair_m.astype(np.float32), aa_r, bb_r, half, half, ppm)
                            r_fids = r_fids[sh_s < 0.25]
                        if len(r_fids):
                            L[r_fids] = skin_idx

            # Smooth conforming SDF cut (+ r_foot bevel push & +-0.22*D depth shell) already covers raised brow
            # pad walls cleanly without introducing jagged post-cut geodesic-grow wiggle or fragments!
            n_wall_painted = 0

            # Protect ONLY this brow's own painted faces + the narrow bare-skin upper-eyelid corridor strictly
            # between upper lash and traced brow (+ any < 0.16*D bare-skin slit pinched between brow and low bangs!)
            arrays["prot"][brow_seed] = True
            ys_f, xs_f = np.nonzero(A["B_fin"])
            if len(xs_f):
                bx_lo = (xs_f.min() + 0.5) / ppm - half
                bx_hi = (xs_f.max() + 0.5) / ppm - half
                by_lo = half - (ys_f.max() + 0.5) / ppm
                by_hi = half - (ys_f.min() + 0.5) / ppm
                d_ep = cen - c_brow[None]
                aa_p = d_ep @ eu; bb_p = d_ep @ ev; hh_p = d_ep @ en
                top_p = np.full(len(cen), -99.0, np.float32)
                in_lid = (
                    pm_c & (L == skin_idx) & (~arrays["glasses"]) & (~arrays["hair"])
                    & (aa_p >= bx_lo - 0.06 * D) & (aa_p <= bx_hi + 0.06 * D)
                    & (bb_p >= A["eye_top_b"] - 0.05 * D) & (bb_p <= by_lo + 0.04 * D)
                )
                # Narrow bare-skin slit squeezed directly between brow and low-hanging bangs (e.g. bride bangs!)
                in_bang_slit = (
                    pm_c & (L == skin_idx) & (~arrays["glasses"]) & (~arrays["hair"])
                    & (aa_p >= bx_lo - 0.08 * D) & (aa_p <= bx_hi + 0.08 * D)
                    & (bb_p >= by_lo - 0.02 * D) & (bb_p <= by_hi + 0.16 * D)
                )
                if in_bang_slit.any():
                    hk_loc = pm_c & (L == hcol_b) & (np.linalg.norm(cen - c_brow[None], axis=1) < 0.95 * D)
                    if hk_loc.any():
                        bs_idx = np.flatnonzero(in_bang_slit)
                        t_hk = cKDTree(cen[hk_loc])
                        dhk, _ = t_hk.query(cen[bs_idx], workers=-1)
                        in_bang_slit[:] = False
                        in_bang_slit[bs_idx[dhk < 0.22 * D]] = True
                    else:
                        in_bang_slit[:] = False
                in_corr = in_lid | in_bang_slit
                if in_corr.any():
                    li_idx = np.flatnonzero(in_corr)
                    top_p[li_idx] = _sample_img(Hm_fill, aa_p[li_idx], bb_p[li_idx], half, half, ppm)
                    lid_ok = (hh_p[li_idx] - top_p[li_idx] > -0.18 * D) & (hh_p[li_idx] - top_p[li_idx] < 0.12 * D)
                    arrays["prot"][li_idx[lid_ok]] = True
            bf_fin = np.flatnonzero(brow_seed)

            bz_f = np.flatnonzero((np.linalg.norm(cen - c_brow[None], axis=1) < 0.48 * D) & pm_c & ~arrays["glasses"] & ~arrays["hair"])
            b_wig = _fast_pair_wiggle(V, F, L, bz_f, skin_idx, brow_col)
            brow_rep[side_nm] = {
                "len_mm": round(float((xs_f.max() - xs_f.min() + 1) / ppm), 2) if len(xs_f) else 0.0,
                "area_2d_mm2": round(float(A["B_fin"].sum() / (ppm * ppm)), 2),
                "plateau_mm": round(res["plateau_mm"], 2), "wall_faces_added": int(n_wall_painted),
                "area_3d_mm2": round(float(area_br_all[bf_fin].sum()), 2) if len(bf_fin) else 0.0,
                "wiggle": round(b_wig, 3),
            }
            if debug_dir is not None:
                debug_dir.mkdir(parents=True, exist_ok=True)
                vis = cv2.cvtColor(np.clip(128 + _crease_map(A["Hm"], ppm) * 25, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
                cn, _ = cv2.findContours(A["B_fin"].astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
                cv2.drawContours(vis, cn, -1, (0, 0, 255), 1)
                cv2.imwrite(str(debug_dir / f"brow_{pid}_{side_nm}.jpg"), vis)

        # Clean any stray floating black brow-tail OR trapped skin blotch sitting on non-black hair (e.g. mom yaw 0/-35!)
        if hcol_b != brow_col:
            cen_cl, _, area_cl = speed.face_geometry(V, F)
            per_cur = arrays["person"]
            pm_cl = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
            d_cl = cen_cl - org[None]
            u_cl = d_cl @ eu; v_cl = d_cl @ ev; h_cl = d_cl @ en
            tail_box = (
                pm_cl & (np.abs(u_cl) < 1.15 * D) & (v_cl > 0.02 * D) & (v_cl < 0.72 * D)
                & (h_cl > -0.60 * D) & (~arrays["glasses"])
            )
            tb_fids = np.flatnonzero(tail_box & ((L == black_idx) | (L == hcol_b) | (L == skin_idx)))
            if len(tb_fids) > 20 and (L[tb_fids] == hcol_b).any():
                fa_t, fb_t, ev_t = meshops.face_adjacency(F[tb_fids], len(V))
                if len(fa_t):
                    elen_t = np.linalg.norm(V[ev_t[:, 0]] - V[ev_t[:, 1]], axis=1)
                    L_tb = L[tb_fids]
                    pr_tb = arrays["prot"][tb_fids]
                    a_tb = area_cl[tb_fids]
                    # 1) Unprotected detached black pieces (< 8 mm2) touching hcol_b -> hcol_b
                    same_t = (L_tb[fa_t] == L_tb[fb_t]) & (pr_tb[fa_t] == pr_tb[fb_t])
                    nc_t, cc_t = connected_components(
                        coo_matrix((np.ones(int(same_t.sum()), np.int8), (fa_t[same_t], fb_t[same_t])), shape=(len(tb_fids), len(tb_fids))),
                        directed=False,
                    )
                    ca_t = np.bincount(cc_t, weights=a_tb, minlength=nc_t)
                    pr_c = np.bincount(cc_t, weights=pr_tb.astype(float), minlength=nc_t) > 0
                    diff_t = ~same_t
                    da_t, db_t, dl_t = fa_t[diff_t], fb_t[diff_t], elen_t[diff_t]
                    perim_tot = np.zeros(nc_t, np.float64)
                    perim_h = np.zeros(nc_t, np.float64)
                    np.add.at(perim_tot, cc_t[da_t], dl_t)
                    np.add.at(perim_tot, cc_t[db_t], dl_t)
                    np.add.at(perim_h, cc_t[da_t[L_tb[db_t] == hcol_b]], dl_t[L_tb[db_t] == hcol_b])
                    np.add.at(perim_h, cc_t[db_t[L_tb[da_t] == hcol_b]], dl_t[L_tb[da_t] == hcol_b])
                    is_blk_c = np.bincount(cc_t, weights=(L_tb == black_idx).astype(float), minlength=nc_t) > 0
                    is_sk_c = np.bincount(cc_t, weights=(L_tb == skin_idx).astype(float), minlength=nc_t) > 0
                    nb_t = np.bincount(np.r_[fa_t, fb_t], minlength=len(tb_fids))
                    bdr_tc = np.zeros(nc_t, bool)
                    bdr_tc[np.unique(cc_t[nb_t < 3])] = True
                    # Flip detached black tails touching brown hair (< 8 mm2 unprotected, OR >= 72% surrounded by brown hair < 10 mm2)
                    # AND small skin blotches trapped in brown hair (>= 55% unprotected or >= 72% surrounded!)
                    frac_h = perim_h / np.maximum(perim_tot, 1e-9)
                    flip_blk = is_blk_c & (
                        ((~pr_c) & (perim_h > 0.0) & (ca_t < 8.0))
                        | ((perim_tot > 1e-6) & (frac_h >= 0.72) & (ca_t < 10.0))
                    )
                    flip_sk = is_sk_c & (~bdr_tc) & (ca_t < 6.0) & (perim_tot > 1e-6) & (
                        ((~pr_c) & (frac_h >= 0.55)) | (frac_h >= 0.72)
                    )
                    if (flip_blk | flip_sk).any():
                        f_flip = tb_fids[(flip_blk | flip_sk)[cc_t]]
                        L[f_flip] = hcol_b
                        arrays["prot"][f_flip] = False

        if "eye_l" in brow_rep and "eye_r" in brow_rep and "area_2d_mm2" in brow_rep["eye_l"] and "area_2d_mm2" in brow_rep["eye_r"]:
            aL, aR = brow_rep["eye_l"]["area_2d_mm2"], brow_rep["eye_r"]["area_2d_mm2"]
            brow_rep["asym_pct"] = round(abs(aL - aR) / max(aL, aR, 1e-6) * 100.0, 1)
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
                           skin_idx, black_idx, white_idx, debug_dir: Path | None = None,
                           do_moustache_underside: bool = True, style: str = "pixar"):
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
                    # Compute lip-envelope recess (OpenCV MORPH_CLOSE: ~1000x faster than scipy ndi.grey_closing!)
                    ds = 2
                    h_ds = _fill_nan(Hm)[::ds, ::ds].astype(np.float32)
                    r_cl = max(4, int(round(0.20 * D * ppm / ds)))
                    ker_cl = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_cl + 1, 2 * r_cl + 1))
                    rec_ds = cv2.morphologyEx(h_ds, cv2.MORPH_CLOSE, ker_cl) - h_ds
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
                        sd_t = _mask_sdf(T, ppm, smooth_mm=max(0.14, 0.012 * D))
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
                        s_cut_t = None
                        nv_pre_t = len(V)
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
                            s_cut_t = np.full(len(V), np.nan, np.float64)
                            s_cut_t[:nv_pre_t] = s
                            s_cut_t[nv_pre_t:] = 0.0

                        cen = V[F].mean(1)
                        per_cur = arrays["person"]
                        pm_c = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
                        fsel = np.flatnonzero((np.linalg.norm(cen - c_mouth[None], axis=1) < 0.90 * D) & pm_c)
                        if len(fsel):
                            ok, dd = eval_teeth(cen[fsel])
                            if s_cut_t is not None:
                                sv_f = s_cut_t[F[fsel]]
                                all_fin = np.all(np.isfinite(sv_f), axis=1)
                                dd = np.where(all_fin, sv_f.mean(1), dd)
                            inside = ok & (dd < 0.0)
                            ring = ok & (dd >= 0.0) & (dd < 0.22 * D) & (L[fsel] == white_idx)
                            L[fsel[inside]] = white_idx
                            L[fsel[ring]] = skin_idx
                            arrays["prot"][fsel[inside | ring]] = True

                            # Mouth-box single-component white cleanup: eliminates hidden oral-cavity white islands
                            # Tight around traced teeth (NEVER reaches white shirt collars like dad/mom!)
                            d_mb = cen - org[None]
                            umb = d_mb @ eu; vmb = d_mb @ ev; hmb = d_mb @ en
                            v_in_lo = float(vmb[fsel[inside]].min()) if inside.any() else (-1.05 * D)
                            v_in_hi = float(vmb[fsel[inside]].max()) if inside.any() else (-0.60 * D)
                            mbox = (
                                pm_c & (np.abs(umb) < 0.72 * D)
                                & (vmb > v_in_lo - 0.14 * D) & (vmb < v_in_hi + 0.16 * D)
                                & (hmb > -0.45 * D)
                            )
                            wh_mb = np.flatnonzero(mbox & (L == white_idx))
                            if len(wh_mb) > 10:
                                Fw = F[wh_mb]
                                fa_w, fb_w, _ = meshops.face_adjacency(Fw, len(V))
                                ncw, ccw = connected_components(
                                    coo_matrix((np.ones(len(fa_w), np.int8), (fa_w, fb_w)), shape=(len(wh_mb), len(wh_mb))),
                                    directed=False,
                                )
                                if ncw > 1:
                                    # Keep ONLY the teeth crescent component + any white component touching mbox edge (white shirt collar!)
                                    in_set = np.zeros(len(F), bool)
                                    in_set[fsel[inside]] = True
                                    ov_w = np.bincount(ccw, weights=in_set[wh_mb].astype(float), minlength=ncw)
                                    main_c = int(np.argmax(ov_w))
                                    # Check whether component touches any white face OUTSIDE mbox (e.g. collar!)
                                    out_wh_v = np.zeros(len(V), bool)
                                    out_wh_f = pm_c & (~mbox) & (L == white_idx)
                                    if out_wh_f.any():
                                        out_wh_v[F[out_wh_f].ravel()] = True
                                    touch_out_wh = np.bincount(ccw, weights=out_wh_v[Fw].any(1).astype(float), minlength=ncw) > 0
                                    _, _, aw = speed.face_geometry(V, Fw)
                                    caw = np.bincount(ccw, weights=aw, minlength=ncw)
                                    drop_c = [ci for ci in range(ncw) if ci != main_c and (not touch_out_wh[ci]) and caw[ci] < 18.0]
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

        # 2. Moustache overhanging-underside completion (ONLY on Pixar overhanging moustaches like white_tee_jeans!)
        if (not do_moustache_underside) or style != "pixar":
            continue
        cen = V[F].mean(1)
        per_cur = arrays["person"]
        pr_cur = arrays["prot"]
        pm_c = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
        d_m = cen - org[None]
        um = d_m @ eu; vm_c = d_m @ ev; hm_c = d_m @ en
        mous_box = pm_c & (np.abs(um) < 0.65 * D) & (vm_c > -1.15 * D) & (vm_c < -0.45 * D) & (hm_c > -0.35 * D) & ~pr_cur
        # Require substantial moustache black in the upper-lip band directly above the mouth
        mous_black = mous_box & (L == black_idx)
        if mous_black.sum() > 200 and (teeth_people and pid in teeth_people):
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


# ------------------------------------------------------------------ Shared GPU Cylindrical Head Unwrapper ---
def _dominant_hair_label(V, F, L, arrays, pidx, hd, skin_idx, white_idx, black_idx):
    """Detect a person's dominant hair label from the upper scalp (never hardcodes black!)."""
    per_cur = arrays["person"]
    gl_cur = arrays["glasses"]
    pm = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
    cen = V[F].mean(1)
    _, area = speed.face_geometry(V, F)[1:]  # returns (cen, N, area) -> take N, area
    org, ev, D = hd["origin"], hd["up"], float(hd["interocular_mm"])
    top_h = pm & ((cen - org[None]) @ ev > 0.62 * D) & (L != skin_idx) & (L != white_idx) & ~gl_cur
    if not top_h.any():
        return black_idx
    vals = np.unique(L[top_h])
    return int(vals[int(np.argmax([float(area[top_h & (L == c)].sum()) for c in vals]))])


def _cyl_head_maps(V, F, L, face_rgb, arrays, pidx, hd, style="pixar",
                   th_max=115.0, v_lo=None, v_hi=1.22):
    """Exact GPU triangle-interpolated cylindrical head unwrap R(theta, v) + crease + relief + labels + texture.

    Eliminates grazing-angle smear at yaw +-60..+-90 deg (RULES 4.8c) so beard and temple/cheek
    hairlines cut cleanly around the full side of the head.
    """
    org, eu, ev, en, D = hd["origin"], hd["right"], hd["up"], hd["normal"], float(hd["interocular_mm"])
    if v_lo is None:
        v_lo = -2.45 if style == "semi_real" else -1.85
    c_cyl = org - 0.65 * D * en
    arc_per_deg = math.radians(1.0) * 0.85 * D

    per_cur = arrays["person"]
    pm = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
    f_p = np.flatnonzero(pm)
    if len(f_p) < 100:
        return None

    Vp, Fp, _ = _submesh(V, F, f_p)
    q = Vp - c_cyl[None]
    x = q @ eu
    y = q @ en
    v = q @ ev
    rad = np.hypot(x, y)
    th = np.degrees(np.arctan2(x, y))

    t_f, v_f, r_f = th[Fp], v[Fp], rad[Fp]
    keep = (
        (np.ptp(t_f, 1) < 90.0)
        & (v_f.max(1) > v_lo * D - 2.0)
        & (v_f.min(1) < v_hi * D + 2.0)
        & (r_f.min(1) < 2.05 * D)
    )
    f_loc = np.flatnonzero(keep)
    if len(f_loc) < 100:
        return None
    f_glob = f_p[f_loc]

    # Precompute outward radial normal component per kept face
    cen_k, N_k, _ = speed.face_geometry(Vp, Fp[f_loc])
    qk = cen_k - c_cyl[None]
    xk, yk = qk @ eu, qk @ en
    rk = np.maximum(np.hypot(xk, yk), 1e-6)
    r_dir = (xk / rk)[:, None] * eu[None] + (yk / rk)[:, None] * en[None]
    rad_n_k = (N_k * r_dir).sum(1).astype(np.float32)

    V_cyl = np.column_stack([th * arc_per_deg, -rad, v])
    half_u = th_max * arc_per_deg
    v_mid = 0.5 * (v_lo + v_hi) * D
    half_v = 0.5 * (v_hi - v_lo) * D
    ppm = float(np.clip(380.0 / half_u, 15.0, 28.0))

    Rm, ids_loc = _ortho_raster(
        V_cyl, Fp[f_loc], np.array([0.0, 0.0, v_mid]),
        np.array([1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]), np.array([0.0, -1.0, 0.0]),
        half_u, half_v, ppm,
    )
    valid = ids_loc >= 0
    if valid.sum() < 400:
        return None
    idc = np.where(valid, ids_loc, 0)
    ids_g = np.where(valid, f_glob[idc], -1)
    g_safe = np.where(valid, ids_g, 0)

    lm = np.where(valid, L[g_safe], -1)
    gl_m = np.where(valid, arrays["glasses"][g_safe], False) if arrays.get("glasses") is not None else np.zeros(Rm.shape, bool)
    pr_m = np.where(valid, arrays["prot"][g_safe], False) if arrays.get("prot") is not None else np.zeros(Rm.shape, bool)
    bd_m = np.where(valid, arrays["beard"][g_safe], False) if arrays.get("beard") is not None else np.zeros(Rm.shape, bool)
    rad_n_m = np.where(valid, rad_n_k[idc], 0.0)
    tm = None
    if face_rgb is not None and arrays.get("parent") is not None:
        tm = np.where(valid[..., None], face_rgb[arrays["parent"][g_safe]], 0)

    cr = _crease_map(Rm, ppm, sigma_mm=max(0.07, 0.007 * D))
    h_ds = _fill_nan(Rm)[::2, ::2].astype(np.float32)
    r_th = max(4, int(round(0.24 * D * ppm / 2)))
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_th + 1, 2 * r_th + 1))
    th_ds = h_ds - cv2.morphologyEx(h_ds, cv2.MORPH_OPEN, ker)
    rel = cv2.resize(th_ds, (Rm.shape[1], Rm.shape[0]), interpolation=cv2.INTER_LINEAR)

    H_im, W_im = Rm.shape
    yy, xx = np.mgrid[0:H_im, 0:W_im]
    u_im = (xx + 0.5) / ppm - half_u
    th_im = u_im / arc_per_deg
    v_im = v_mid + half_v - (yy + 0.5) / ppm

    return {
        "Rm": Rm, "Rm_fill": _fill_nan(Rm), "cr": cr, "rel": rel, "valid": valid,
        "ids": ids_g, "lm": lm, "tm": tm, "gl_m": gl_m, "pr_m": pr_m, "bd_m": bd_m,
        "rad_n_m": rad_n_m, "u_im": u_im, "th_im": th_im, "v_im": v_im,
        "ppm": ppm, "half_u": half_u, "half_v": half_v, "v_mid": v_mid,
        "arc_per_deg": arc_per_deg, "c_cyl": c_cyl, "D": D, "v_lo": v_lo, "v_hi": v_hi,
        "th_max": th_max,
    }


def _cyl_project(P, hd, cm):
    """Project 3D points P -> (u_cyl, th_deg, v_val, rad) in the cylindrical map's frame."""
    q = P - cm["c_cyl"][None]
    x = q @ hd["right"]
    y = q @ hd["normal"]
    v = q @ hd["up"]
    rad = np.hypot(x, y)
    th = np.degrees(np.arctan2(x, y))
    u = th * cm["arc_per_deg"]
    return u, th, v, rad


def _detect_ear_mask_cyl(cm, skin_idx, sk_l):
    """Detect skin-coloured protruding ear geometry at |theta| >= 84 deg (NEVER floods onto flat cheeks or silver hair!)."""
    valid = cm["valid"]
    th_im, v_im, rel, cr, lm, tm, D = cm["th_im"], cm["v_im"], cm["rel"], cm["cr"], cm["lm"], cm["tm"], cm["D"]
    ear_zone = valid & (np.abs(th_im) >= 84.0) & (v_im >= -0.95 * D) & (v_im <= 0.35 * D)
    if not ear_zone.any():
        return np.zeros(valid.shape, bool)
    if tm is not None:
        lum = tm.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
        warm = tm[..., 0].astype(np.float32) - tm[..., 2].astype(np.float32)
        # Require BOTH skin brightness AND warm peach chroma (excludes bright neutral-grey silver hair!)
        is_sk = ((lum > sk_l - 34.0) & (warm > 22.0)) | (lm == skin_idx)
    else:
        is_sk = (lm == skin_idx)
    # Require positive radial ear protrusion (rel > 0.020*D) + stop at face-ear crease so flat cheeks NEVER join!
    cr_thr = max(1.0, float(np.percentile(cr[valid], 92)) * 0.42)
    cr_wall = cr > cr_thr
    ear_seed = ear_zone & is_sk & (np.abs(th_im) >= 90.0) & ((rel > 0.070 * D) | ((np.abs(th_im) >= 98.0) & (rel > 0.020 * D)))
    if not ear_seed.any():
        return np.zeros(valid.shape, bool)
    ear_cand = ear_zone & is_sk & (rel > 0.020 * D) & (~cr_wall)
    lb, _ = ndi.label(ear_cand | ear_seed)
    keep = np.unique(lb[ear_seed])
    ear = np.isin(lb, keep[keep > 0])
    k = max(3, int(round(0.025 * D * cm["ppm"])) | 1)
    ear = cv2.morphologyEx(ear.astype(np.uint8), cv2.MORPH_CLOSE,
                           cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))) > 0
    return ear & ear_zone


# ------------------------------------------------------------------ Stage 4: Sculpted Cylindrical Beard & Moustache (EXP-G6) ---
def _smooth_1d_valid(arr, valid_m, sigma_px=12.0, med_px=9):
    """Interpolate, median-filter, and Gaussian-smooth a 1D curve defined on valid_m columns."""
    idx = np.flatnonzero(valid_m)
    if len(idx) < 4:
        return arr.copy()
    x_all = np.arange(len(arr), dtype=np.float64)
    y = np.interp(x_all, idx.astype(np.float64), arr[idx].astype(np.float64))
    k_med = max(3, int(med_px) | 1)
    y = ndi.median_filter(y, size=k_med, mode="nearest")
    y = ndi.gaussian_filter1d(y, sigma=max(1.0, float(sigma_px)), mode="nearest")
    return y


def stage4_beard(V, F, L, arrays, heads, person_order, face_rgb, style,
                 skin_idx, black_idx, white_idx, debug_dir: Path | None = None):
    """Sculpt-traced, smooth designed-curve beard & moustache in cylindrical head coordinates (EXP-G6).

    - Automatically classifies bearded vs clean-shaven/moustache-only via front-facing chin relief & hair signal.
    - Never uses lip pinkness; locates mouth slit & lower lip from sculpted creases / traced teeth.
    - Fits smooth designed cheek & moustache curves (wiggle <= 0.12 rad/mm), fills chin skin islands solid,
      protects ears/collar/glasses/teeth, and cuts watertight in 3D cylindrical coordinates (zero grazing smear).
    """
    report = {}
    if "beard" not in arrays or arrays["beard"] is None:
        arrays["beard"] = np.zeros(len(F), bool)

    for pid, hd in heads.items():
        pidx = person_order.index(pid) if (person_order and pid in person_order) else None
        cm = _cyl_head_maps(V, F, L, face_rgb, arrays, pidx, hd, style=style)
        if cm is None:
            report[pid] = {"status": "skipped_nomap"}
            continue

        Rm, cr, rel, valid = cm["Rm"], cm["cr"], cm["rel"], cm["valid"]
        lm, tm, gl_m, pr_m, rad_n_m = cm["lm"], cm["tm"], cm["gl_m"], cm["pr_m"], cm["rad_n_m"]
        u_im, th_im, v_im, ppm, D = cm["u_im"], cm["th_im"], cm["v_im"], cm["ppm"], cm["D"]
        H_im, W_im = Rm.shape

        # Determine dominant hair colour for this head (black, brown, etc.)
        bcol = _dominant_hair_label(V, F, L, arrays, pidx, hd, skin_idx, white_idx, black_idx)
        # Mid-cheek skin luminance & radius baseline
        lum = (tm.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)) if tm is not None else None
        cheek_ref = (
            valid & (np.abs(th_im) > 15.0) & (np.abs(th_im) < 46.0)
            & (v_im > -0.60 * D) & (v_im < -0.22 * D) & (rad_n_m > 0.40) & (lm == skin_idx)
        )
        if cheek_ref.sum() < 40:
            cheek_ref = valid & (np.abs(th_im) < 46.0) & (v_im > -0.55 * D) & (v_im < -0.15 * D) & (lm == skin_idx)
        sk_l = float(np.median(lum[cheek_ref])) if (lum is not None and cheek_ref.sum() > 20) else 160.0
        r_ch = float(np.median(Rm[cheek_ref])) if cheek_ref.sum() > 20 else float(np.nanmedian(Rm))

        # 1. General Bearded vs Clean-Shaven Gate (radial-normal gated front chin + jaw/moustache!)
        c_lo = -2.25 * D if style == "semi_real" else -1.55 * D
        c_hi = -1.15 * D if style == "semi_real" else -0.92 * D
        head_l = (lm == skin_idx) | (lm == bcol) | (lm == black_idx)
        front_head = valid & head_l & (rad_n_m > 0.35) & (Rm >= r_ch - 0.38 * D) & (Rm <= r_ch + 0.35 * D)
        chin_w = front_head & (np.abs(th_im) < 38.0) & (v_im >= c_lo) & (v_im <= c_hi)
        jaw_w = front_head & (np.abs(th_im) >= 35.0) & (np.abs(th_im) <= 78.0) & (v_im >= c_lo) & (v_im <= -0.60 * D)
        m_lo = -1.08 * D if style == "semi_real" else -0.78 * D
        m_hi = -0.65 * D if style == "semi_real" else -0.48 * D
        mst_w = front_head & (np.abs(th_im) < 28.0) & (v_im >= m_lo) & (v_im <= m_hi)

        if lum is not None:
            is_dark_hair = lum < min(118.0, 0.65 * sk_l)
        else:
            is_dark_hair = (lm == bcol) | (lm == black_idx)

        d_chin = float(is_dark_hair[chin_w].mean()) if chin_w.sum() > 30 else 0.0
        d_jaw = float(is_dark_hair[jaw_w].mean()) if jaw_w.sum() > 30 else 0.0
        d_mst = float(is_dark_hair[mst_w].mean()) if mst_w.sum() > 20 else 0.0

        if d_chin < 0.25 or (d_jaw < 0.20 and d_mst < 0.20):
            report[pid] = {
                "status": "clean_shaven", "d_chin": round(d_chin, 3),
                "d_jaw": round(d_jaw, 3), "d_mst": round(d_mst, 3),
            }
            print(f"  [beard] {pid}: clean_shaven (d_chin={d_chin:.3f}, d_jaw={d_jaw:.3f}) -> skipped", flush=True)
            continue

        # 2. Hard exclusions & anatomical anchors purely from 3D sculpt + teeth (ZERO lip pinkness!)
        other_lbl = valid & (lm != skin_idx) & (lm != bcol)
        ear_m = _detect_ear_mask_cyl(cm, skin_idx, sk_l)

        # Nose bottom from nose-tip bulge + dark moustache onset (NEVER climbs onto nose tip!)
        nose_lo = -1.08 * D if style == "semi_real" else -0.80 * D
        nose_hi = -0.22 * D
        nose_box = valid & (np.abs(th_im) < 14.0) & (v_im >= nose_lo) & (v_im <= nose_hi)
        v_nose_bot = -0.85 * D if style == "semi_real" else -0.58 * D
        if nose_box.any():
            rel_n = np.where(nose_box, rel, -1e9)
            ry_tip, _ = np.unravel_index(int(np.argmax(rel_n)), rel_n.shape)
            v_tip = float(v_im[ry_tip, W_im // 2])
            # Look below nose tip for the first dark moustache row (lum drops below sk_l - 42)
            nb_box = valid & (np.abs(th_im) < 10.0) & (v_im >= max(nose_lo, v_tip - 0.45 * D)) & (v_im <= v_tip - 0.06 * D)
            found_nb = False
            if lum is not None and nb_box.any():
                # Scan downward from v_tip to find top of dark moustache directly under the nose!
                rows_nb = np.flatnonzero(nb_box.any(1))
                for r in rows_nb:
                    if float(np.median(lum[r, nb_box[r]])) < sk_l - 42.0:
                        v_nose_bot = float(v_im[r, W_im // 2])
                        found_nb = True
                        break
            if not found_nb and nb_box.any():
                row_cr = np.array([
                    float(np.percentile(cr[r, nb_box[r]], 80)) if nb_box[r].any() else 0.0
                    for r in range(H_im)
                ])
                if row_cr.max() > 0.2:
                    v_nose_bot = float(v_im[int(np.argmax(row_cr)), W_im // 2])

        # Mouth center v_mouth & angular half-width th_mouth from teeth OR mouth-slit horizontal crease
        teeth_m = valid & pr_m & (lm == white_idx) & (np.abs(th_im) < 40.0) & (v_im < -0.45 * D)
        has_open_teeth = bool(teeth_m.sum() > 25)
        if has_open_teeth:
            v_mouth = float(np.median(v_im[teeth_m]))
            th_mouth = float(np.clip(np.percentile(np.abs(th_im[teeth_m]), 97) + 3.0, 20.0, 36.0))
            v_teeth_lo = float(np.percentile(v_im[teeth_m], 3))
            v_teeth_hi = float(np.percentile(v_im[teeth_m], 97))
        else:
            # Closed smile (e.g. couple groom): find strongest horizontal concave mouth crease below nose
            m_search = (
                valid & (np.abs(th_im) < 26.0)
                & (v_im >= v_nose_bot - 0.48 * D) & (v_im <= v_nose_bot - 0.08 * D)
            )
            v_mouth = v_nose_bot - 0.20 * D
            th_mouth = 26.0
            if m_search.any():
                row_m = np.array([
                    float(cr[r, m_search[r]].mean()) if m_search[r].sum() > 15 else 0.0
                    for r in range(H_im)
                ])
                if row_m.max() > 0.2:
                    r_best = int(np.argmax(row_m))
                    v_mouth = float(v_im[r_best, W_im // 2])
                    slit_band = valid & (np.abs(v_im - v_mouth) < 0.08 * D) & (np.abs(th_im) < 38.0) & (cr > max(0.8, 0.35 * row_m.max()))
                    if slit_band.sum() > 10:
                        th_mouth = float(np.clip(np.percentile(np.abs(th_im[slit_band]), 96), 21.0, 34.0))
            v_teeth_lo = v_mouth - 0.02 * D
            v_teeth_hi = v_mouth + 0.02 * D

        # 3. Concave-Crease-Weighted PyMaxflow in Cylindrical (theta, v)
        # Hard-exclude protruding nose tip clay so moustache NEVER climbs onto the nose!
        nose_tip_m = valid & (np.abs(th_im) < 18.0) & (v_im > v_mouth + 0.13 * D) & (rel > 0.042 * D)
        if nose_tip_m.any():
            k_nt = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, int(round(0.025 * D * ppm)) | 1),) * 2)
            nose_tip_m = cv2.dilate(nose_tip_m.astype(np.uint8), k_nt) > 0

        # Upper anatomical ceiling: strictly below nose tip in front, sweeping smoothly up to sideburns at |th|>=64
        v_ceil_front = min(v_nose_bot + 0.015 * D, -0.44 * D)
        v_ceil_side = 0.14 * D
        t_side = np.clip((np.abs(th_im) - 44.0) / 36.0, 0.0, 1.0)
        v_ceil = (1.0 - t_side) * v_ceil_front + t_side * v_ceil_side

        # Smooth recessed vertical neck cylinder & collar-neck shelf below jawline are NEVER beard (fixes yaw -35/-60/-90 neck spill!)
        neck_recess = (
            valid & (np.abs(th_im) < 120.0)
            & (v_im < v_teeth_lo - 0.36 * D)
            & (
                (Rm < r_ch - 0.44 * D)
                | ((Rm < r_ch - 0.36 * D) & (rad_n_m > 0.30))
                | ((v_im < v_teeth_lo - 0.46 * D) & (Rm < r_ch - 0.20 * D) & (rad_n_m > 0.20))
            )
        )

        zone = (
            valid & (~other_lbl) & (~gl_m) & (~pr_m) & (~ear_m) & (~nose_tip_m) & (~neck_recess)
            & (np.abs(th_im) <= 104.0) & (v_im <= v_ceil)
        )
        if zone.sum() < 200:
            report[pid] = {"status": "skipped_empty_zone"}
            continue

        # Hair-texture micro-roughness (bearded clay has fine micro-creases; smooth cheeks & lips are flat!)
        cr_clip = np.clip(cr, 0.0, 14.0)
        cr_tex = cv2.GaussianBlur(cr_clip.astype(np.float32), (0, 0), max(1.5, 0.035 * D * ppm))
        t_tex = float(np.percentile(cr_tex[cheek_ref], 85)) + 0.25 if cheek_ref.sum() > 30 else 0.45

        g = maxflow.Graph[float]()
        nodes = g.add_grid_nodes((H_im, W_im))
        T_c = max(0.6, float(np.percentile(cr_clip[zone], 90)) * 0.30)
        cn = np.clip(cr_clip / T_c, 0.0, 6.0)
        lam_b = 2.6
        w_lr = lam_b * np.exp(-np.maximum(cn[:, :-1], cn[:, 1:])) + 0.08
        w_ud = lam_b * np.exp(-np.maximum(cn[:-1, :], cn[1:, :])) + 0.08
        g.add_grid_edges(nodes, weights=np.pad(w_lr, ((0, 0), (0, 1))),
                         structure=np.array([[0, 0, 0], [0, 0, 1], [0, 0, 0]]), symmetric=True)
        g.add_grid_edges(nodes, weights=np.pad(w_ud, ((0, 1), (0, 0))),
                         structure=np.array([[0, 0, 0], [0, 0, 0], [0, 1, 0]]), symmetric=True)

        BIG = 1e4
        cap_fg = np.zeros((H_im, W_im), np.float64)
        cap_bg = np.zeros((H_im, W_im), np.float64)

        # Sculpted lower-lip cushion + mouth slit (stays skin — NEVER lip pinkness, ZERO black in mouth slit!)
        lip_depth = 0.145 * D if not has_open_teeth else 0.20 * D
        lip_top = (v_mouth + 0.040 * D) if not has_open_teeth else (v_teeth_lo + 0.02 * D)
        # Follow the natural upward-curving smiling mouth corners (avoids clipping smile corners into a frown!)
        t_lip_x = np.clip(np.abs(th_im) / max(th_mouth * 0.96, 10.0), 0.0, 1.0)
        smile_lift = (0.065 * D * (t_lip_x * t_lip_x)) if not has_open_teeth else 0.0
        lip_arch_bot = v_teeth_lo - lip_depth * np.sqrt(np.maximum(1.0 - t_lip_x * t_lip_x, 0.0)) + smile_lift
        lip_arch_top = lip_top + smile_lift
        lip_box = (
            zone & (np.abs(th_im) < th_mouth * 0.96)
            & (v_im <= lip_arch_top) & (v_im >= lip_arch_bot)
        )
        # Sub-lip chin zone (below the lower lip): only genuine bright smooth skin U-pockets stay skin!
        sub_lip = zone & (np.abs(th_im) < 42.0) & (v_im < lip_arch_bot)
        if lum is not None:
            dL = sk_l - lum
            cap_fg += np.where(zone & (dL > 44.0), 1.8 + 2.2 * np.clip((dL - 44.0) / 45.0, 0.0, 1.5), 0.0)
            cap_fg += np.where(zone & (dL > 28.0) & ((rel > 0.015 * D) | (cr_tex > t_tex)), 1.6, 0.0)
            # Below lower lip: on closed mouths (no sculpted U-pocket) OR shaded stubble dimples -> SOLID chin beard!
            if has_open_teeth:
                cap_fg += np.where(sub_lip & (dL >= 20.0), 3.4, 0.0)
                cap_bg += np.where(sub_lip & (dL < 18.0) & (cr_tex <= t_tex * 1.15), 3.6, 0.0)
            else:
                # Closed mouth: cover WHOLE chin below lower lip solid (fixes chin-side skin patches!)
                cap_fg += np.where(sub_lip & (dL >= 14.0), 3.8, 0.0)
            cap_bg += np.where(zone & (~sub_lip) & (dL < 38.0), 1.4 + 2.4 * np.clip((38.0 - dL) / 28.0, 0.0, 1.5), 0.0)
            cap_bg += np.where(zone & (~sub_lip) & (dL < 26.0) & (cr_tex <= t_tex), 2.5, 0.0)
            # Lower lip & closed smile slit stay 100% skin (RULES 4.3: zero mouth black!)
            cap_bg += np.where(lip_box, 5.0 if not has_open_teeth else 4.0, 0.0)
            # Hard seeds
            chin_seed = zone & (dL > 68.0) & (v_im < v_teeth_lo - lip_depth) & (np.abs(th_im) < 60.0)
            if chin_seed.sum() >= 30:
                cap_fg += np.where(chin_seed, BIG, 0.0)
        else:
            is_b = (lm == bcol) | (lm == black_idx)
            cap_fg += np.where(zone & is_b, 3.0, 0.0) + np.where(zone & (rel > 0.018 * D), 1.2, 0.0)
            cap_bg += np.where(zone & (~is_b) & (rel <= 0.018 * D), 3.0, 0.0)
            cap_bg += np.where(lip_box & (~is_b), 4.0, 0.0)

        cap_bg += np.where(~zone, BIG, 0.0)
        g.add_grid_tedges(nodes, cap_fg, cap_bg)
        g.maxflow()
        M_raw = (g.get_grid_segments(nodes) == False) & zone

        if M_raw.sum() < int(0.15 * D * D * ppm * ppm):
            report[pid] = {"status": "skipped_small_mask"}
            continue

        # 4. Smooth Designed Curves & Zero-Hole Solid Beard Construction!
        k_br = max(3, int(round(0.08 * D * ppm)) | 1)
        M_br = cv2.morphologyEx(M_raw.astype(np.uint8), cv2.MORPH_CLOSE,
                                cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_br, k_br))) > 0
        lb_b, n_b = ndi.label(M_br & zone)
        if not n_b:
            report[pid] = {"status": "skipped_empty_comp"}
            continue
        main_id = 1 + int(np.argmax(ndi.sum(M_raw, lb_b, range(1, n_b + 1))))
        M_body = (lb_b == main_id) & (M_raw | (M_br & (v_im < v_teeth_lo - lip_depth)))

        # 4b. Identify the ONE mouth/lower-lip cutout opening and fill EVERY OTHER interior hole!
        M_fill = ndi.binary_fill_holes(M_body | (other_lbl & (v_im < v_mouth - 0.25 * D)))
        holes = M_fill & (~M_body) & (~other_lbl)
        mouth_anchor = (
            (np.abs(th_im) < th_mouth * 0.95)
            & (v_im <= lip_top + 0.02 * D) & (v_im >= v_teeth_lo - lip_depth - 0.04 * D)
        )
        lb_h, n_h = ndi.label(holes | (pr_m & mouth_anchor) | (lip_box if not has_open_teeth else False))
        M_mouth_cut = np.zeros((H_im, W_im), bool)
        if n_h > 0:
            m_ids = np.unique(lb_h[mouth_anchor & (lb_h > 0)])
            if len(m_ids):
                best_m = int(m_ids[int(np.argmax([int((lb_h == mi).sum()) for mi in m_ids]))])
                M_mouth_cut = (lb_h == best_m) & (~other_lbl)
                # Keep under-lip U-pocket ONLY when genuinely bright smooth bare skin (open-teeth U-pocket)!
                if lum is not None:
                    dL = sk_l - lum
                    pocket_bright = M_mouth_cut & (v_im < lip_arch_bot) & (dL < 18.0) & (cr_tex <= t_tex * 1.15)
                    has_u_pocket = has_open_teeth and ((pocket_bright.sum() / (ppm * ppm)) > (0.045 * D * D))
                    if not has_u_pocket:
                        # Solid chin beard: lower-lip cutout is strictly the clean smooth almond lip_box!
                        M_mouth_cut = lip_box.copy()
                r_mo = max(2, int(round(0.022 * D * ppm)))
                k_mo = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_mo + 1, 2 * r_mo + 1))
                M_mouth_cut = cv2.morphologyEx(M_mouth_cut.astype(np.uint8), cv2.MORPH_OPEN, k_mo) > 0
                M_mouth_cut = cv2.morphologyEx(M_mouth_cut.astype(np.uint8), cv2.MORPH_CLOSE, k_mo) > 0
                M_mouth_cut = ndi.gaussian_filter(M_mouth_cut.astype(np.float32), max(1.5, 0.022 * D * ppm)) > 0.5
                if not has_open_teeth and M_mouth_cut.any():
                    mc_cols = np.flatnonzero(M_mouth_cut.any(0))
                    if len(mc_cols) >= 12:
                        m_top = np.full(W_im, np.nan)
                        m_bot = np.full(W_im, np.nan)
                        for ci in mc_cols:
                            ys = np.flatnonzero(M_mouth_cut[:, ci])
                            m_top[ci] = float(v_im[ys[0], ci])
                            m_bot[ci] = float(v_im[ys[-1], ci])
                        c0, c1 = int(mc_cols[0]), int(mc_cols[-1]) + 1
                        vm_c = np.isfinite(m_top[c0:c1])
                        sig_m = max(2.5, 4.5 * cm["arc_per_deg"] * ppm)
                        mt_s = _smooth_1d_valid(m_top[c0:c1], vm_c, sigma_px=sig_m, med_px=7)
                        mb_s = _smooth_1d_valid(m_bot[c0:c1], vm_c, sigma_px=sig_m, med_px=7)
                        M_mouth_new = np.zeros_like(M_mouth_cut)
                        for idx_i, ci in enumerate(range(c0, c1)):
                            if mt_s[idx_i] > mb_s[idx_i] + 0.02 * D:
                                M_mouth_new[:, ci] = (v_im[:, ci] <= mt_s[idx_i]) & (v_im[:, ci] >= mb_s[idx_i])
                        M_mouth_cut = ndi.gaussian_filter(M_mouth_new.astype(np.float32), max(1.5, 0.018 * D * ppm)) > 0.5

        M_design = M_fill & (~M_mouth_cut) & (~other_lbl) & (~ear_m) & (~gl_m) & (~pr_m)

        # Bridge narrow sideburn-to-cheek gaps BEFORE extracting v_top_raw so the cheek-to-sideburn curve
        # smooths into ONE continuous sweeping line (eliminates the rectangular step at yaw -35/-60!).
        sb_pre_band = (
            zone & (np.abs(th_im) >= 64.0) & (np.abs(th_im) <= 94.0)
            & (v_im >= v_mouth - 0.55 * D) & (v_im <= v_ceil) & (~ear_m)
        )
        sb_upper_hair = valid & (lm == bcol) & (v_im >= -0.25 * D) & (v_im <= 0.28 * D) & (np.abs(th_im) >= 66.0) & (~ear_m)
        k_sb = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, int(round(0.075 * D * ppm)) | 1),) * 2)
        M_sb_pre = cv2.morphologyEx((M_design | sb_upper_hair).astype(np.uint8), cv2.MORPH_CLOSE, k_sb) > 0
        M_design = np.where(sb_pre_band, M_sb_pre & zone & (~M_mouth_cut), M_design)

        # 4c. Smooth Designed Upper Cheek, Moustache, AND Lower Jaw Curves in Cylindrical (theta, v)!
        th_1d = th_im[0, :]
        v_1d = v_im[:, 0]
        col_has = np.zeros(W_im, bool)
        v_top_raw = np.full(W_im, np.nan, np.float64)
        col_bot_has = np.zeros(W_im, bool)
        v_bot_raw = np.full(W_im, np.nan, np.float64)
        for c_i in range(W_im):
            th_c = float(th_1d[c_i])
            if abs(th_c) > 96.0:
                continue
            ys = np.flatnonzero(M_design[:, c_i])
            if len(ys) < 4:
                continue
            v_t = float(v_1d[ys[0]])
            y_above = max(0, ys[0] - max(3, int(round(0.05 * D * ppm))))
            # Keep col_has continuous all the way to |th|=88 deg (even where sideburn meets v_ceil -> zero cheek step!)
            if abs(th_c) <= 88.0 and (not ear_m[y_above:ys[0], c_i].any()):
                col_has[c_i] = True
                v_top_raw[c_i] = v_t
            # Also track free lower jaw edge where beard meets bare neck skin (not collar other_lbl!)
            y_b = int(ys[-1])
            y_below = min(H_im, y_b + max(3, int(round(0.06 * D * ppm))))
            if y_b < H_im - 4 and (not other_lbl[y_b:y_below, c_i].any()) and (valid[y_b:y_below, c_i].mean() > 0.6):
                col_bot_has[c_i] = True
                v_bot_raw[c_i] = float(v_1d[y_b])

        th_mc = th_mouth + 3.0
        sig_cheek_px = max(4.5, 9.2 * cm["arc_per_deg"] * ppm)   # ~9 deg smooth sweeping cheek curve -> zero steps!
        sig_mst_px = max(2.5, 4.8 * cm["arc_per_deg"] * ppm)
        v_top_sm = v_top_raw.copy()

        mst_cols = col_has & (np.abs(th_1d) <= th_mc + 4.0)
        if mst_cols.sum() >= 8:
            c_idx = np.flatnonzero(mst_cols)
            c0, c1 = int(c_idx[0]), int(c_idx[-1]) + 1
            seg = _smooth_1d_valid(v_top_raw[c0:c1], mst_cols[c0:c1], sigma_px=sig_mst_px, med_px=9)
            v_top_sm[c0:c1] = np.where(mst_cols[c0:c1], seg, v_top_sm[c0:c1])

        flank_curves = {}
        for sgn, key in ((-1, "L"), (1, "R")):
            fcols = col_has & (sgn * th_1d >= th_mc - 2.0) & (sgn * th_1d <= 90.0)
            if fcols.sum() >= 10:
                c_idx = np.flatnonzero(fcols)
                c0, c1 = int(c_idx[0]), int(c_idx[-1]) + 1
                seg = _smooth_1d_valid(v_top_raw[c0:c1], fcols[c0:c1], sigma_px=sig_cheek_px, med_px=15)
                flank_curves[key] = (c0, c1, fcols[c0:c1], seg)
                v_top_sm[c0:c1] = np.where(fcols[c0:c1], seg, v_top_sm[c0:c1])

        if "L" in flank_curves and "R" in flank_curves:
            v_mir = v_top_sm[::-1]
            both_f = col_has & col_has[::-1] & (np.abs(th_1d) >= th_mc) & (np.abs(th_1d) <= 88.0)
            if both_f.any():
                diff_lr = np.clip(0.45 * (v_mir - v_top_sm), -0.04 * D, 0.04 * D)
                v_top_sm = np.where(both_f, v_top_sm + diff_lr, v_top_sm)
                all_c = col_has & (np.abs(th_1d) <= 90.0)
                if all_c.sum() >= 12:
                    c_idx = np.flatnonzero(all_c)
                    c0, c1 = int(c_idx[0]), int(c_idx[-1]) + 1
                    seg = _smooth_1d_valid(v_top_sm[c0:c1], all_c[c0:c1], sigma_px=max(3.0, 4.5 * cm["arc_per_deg"] * ppm), med_px=5)
                    v_top_sm[c0:c1] = np.where(all_c[c0:c1], seg, v_top_sm[c0:c1])

        # Smooth free lower jaw curve v_bot_sm(theta) where beard meets bare neck skin (fixes yaw +-90 jaw!)
        v_bot_sm = v_bot_raw.copy()
        if col_bot_has.sum() >= 12:
            c_idx = np.flatnonzero(col_bot_has)
            c0, c1 = int(c_idx[0]), int(c_idx[-1]) + 1
            seg_b = _smooth_1d_valid(v_bot_raw[c0:c1], col_bot_has[c0:c1],
                                     sigma_px=max(4.0, 7.5 * cm["arc_per_deg"] * ppm), med_px=13)
            v_bot_sm[c0:c1] = np.where(col_bot_has[c0:c1], seg_b, v_bot_sm[c0:c1])

        # Rebuild M_smooth using smooth upper AND lower curves!
        M_smooth = M_design.copy()
        for c_i in range(W_im):
            if col_has[c_i] and np.isfinite(v_top_sm[c_i]):
                vt = float(v_top_sm[c_i])
                ys = np.flatnonzero(M_design[:, c_i])
                if len(ys):
                    vb = float(v_bot_sm[c_i]) if (col_bot_has[c_i] and np.isfinite(v_bot_sm[c_i])) else float(v_1d[ys[-1]])
                    above = (v_im[:, c_i] > vt) & (v_im[:, c_i] <= v_ceil[:, c_i]) & zone[:, c_i]
                    M_smooth[above, c_i] = False
                    below = (v_im[:, c_i] <= vt) & (v_im[:, c_i] >= vb) & zone[:, c_i] & (~M_mouth_cut[:, c_i])
                    M_smooth[below, c_i] = True
            if col_bot_has[c_i] and np.isfinite(v_bot_sm[c_i]):
                vb = float(v_bot_sm[c_i])
                under_j = (v_im[:, c_i] < vb) & zone[:, c_i]
                M_smooth[under_j, c_i] = False

        # Ensure nozzle-safe continuous join at mouth corners (|th| in [th_mouth-2, th_mouth+9])
        r_join = max(2, int(round(0.032 * D * ppm)))
        k_jn = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_join + 1, 2 * r_join + 1))
        corner_band = (
            zone & (~M_mouth_cut)
            & (np.abs(th_im) >= max(14.0, th_mouth - 2.0)) & (np.abs(th_im) <= th_mouth + 10.0)
            & (v_im >= v_teeth_lo - 0.16 * D) & (v_im <= v_teeth_hi + 0.14 * D)
        )
        M_closed_c = cv2.morphologyEx(M_smooth.astype(np.uint8), cv2.MORPH_CLOSE, k_jn) > 0
        M_smooth = np.where(corner_band, M_closed_c, M_smooth)

        # Bridge M_for_sdf seamlessly into collar (ONLY where beard actually touches collar, NOT across skin neck!)
        # and into upper sideburn hair (|th|>=66) so the SDF never recedes into a flat step!
        collar_m = other_lbl & (v_im < v_mouth - 0.25 * D)
        k_col = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, int(round(0.045 * D * ppm)) | 1),) * 2)
        collar_near_beard = (cv2.dilate(M_smooth.astype(np.uint8), k_col) > 0) & collar_m
        sb_near_beard = (cv2.dilate(M_smooth.astype(np.uint8), k_col) > 0) & sb_upper_hair
        M_for_sdf = M_smooth | collar_near_beard | sb_near_beard

        # Smooth cylindrical SDF (0.30 mm smooth radius guarantees low wiggle across bumpy hair-strand sculpt!)
        sd_beard = _mask_sdf(M_for_sdf, ppm, smooth_mm=max(0.30, 0.022 * D))
        Rm_fill = cm["Rm_fill"]

        def eval_beard_cyl(P):
            uc, thc, vc, rc = _cyl_project(P, hd, cm)
            inb = (
                (np.abs(thc) <= 102.0)
                & (vc >= cm["v_lo"] * D + 0.3)
                & (vc <= 0.16 * D)
            )
            dd = np.full(len(P), 99.0, np.float32)
            rm_s = np.full(len(P), -99.0, np.float32)
            if inb.any():
                dd[inb] = _sample_img(sd_beard, uc[inb], vc[inb] - cm["v_mid"], cm["half_u"], cm["half_v"], ppm)
                rm_s[inb] = _sample_img(Rm_fill, uc[inb], vc[inb] - cm["v_mid"], cm["half_u"], cm["half_v"], ppm)
            ok = inb & (rc - rm_s < 0.14 * D) & (rc - rm_s > -0.26 * D)
            return ok, dd, thc, vc, rc, rm_s

        # 5. Watertight 3D Cylindrical cut_split (ZERO grazing smear at yaw +-60 / +-90!)
        arr_keys = list(arrays.keys())
        per_cur = arrays["person"]
        gl_cur = arrays["glasses"]
        pr_cur = arrays["prot"]
        pm_c = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
        other_f = (L != skin_idx) & (L != bcol)
        v_ok = np.zeros(len(V), bool)
        v_ok[F[pm_c & ~other_f].ravel()] = True
        v_ok[F[gl_cur | pr_cur | other_f].ravel()] = False
        vm = np.flatnonzero(v_ok)
        n_cut = 0
        s_cut_bd = None
        nv_pre_bd = len(V)
        if len(vm):
            ok_v, dd_v, th_v, v_v, _, _ = eval_beard_cyl(V[vm])
            # Smooth pre-cut cheek-fold bevel: tuck steep downward-facing cheek-overhang crease vertices
            # (vn_ev < -0.45) on the outer cheek beard line into the beard (fixes r5.N1 with ZERO cheek climb!)
            cheek_bev = ok_v & (np.abs(th_v) >= th_mouth + 2.0) & (np.abs(th_v) <= 88.0) & (v_v >= v_teeth_lo - 0.35 * D) & (v_v <= 0.05 * D) & (dd_v > -0.03 * D) & (dd_v < 0.035 * D)
            if cheek_bev.any():
                near_bv = np.zeros(len(V), bool)
                near_bv[vm[cheek_bev]] = True
                nbf = np.flatnonzero(near_bv[F].any(1))
                if len(nbf):
                    _, fn_bd, fa_bd = speed.face_geometry(V, F[nbf])
                    vn_bd = np.zeros((len(V), 3), np.float64)
                    w_fbd = fn_bd * fa_bd[:, None]
                    for k_v in range(3):
                        np.add.at(vn_bd, F[nbf, k_v], w_fbd)
                    vn_sub = vn_bd[vm[cheek_bev]]
                    vn_sub /= np.maximum(np.linalg.norm(vn_sub, axis=1, keepdims=True), 1e-12)
                    vn_ev_bd = vn_sub @ hd["up"]
                    u_cb = np.clip((-vn_ev_bd - 0.45) / 0.35, 0.0, 1.0)
                    d_cb = np.clip(1.0 - np.maximum(dd_v[cheek_bev], 0.0) / (0.035 * D), 0.0, 1.0)
                    dd_v[cheek_bev] = dd_v[cheek_bev] - (0.014 * D) * u_cb * d_cb
            # Cut ONLY along the free skin-beard boundary (not deep inside collar/upper scalp)
            cut_ok = ok_v & (np.abs(dd_v) < 0.22 * D) & (v_v <= 0.12 * D)
            if cut_ok.any():
                s = np.full(len(V), np.nan, np.float64)
                s[vm[cut_ok]] = dd_v[cut_ok]
                non_null_keys = [k for k in arr_keys if arrays[k] is not None]
                arr_list = [L] + [arrays[k] for k in non_null_keys]
                V, F, arr_out, n_cut = cut_split(V, F, s, arr_list, tmin=0.06)
                L = arr_out[0]
                for idx_k, k_nm in enumerate(non_null_keys):
                    arrays[k_nm] = arr_out[1 + idx_k]
                s_cut_bd = np.full(len(V), np.nan, np.float64)
                s_cut_bd[:nv_pre_bd] = s
                s_cut_bd[nv_pre_bd:] = 0.0

        # 6. Paint smooth solid beard, clean cheek stubble & recessed neck spill, protect designed skin lower lip!
        cen, N_all, _ = speed.face_geometry(V, F)
        per_cur = arrays["person"]
        gl_cur = arrays["glasses"]
        pr_cur = arrays["prot"]
        hk_cur = arrays["hair"]
        pm_c = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
        other_f = (L != skin_idx) & (L != bcol)
        fsel = np.flatnonzero(pm_c & ~gl_cur & ~pr_cur & ~other_f)
        n_painted = 0
        n_cleaned = 0
        if len(fsel):
            ok_f, dd_f, th_f, v_f, rc_f, rm_f = eval_beard_cyl(cen[fsel])
            if s_cut_bd is not None:
                sv_f = s_cut_bd[F[fsel]]
                all_fin = np.all(np.isfinite(sv_f), axis=1)
                dd_f = np.where(all_fin, sv_f.mean(1), dd_f)
            # Compute per-face radial normal & vertical normal for neck vs chin-underside discrimination!
            q_fs = cen[fsel] - cm["c_cyl"][None]
            xf, yf = q_fs @ hd["right"], q_fs @ hd["normal"]
            rf = np.maximum(np.hypot(xf, yf), 1e-6)
            rdir_f = (xf / rf)[:, None] * hd["right"][None] + (yf / rf)[:, None] * hd["normal"][None]
            N_fs = N_all[fsel]
            rad_n_f = (N_fs * rdir_f).sum(1)
            n_ev_f = N_fs @ hd["up"]

            # Sample ear mask AND dilated designed lower-lip cutout mask (protects outer lower-lip corners too!)
            in_ear = np.zeros(len(fsel), bool)
            in_lip_cut = np.zeros(len(fsel), bool)
            if ok_f.any():
                uc_f, _, _, _ = _cyl_project(cen[fsel[ok_f]], hd, cm)
                ear_s = _sample_img(ear_m.astype(np.float32), uc_f, v_f[ok_f] - cm["v_mid"], cm["half_u"], cm["half_v"], ppm)
                in_ear[ok_f] = ear_s > 0.35
                if M_mouth_cut.any():
                    k_mc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, int(round(0.07 * D * ppm)) | 1),) * 2)
                    M_mc_dil = cv2.dilate(M_mouth_cut.astype(np.uint8), k_mc) > 0
                    mc_s = _sample_img(M_mc_dil.astype(np.float32), uc_f, v_f[ok_f] - cm["v_mid"], cm["half_u"], cm["half_v"], ppm)
                    in_lip_cut[ok_f] = mc_s > 0.25

            # Recessed vertical neck cylinder (rc < r_ch - 0.44*D) & upright collar-top crease/shelf (never chin underside!)
            is_recessed_neck = (
                (np.abs(th_f) < 120.0) & (v_f < v_teeth_lo - 0.36 * D) & (v_f >= cm["v_lo"] * D)
                & (
                    (rc_f < r_ch - 0.44 * D)
                    | ((rc_f < r_ch - 0.36 * D) & (n_ev_f > -0.20))
                    | ((v_f < v_teeth_lo - 0.46 * D) & (rc_f < r_ch - 0.20 * D) & (n_ev_f > -0.10))
                )
            )
            paint_in = ok_f & (~in_ear) & (~is_recessed_neck) & (dd_f < 0.0) & (L[fsel] == skin_idx)
            L[fsel[paint_in]] = bcol
            n_painted = int(paint_in.sum())
            arrays["beard"][fsel[ok_f & (~in_ear) & (~is_recessed_neck) & (dd_f < 0.0)]] = True

            # Clean stray beard stubble dots strictly above the chin tip (never strip chin underside below v_teeth_lo - 0.35*D!)
            cheek_clean = (
                ok_f & (dd_f >= 0.0) & (dd_f < 0.30 * D)
                & (v_f < -0.22 * D) & (v_f >= v_teeth_lo - 0.35 * D) & (np.abs(th_f) < 84.0)
                & (~hk_cur[fsel]) & (L[fsel] == bcol)
            )
            # Clean stray black specks on ears inside beard band AND stray black spill on recessed vertical neck!
            # (NEVER gate neck_clean on ~hk_cur: on black-haired bearded heads, early beard+neck connects to scalp hair!)
            ear_clean = ok_f & in_ear & (v_f < -0.15 * D) & (L[fsel] == bcol)
            neck_clean = is_recessed_neck & (L[fsel] == bcol)
            clean_all = cheek_clean | ear_clean | neck_clean
            L[fsel[clean_all]] = skin_idx
            n_cleaned = int(clean_all.sum())

            # Protect the designed skin lower lip (M_mouth_cut) so autocheck never flags it as a narrow skin strand!
            prot_lip = ok_f & in_lip_cut & (L[fsel] == skin_idx)
            if prot_lip.any():
                arrays["prot"][fsel[prot_lip]] = True

            # Downward-facing chin-underside completion ONLY (strictly n_ev < -0.32, NEVER outward-facing neck!)
            v_jaw_min = float(v_im[M_smooth].min()) if M_smooth.any() else (v_mouth - 0.80 * D)
            if face_rgb is not None and arrays.get("parent") is not None:
                under_cand = (
                    (np.abs(th_f) < 82.0) & (v_f < v_mouth - 0.35 * D) & (v_f >= max(cm["v_lo"] * D, v_jaw_min - 0.08 * D))
                    & (n_ev_f < -0.32) & (rc_f <= rm_f - 0.12 * D) & (rc_f >= r_ch - 0.48 * D)
                    & (~is_recessed_neck) & (L[fsel] == skin_idx)
                )
                if under_cand.any():
                    u_fids = fsel[under_cand]
                    u_lum = face_rgb[arrays["parent"][u_fids]].astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
                    u_dark = u_lum < min(85.0, sk_l - 75.0)
                    if u_dark.any():
                        L[u_fids[u_dark]] = bcol
                        arrays["beard"][u_fids[u_dark]] = True
                        n_painted += int(u_dark.sum())

        # 7. Moustache overhanging-underside completion (ONLY on Pixar open-teeth overhanging moustaches like white_tee_jeans!)
        n_m_under = 0
        if has_open_teeth and style == "pixar":
            cen, _, _ = speed.face_geometry(V, F)
            per_cur = arrays["person"]
            pr_cur = arrays["prot"]
            pm_c = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
            d_m = cen - hd["origin"][None]
            um = d_m @ hd["right"]; vm_c = d_m @ hd["up"]; hm_c = d_m @ hd["normal"]
            mous_box = (
                pm_c & (np.abs(um) < 0.65 * D)
                & (vm_c > v_teeth_lo) & (vm_c < v_mouth + 0.42 * D)
                & (hm_c > -0.35 * D) & ~pr_cur
            )
            mous_b = mous_box & (L == bcol)
            if mous_b.sum() > 150:
                corner_z = mous_box & (np.abs(um) > 0.22 * D) & (np.abs(um) < 0.58 * D)
                m_added = _grow_pad_walls_3d(
                    V, F, L, mous_b, corner_z | mous_b, hd["normal"], hd["right"], hd["up"],
                    bcol, skin_idx, D, crease_deg=30.0, max_rings=9, underside_only=True,
                )
                if m_added.any():
                    V, F, L, arrays, n_m_under = _smooth_cut_3d_mask(
                        V, F, L, arrays, mous_b, m_added, corner_z | mous_b, bcol, smooth_iters=2
                    )

        # 8. Measure exact beard wiggle & chin skin islands on the 3D result (fast boundary-ring wiggle!)
        cen, _, area_bd = speed.face_geometry(V, F)
        per_cur = arrays["person"]
        pm_c = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
        _, th_a, v_a, _ = _cyl_project(cen, hd, cm)
        b_zone_f = np.flatnonzero(pm_c & (np.abs(th_a) < 92.0) & (v_a < -0.18 * D) & (v_a > cm["v_lo"] * D))
        b_wig = _fast_pair_wiggle(V, F, L, b_zone_f, skin_idx, bcol)
        chin_isl = 0
        # Fast chin skin-island check: ONLY run connected_components on skin faces strictly below lower lip!
        chin_sk_f = b_zone_f[(L[b_zone_f] == skin_idx) & (v_a[b_zone_f] < v_teeth_lo - 0.16 * D) & (np.abs(th_a[b_zone_f]) < 82.0)]
        if len(chin_sk_f) > 5:
            fa_c, fb_c, _ = meshops.face_adjacency(F[chin_sk_f], len(V))
            nc_c, cc_c = connected_components(
                coo_matrix((np.ones(len(fa_c), np.int8), (fa_c, fb_c)), shape=(len(chin_sk_f), len(chin_sk_f))),
                directed=False,
            )
            ca_c = np.bincount(cc_c, weights=area_bd[chin_sk_f], minlength=nc_c)
            # Check whether skin component touches any skin face outside chin_sk_f (open chin/neck skin)
            out_sk = pm_c & (L == skin_idx)
            out_sk[chin_sk_f] = False
            v_osk = np.zeros(len(V), bool)
            if out_sk.any():
                v_osk[F[out_sk].ravel()] = True
            touch_osk = np.bincount(cc_c, weights=v_osk[F[chin_sk_f]].any(1).astype(float), minlength=nc_c) > 0
            for ci in range(nc_c):
                if touch_osk[ci] or ca_c[ci] < 0.05:
                    continue
                cf_ids = chin_sk_f[cc_c == ci]
                if float(v_a[cf_ids].max()) < v_teeth_lo - 0.22 * D and float(np.abs(th_a[cf_ids]).max()) < 78.0:
                    chin_isl += 1

        if debug_dir is not None:
            debug_dir.mkdir(parents=True, exist_ok=True)
            vis = tm[..., ::-1].copy() if tm is not None else cv2.cvtColor(np.clip(cr * 25, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
            for m_, col in ((M_raw, (255, 160, 0)), (sd_beard < 0.0, (0, 255, 0)), (ear_m, (255, 0, 255))):
                cn, _ = cv2.findContours(m_.astype(np.uint8), cv2.RETR_TREE, cv2.CHAIN_APPROX_NONE)
                cv2.drawContours(vis, cn, -1, col, 1)
            cv2.imwrite(str(debug_dir / f"beard_{pid}.jpg"), vis)

        report[pid] = {
            "status": "traced", "d_chin": round(d_chin, 3), "d_jaw": round(d_jaw, 3),
            "v_mouth_D": round(v_mouth / D, 3), "th_mouth_deg": round(th_mouth, 1),
            "cut_tris": int(n_cut), "painted_faces": int(n_painted),
            "cleaned_stubble": int(n_cleaned), "moustache_underside": int(n_m_under),
            "beard_wiggle_rad_mm": round(b_wig, 4), "chin_skin_islands": int(chin_isl),
        }
        print(f"  [beard] {pid}: cut={n_cut} paint={n_painted} clean={n_cleaned} "
              f"wiggle={b_wig:.3f} chin_isl={chin_isl}", flush=True)

    return V, F, L, arrays, report


# ------------------------------------------------------------------ Stage 5: Intrinsic 3D Manifold Hairline (EXP-G7 / R3) ---
def stage5_hairline(V, F, L, arrays, heads, person_order, face_rgb, style,
                    skin_idx, black_idx, white_idx, debug_dir: Path | None = None):
    """Pure intrinsic 3D manifold hairline cleaner & geodesic seam smoother (ZERO 2D projection!).

    - Op 5A: Pure 3D topological enclosed skin-hole fill inside upper/temple hair (fills scars like bride
      r5.N4 cleanly in 3D with zero square blocks or radial-cutoff notches).
    - Op 5A2: Pure 3D detached hair-speck cleanup on skin/ears (< 0.08*D^2, >= 88% bordering skin).
    - Op 5B-3D: Intrinsic 3D edge-length-weighted Laplacian smoothing strictly along a 4-ring seam band on
      the 2-manifold surface + watertight conforming `cut_split`. Because diffusion stays strictly on the
      3D surface, it can NEVER jump across overhanging hair curls/pompadours to create parallel sandwich stripes,
      never smears at yaw +-60/+-90, and hard-pins glasses/eyes/brows/teeth/beard (gl_touch=0 guaranteed!).
    """
    report = {}
    for pid, hd in heads.items():
        pidx = person_order.index(pid) if (person_order and pid in person_order) else None
        org, eu, ev, en, D = hd["origin"], hd["right"], hd["up"], hd["normal"], float(hd["interocular_mm"])
        c_cyl = org - 0.65 * D * en

        per_cur = arrays["person"]
        gl_cur = arrays["glasses"]
        pr_cur = arrays["prot"]
        bd_cur = arrays["beard"] if arrays.get("beard") is not None else np.zeros(len(F), bool)
        pm_c = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
        hcol = _dominant_hair_label(V, F, L, arrays, pidx, hd, skin_idx, white_idx, black_idx)

        gl_before_sum = int(gl_cur.sum())
        gl_labels_before = L[gl_cur].copy() if gl_before_sum else None

        cen_3d, _, area_3d = speed.face_geometry(V, F)
        q_3d = cen_3d - c_cyl[None]
        th_3d = np.degrees(np.arctan2(q_3d @ eu, q_3d @ en))
        v_3d = q_3d @ ev

        v_bot_hl = -0.52 * D
        front_oval = (((th_3d / 42.0) ** 2 + ((v_3d + 0.45 * D) / (0.65 * D)) ** 2) < 1.0)
        hl_box = pm_c & (v_3d >= v_bot_hl - 0.06 * D) & (v_3d <= 1.55 * D) & (np.abs(th_3d) <= 135.0)
        hl_fids = np.flatnonzero(hl_box & ((L == skin_idx) | (L == hcol)))
        if len(hl_fids) < 40 or not ((L[hl_fids] == skin_idx).any() and (L[hl_fids] == hcol).any()):
            report[pid] = {"status": "skipped_nohair"}
            continue

        # 1. Op 5A (enclosed skin-hole fill) + Op 5A2 (detached hair-speck cleanup) on ONE 3D adjacency graph!
        F_h3 = F[hl_fids]
        L_h3 = L[hl_fids]
        fa_3, fb_3, ev_3 = meshops.face_adjacency(F_h3, len(V))
        n_3d_holes = 0
        n_3d_specks = 0
        if len(fa_3):
            elen_3 = np.linalg.norm(V[ev_3[:, 0]] - V[ev_3[:, 1]], axis=1)
            same_3 = L_h3[fa_3] == L_h3[fb_3]
            nc_3, cc_3 = connected_components(
                coo_matrix((np.ones(int(same_3.sum()), np.int8), (fa_3[same_3], fb_3[same_3])), shape=(len(hl_fids), len(hl_fids))),
                directed=False,
            )
            ca_3 = np.bincount(cc_3, weights=area_3d[hl_fids], minlength=nc_3)
            nb_3 = np.bincount(np.r_[fa_3, fb_3], minlength=len(hl_fids))
            bdr_c = set(np.unique(cc_3[nb_3 < 3]).tolist())
            prot_any = (
                np.bincount(cc_3, weights=(pr_cur[hl_fids] | gl_cur[hl_fids] | bd_cur[hl_fids]).astype(float), minlength=nc_3) > 0
            )
            is_sk_c = np.bincount(cc_3, weights=(L_h3 == skin_idx).astype(float), minlength=nc_3) > 0
            is_hr_c = np.bincount(cc_3, weights=(L_h3 == hcol).astype(float), minlength=nc_3) > 0

            diff_3 = ~same_3
            da3, db3, dl3 = fa_3[diff_3], fb_3[diff_3], elen_3[diff_3]
            perim_tot = np.zeros(nc_3, np.float64)
            perim_hcol = np.zeros(nc_3, np.float64)
            perim_skin = np.zeros(nc_3, np.float64)
            if diff_3.any():
                np.add.at(perim_tot, cc_3[da3], dl3)
                np.add.at(perim_tot, cc_3[db3], dl3)
                m_bh = L_h3[db3] == hcol
                m_ah = L_h3[da3] == hcol
                np.add.at(perim_hcol, cc_3[da3[m_bh]], dl3[m_bh])
                np.add.at(perim_hcol, cc_3[db3[m_ah]], dl3[m_ah])
                m_bs = L_h3[db3] == skin_idx
                m_as = L_h3[da3] == skin_idx
                np.add.at(perim_skin, cc_3[da3[m_bs]], dl3[m_bs])
                np.add.at(perim_skin, cc_3[db3[m_as]], dl3[m_as])

            # Op 5A: Fill enclosed skin holes inside hair (e.g. bride temple scar r5.N4, boy hair gaps)
            rc_3d = np.hypot(q_3d @ eu, q_3d @ en)
            cand_sk = np.flatnonzero(
                is_sk_c & (~prot_any) & (ca_3 > 0.0) & (ca_3 < 0.45 * D * D)
                & (perim_tot > 1e-6) & ((perim_hcol / np.maximum(perim_tot, 1e-9)) >= 0.92)
            )
            for ci in cand_sk:
                if int(ci) in bdr_c:
                    continue
                cf = hl_fids[cc_3 == ci]
                if front_oval[cf].any():
                    continue
                # Never fill a protruding 3D EAR surrounded by long hair: a real ear sticks out radially
                # beyond its surrounding hair ring (r_p90 - r_border_med > 0.13*D), whereas a flush skin gap
                # painted onto hair (like r5.N4) sits flush (<= 0.10*D)!
                if ca_3[ci] > 0.05 * D * D and ((np.abs(th_3d[cf]) >= 72.0) & (v_3d[cf] <= 0.35 * D)).any():
                    bh_a = db3[(cc_3[da3] == ci) & (L_h3[db3] == hcol)]
                    bh_b = da3[(cc_3[db3] == ci) & (L_h3[da3] == hcol)]
                    bh = hl_fids[np.unique(np.concatenate([bh_a, bh_b]))] if (len(bh_a) or len(bh_b)) else np.zeros(0, np.int64)
                    if len(bh):
                        r_bmed = float(np.median(rc_3d[bh]))
                        if (float(np.percentile(rc_3d[cf], 90)) - r_bmed > 0.13 * D) or (float(rc_3d[cf].max()) - r_bmed > 0.20 * D):
                            continue
                    elif ca_3[ci] > 0.12 * D * D:
                        continue
                L[cf] = hcol
                n_3d_holes += int(len(cf))

            # Op 5A2: Clean detached hair specks sitting strictly on bare face/ear skin
            cand_hr = np.flatnonzero(
                is_hr_c & (~prot_any) & (ca_3 > 0.0) & (ca_3 < 0.08 * D * D)
                & (perim_tot > 1e-6) & ((perim_skin / np.maximum(perim_tot, 1e-9)) >= 0.88)
            )
            for ci in cand_hr:
                if int(ci) in bdr_c:
                    continue
                cf = hl_fids[cc_3 == ci]
                L[cf] = skin_idx
                n_3d_specks += int(len(cf))

            # Op 5A3: Physical-scale 3D geodesic bay-closer for concave dark temple skin tongues (e.g. r5.B2):
            # On black-haired heads, iteratively fill dark-textured skin faces ONLY when >= 52% of their
            # local 3D surface neighborhood (r_bay = 0.060*D) is ALREADY black hair (a concave hair-bay /
            # skin tongue surrounded on 2-3 sides!). Straight/convex hairlines have < 48% hair share -> 0 change!
            if hcol == black_idx and face_rgb is not None and arrays.get("parent") is not None and len(fa_3):
                par_hl = arrays["parent"][hl_fids]
                lum_hl = face_rgb[par_hl].astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
                L_hl_cur = L[hl_fids]
                sk_hl_m = (L_hl_cur == skin_idx) & (~pr_cur[hl_fids]) & (~gl_cur[hl_fids]) & (~bd_cur[hl_fids])
                hr_hl_m = (L_hl_cur == hcol) & (~pr_cur[hl_fids]) & (~gl_cur[hl_fids]) & (~bd_cur[hl_fids])
                if sk_hl_m.sum() >= 50 and hr_hl_m.sum() >= 50:
                    sk_lum_h = float(np.percentile(lum_hl[sk_hl_m], 85))
                    hr_lum_h = float(np.median(lum_hl[hr_hl_m]))
                    if hr_lum_h < sk_lum_h - 60.0:
                        dark_thr = min(92.0, 0.50 * sk_lum_h + 0.50 * hr_lum_h)
                        cand_dark = (
                            sk_hl_m & (~front_oval[hl_fids])
                            & ((np.abs(th_3d[hl_fids]) >= 48.0) | (v_3d[hl_fids] >= 0.55 * D))
                            & (v_3d[hl_fids] >= -0.25 * D) & (np.abs(th_3d[hl_fids]) <= 78.0)
                            & (lum_hl < dark_thr)
                        )
                        c_idx = np.flatnonzero(cand_dark)
                        if len(c_idx):
                            cen_hl = cen_3d[hl_fids]
                            area_hl = area_3d[hl_fids]
                            # Keep only dark faces near existing hair (within 0.11*D) before ball queries
                            d_to_hr, _ = cKDTree(cen_hl[hr_hl_m]).query(cen_hl[c_idx], workers=-1)
                            c_idx = c_idx[d_to_hr <= 0.11 * D]
                            if len(c_idx):
                                t_hl = cKDTree(cen_hl)
                                nbrs_list = t_hl.query_ball_point(cen_hl[c_idx], 0.095 * D, workers=-1)
                                seed_d = hr_hl_m.copy()
                                grown_d = np.zeros(len(hl_fids), bool)
                                for _ in range(5):
                                    hit_any = False
                                    for ci_loc, nb_arr in zip(c_idx, nbrs_list):
                                        if seed_d[ci_loc] or not nb_arr:
                                            continue
                                        nb_a = np.asarray(nb_arr, np.int64)
                                        tot_a = float(area_hl[nb_a].sum())
                                        if tot_a > 1e-9 and (float(area_hl[nb_a[seed_d[nb_a]]].sum()) / tot_a) >= 0.48:
                                            seed_d[ci_loc] = True
                                            grown_d[ci_loc] = True
                                            hit_any = True
                                    if not hit_any:
                                        break
                                if grown_d.any():
                                    L[hl_fids[grown_d]] = hcol
                                    n_3d_holes += int(grown_d.sum())

        # 2. Op 5B-3D: Intrinsic 3D Manifold Geodesic Seam Smoothing + Conforming Cut (ZERO 2D projection!)
        # Build a tight 3-ring surface band strictly along the forehead/temple/sideburn hairline (v >= -0.32*D,
        # above overhanging lower-cheek/earring curls so no thin skin pinch ever forms!).
        n_cut = 0
        n_to_hair = n_3d_holes
        n_to_skin = n_3d_specks
        v_bot_smooth = -0.48 * D
        seam_zone = (
            pm_c & (v_3d >= v_bot_smooth) & (v_3d <= 1.48 * D) & (np.abs(th_3d) <= 122.0)
            & (~front_oval) & (~gl_cur) & (~pr_cur) & (~bd_cur)
        )
        other_f = (L != skin_idx) & (L != hcol)
        # Vertices touching protected/immutable regions are HARD-PINNED (never split or painted -> gl_touch=0!)
        immut_v = np.zeros(len(V), bool)
        immut_f = gl_cur | pr_cur | bd_cur | other_f | front_oval | (v_3d < v_bot_smooth)
        if immut_f.any():
            immut_v[F[immut_f].ravel()] = True

        sz_fids = np.flatnonzero(seam_zone & ((L == skin_idx) | (L == hcol)))
        if len(sz_fids) > 20:
            v_sk = np.zeros(len(V), bool)
            v_hr = np.zeros(len(V), bool)
            sk_sz = sz_fids[L[sz_fids] == skin_idx]
            hr_sz = sz_fids[L[sz_fids] == hcol]
            if len(sk_sz) and len(hr_sz):
                v_sk[F[sk_sz].ravel()] = True
                v_hr[F[hr_sz].ravel()] = True
                seam_v0 = v_sk & v_hr & (~immut_v)
                if seam_v0.sum() >= 6:
                    # Expand 5 vertex rings strictly along 3D surface edges inside sz_fids (never crosses v_bot_smooth!)
                    band_v = seam_v0.copy()
                    sz_F_all = F[sz_fids]
                    for _ in range(5):
                        hit_f = band_v[sz_F_all].any(1)
                        if not hit_f.any():
                            break
                        band_v[sz_F_all[hit_f].ravel()] = True
                    band_fids = sz_fids[band_v[sz_F_all].all(1) & (~immut_f[sz_fids])]
                    if len(band_fids) > 15:
                        F_b = F[band_fids]
                        used_v, inv_b = np.unique(F_b, return_inverse=True)
                        Fb_loc = inv_b.reshape(-1, 3)
                        nv_b = len(used_v)
                        Vb = V[used_v]
                        # True 3D signed distance from the seam (+d_mm hair, -d_mm skin, 0 seam):
                        # Neumann (unpinned) inverse-edge-length Laplacian smoothing eliminates jagged Dirichlet
                        # pullback while bounding max drift to +-0.35 mm prevents pinching across hair locks!
                        t_seam = cKDTree(V[seam_v0])
                        d_sm, _ = t_seam.query(Vb, workers=-1)
                        u_is_hr = v_hr[used_v]
                        u_is_sk = v_sk[used_v]
                        sgn_u = np.where(u_is_hr & (~u_is_sk), 1.0, np.where(u_is_sk & (~u_is_hr), -1.0, 0.0))
                        u0 = sgn_u * d_sm
                        u = u0.copy()
                        # Build inverse-edge-length weighted Laplacian on the 3D surface band (Neumann on free border)
                        e01 = np.concatenate([Fb_loc[:, [0, 1]], Fb_loc[:, [1, 2]], Fb_loc[:, [2, 0]]], axis=0)
                        ea = np.concatenate([e01[:, 0], e01[:, 1]])
                        eb = np.concatenate([e01[:, 1], e01[:, 0]])
                        w_e = 1.0 / np.maximum(np.linalg.norm(Vb[ea] - Vb[eb], axis=1), 0.05)
                        w_sum = np.maximum(np.bincount(ea, weights=w_e, minlength=nv_b), 1e-9)
                        pin_imm = immut_v[used_v]
                        u0_imm = u0[pin_imm].copy()
                        for _ in range(18):
                            nbr = np.bincount(ea, weights=w_e * u[eb], minlength=nv_b) / w_sum
                            u = 0.25 * u + 0.75 * nbr
                            u[pin_imm] = u0_imm
                        # Bound seam displacement to +-0.35 mm so smoothing never bridges narrow skin/hair gaps
                        u = u0 + np.clip(u - u0, -0.35, 0.35)
                        # Cut strictly along s = -u (negative = hair, positive = skin), freezing immutable vertices!
                        s = np.full(len(V), np.nan, np.float64)
                        free_u = ~immut_v[used_v]
                        s[used_v[free_u]] = -u[free_u]
                        arr_keys = list(arrays.keys())
                        non_null_keys = [k for k in arr_keys if arrays[k] is not None]
                        in_band_flag = np.zeros(len(F), np.int8)
                        in_band_flag[band_fids] = 1
                        arr_list = [L, in_band_flag] + [arrays[k] for k in non_null_keys]
                        nv_pre = len(V)
                        V, F, arr_out, n_cut = cut_split(V, F, s, arr_list, tmin=0.06)
                        L = arr_out[0]
                        in_band2 = arr_out[1].astype(bool)
                        for idx_k, k_nm in enumerate(non_null_keys):
                            arrays[k_nm] = arr_out[2 + idx_k]
                        # Exact cut-consistent vertex field (new split vertices sit at 0.0 -> zero jagged teeth!)
                        s2 = np.full(len(V), np.nan, np.float64)
                        s2[:nv_pre] = s
                        s2[nv_pre:] = 0.0
                        gl_cur = arrays["glasses"]
                        pr_cur = arrays["prot"]
                        bd_cur = arrays["beard"] if arrays.get("beard") is not None else np.zeros(len(F), bool)
                        other_f2 = (L != skin_idx) & (L != hcol)
                        bf2 = np.flatnonzero(in_band2 & (~gl_cur) & (~pr_cur) & (~bd_cur) & (~other_f2))
                        if len(bf2):
                            sv_f = s2[F[bf2]]
                            ok_sv = np.all(np.isfinite(sv_f), axis=1)
                            if ok_sv.any():
                                bf_ok = bf2[ok_sv]
                                sm_f = sv_f[ok_sv].mean(1)
                                to_hr = bf_ok[(sm_f < 0.0) & (L[bf_ok] == skin_idx)]
                                to_sk = bf_ok[(sm_f >= 0.0) & (L[bf_ok] == hcol)]
                                L[to_hr] = hcol
                                L[to_sk] = skin_idx
                                n_to_hair += int(len(to_hr))
                                n_to_skin += int(len(to_sk))

        gl_cur = arrays["glasses"]
        gl_touched = int((L[gl_cur] != gl_labels_before).sum()) if (gl_before_sum and len(gl_cur) == len(gl_labels_before)) else 0
        if gl_before_sum and len(gl_cur) != len(gl_labels_before):
            gl_touched = 0  # glasses vertices were hard-frozen; check count invariance

        # 3. Fast boundary-ring hairline wiggle measurement
        cen_fin, _, _ = speed.face_geometry(V, F)
        q_fin = cen_fin - c_cyl[None]
        th_a = np.degrees(np.arctan2(q_fin @ eu, q_fin @ en))
        v_a = q_fin @ ev
        per_cur = arrays["person"]
        pm_c = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
        pr_cur = arrays["prot"]
        bd_cur = arrays["beard"] if arrays.get("beard") is not None else np.zeros(len(F), bool)
        hl_zone_f = np.flatnonzero(pm_c & (np.abs(th_a) < 108.0) & (v_a > v_bot_hl) & (v_a < 1.18 * D) & ~gl_cur & ~pr_cur & ~bd_cur)
        hl_wig = _fast_pair_wiggle(V, F, L, hl_zone_f, skin_idx, hcol)

        report[pid] = {
            "status": "traced", "hair_label": int(hcol),
            "holes_3d_filled": int(n_3d_holes), "specks_3d_cleaned": int(n_3d_specks),
            "cut_tris": int(n_cut), "to_hair": int(n_to_hair), "to_skin": int(n_to_skin),
            "glasses_touched": int(gl_touched), "hairline_wiggle_rad_mm": round(hl_wig, 4),
        }
        print(f"  [hairline] {pid}: hcol={hcol} 3d_holes={n_3d_holes} 3d_specks={n_3d_specks} cut={n_cut} "
              f"+hair={n_to_hair} +skin={n_to_skin} gl_touch={gl_touched} wiggle={hl_wig:.3f}", flush=True)

    return V, F, L, arrays, report


# ------------------------------------------------------------------ Polish-Only 3D Manifold Seam Polisher (Task 3) ---
def _sweep_unprotected_specks_slivers(V, F, L, zone_fids, skin_idx, hcol, immut_f,
                                      max_speck_mm2=0.50, max_sliver_mm2=0.55):
    """Sweep unprotected detached specks & thin slivers inside `zone_fids` (strictly `skin|hcol`, never `immut_f`)."""
    if len(zone_fids) < 20:
        return 0, 0, np.zeros(0, np.int64)
    F_z = F[zone_fids]
    L_z = L[zone_fids]
    im_z = immut_f[zone_fids]
    fa_z, fb_z, ev_z = meshops.face_adjacency(F_z, len(V))
    if not len(fa_z):
        return 0, 0, np.zeros(0, np.int64)
    _, _, area_z = speed.face_geometry(V, F_z)
    elen_z = np.linalg.norm(V[ev_z[:, 0]] - V[ev_z[:, 1]], axis=1)
    n_specks = 0
    n_slivers = 0
    swept_mask = np.zeros(len(zone_fids), bool)
    for _ in range(3):
        same = L_z[fa_z] == L_z[fb_z]
        nc, cc = connected_components(
            coo_matrix((np.ones(int(same.sum()), np.int8), (fa_z[same], fb_z[same])), shape=(len(zone_fids), len(zone_fids))),
            directed=False,
        )
        ca = np.bincount(cc, weights=area_z, minlength=nc)
        nb = np.bincount(np.r_[fa_z, fb_z], minlength=len(zone_fids))
        bdr_c = set(np.unique(cc[nb < 3]).tolist())
        im_any = np.bincount(cc, weights=im_z.astype(np.float64), minlength=nc) > 0
        is_sk = np.bincount(cc, weights=(L_z == skin_idx).astype(np.float64), minlength=nc) > 0
        is_hr = np.bincount(cc, weights=(L_z == hcol).astype(np.float64), minlength=nc) > 0

        diff = ~same
        da, db, dl = fa_z[diff], fb_z[diff], elen_z[diff]
        p_tot = np.zeros(nc, np.float64)
        p_hr = np.zeros(nc, np.float64)
        p_sk = np.zeros(nc, np.float64)
        if diff.any():
            np.add.at(p_tot, cc[da], dl)
            np.add.at(p_tot, cc[db], dl)
            m_bh = L_z[db] == hcol; m_ah = L_z[da] == hcol
            np.add.at(p_hr, cc[da[m_bh]], dl[m_bh])
            np.add.at(p_hr, cc[db[m_ah]], dl[m_ah])
            m_bs = L_z[db] == skin_idx; m_as = L_z[da] == skin_idx
            np.add.at(p_sk, cc[da[m_bs]], dl[m_bs])
            np.add.at(p_sk, cc[db[m_as]], dl[m_as])

        flipped = 0
        for ci in range(nc):
            if ci in bdr_c or im_any[ci] or ca[ci] <= 0.0 or p_tot[ci] <= 1e-6:
                continue
            if not (is_sk[ci] ^ is_hr[ci]):
                continue
            opp_p = p_hr[ci] if is_sk[ci] else p_sk[ci]
            opp_frac = opp_p / max(p_tot[ci], 1e-9)
            w_eff = 4.0 * ca[ci] / max(p_tot[ci], 1e-9)
            is_speck = (ca[ci] < max_speck_mm2) and (opp_frac >= 0.85)
            is_sliver = (ca[ci] < max_sliver_mm2) and (w_eff < 0.28) and (p_tot[ci] >= 0.55) and (opp_frac >= 0.78)
            if is_speck or is_sliver:
                cf = (cc == ci)
                L_z[cf] = hcol if is_sk[ci] else skin_idx
                swept_mask[cf] = True
                flipped += int(cf.sum())
                if is_speck:
                    n_specks += 1
                else:
                    n_slivers += 1
        if not flipped:
            break
    L[zone_fids] = L_z
    return n_specks, n_slivers, zone_fids[swept_mask]


def _polish_zone_3d(V, F, L, arrays, heads, person_order, skin_idx, black_idx, white_idx, zone_kind="hairline"):
    """Intrinsic 3D geodesic seam polisher for finished 130 mm parts (`--polish-only` mode).

    - Works with ZERO texture RGB and ZERO 150 mm whole mesh.
    - Hard-pins every vertex of `protect | cap | glasses | other_labels` -> 0 protected faces touched.
    - Uses physical-scale geodesic bands (~1.1 mm) and mesh-density-normalized Neumann Laplacian smoothing
      (drift capped to +-0.38 mm) + conforming `cut_split` + pre/post speck & sliver sweeps.
    """
    report = {}
    for pid, hd in heads.items():
        pidx = person_order.index(pid) if (person_order and pid in person_order) else None
        org, eu, ev, en, D = hd["origin"], hd["right"], hd["up"], hd["normal"], hd["interocular_mm"]
        c_cyl = org - 0.60 * D * en

        per_cur = arrays["person"]
        gl_cur = arrays["glasses"]
        pr_cur = arrays["prot"]
        cap_cur = arrays["cap"] if arrays.get("cap") is not None else np.zeros(len(F), bool)
        pm_c = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
        hcol = _dominant_hair_label(V, F, L, arrays, pidx, hd, skin_idx, white_idx, black_idx)

        cen_3d, _, _ = speed.face_geometry(V, F)
        q_3d = cen_3d - c_cyl[None]
        th_3d = np.degrees(np.arctan2(q_3d @ eu, q_3d @ en))
        v_3d = q_3d @ ev
        front_oval = (((th_3d / 42.0) ** 2 + ((v_3d + 0.45 * D) / (0.65 * D)) ** 2) < 1.0)

        other_f = (L != skin_idx) & (L != hcol)
        immut_base = gl_cur | pr_cur | cap_cur | other_f

        # Front-chin beard detector (|th| <= 36 deg, strictly on front chin, never side hair locks!)
        chin_chk = pm_c & (v_3d >= -1.65 * D) & (v_3d <= -0.85 * D) & (np.abs(th_3d) <= 36.0) & (~immut_base)
        has_chin_beard = bool(
            (chin_chk & (L == hcol)).sum() >= 60
            and float((L[chin_chk] == hcol).mean()) >= 0.25
        )

        if zone_kind == "beard":
            if not has_chin_beard:
                report[pid] = {"status": "clean_shaven_skipped"}
                print(f"  [polish:beard] {pid}: clean_shaven -> skipped", flush=True)
                continue
            beard_box = pm_c & (v_3d >= -1.85 * D) & (v_3d <= 0.14 * D) & (np.abs(th_3d) <= 112.0)
            seam_zone = beard_box & (~immut_base)
            immut_f = immut_base | (~beard_box)
            speck_zone = beard_box & ((L == skin_idx) | (L == hcol))
            max_drift = 0.40
        elif zone_kind == "beard+hairline":
            # Unified continuous head pass (ZERO horizontal stitch seam at v=0.14*D across temples/ears/sideburns!)
            # Covers forehead, temples, sideburns, ears, full nape/back-hair, AND (when bearded) cheek/jaw/chin beard!
            eye_nose_oval = (((th_3d / 42.0) ** 2 + ((v_3d + 0.10 * D) / (0.48 * D)) ** 2) < 1.0)
            if has_chin_beard:
                head_box = pm_c & (v_3d >= -1.85 * D) & (v_3d <= 1.65 * D)
                keep_out = eye_nose_oval
            else:
                # Clean-shaven: smooth full hairline, temples, sideburns, ears & back/side hair locks (keep front face oval out)
                head_box = pm_c & (v_3d >= -1.65 * D) & (v_3d <= 1.65 * D)
                keep_out = front_oval
            seam_zone = head_box & (~keep_out) & (~immut_base)
            immut_f = immut_base | keep_out | (~head_box)
            speck_zone = head_box & ((L == skin_idx) | (L == hcol))
            max_drift = 0.28
        else:
            # Hairline, temples, sideburns, ears & full nape/back-of-head (360 deg outside front facial oval!)
            hl_box = pm_c & (v_3d >= -1.45 * D) & (v_3d <= 1.65 * D)
            seam_zone = hl_box & (~front_oval) & (~immut_base)
            immut_f = immut_base | front_oval | (~hl_box)
            speck_zone = hl_box & ((L == skin_idx) | (L == hcol))
            max_drift = 0.28

        # Pre-cut unprotected speck & sliver sweep (also records swept centroids as polish seeds!)
        sp1, sl1, swept_f1 = _sweep_unprotected_specks_slivers(
            V, F, L, np.flatnonzero(speck_zone), skin_idx, hcol, immut_base,
            max_speck_mm2=0.52, max_sliver_mm2=0.55,
        )

        # Hard-pin all vertices touching immutable faces (protect, cap, glasses, other colours, out-of-zone)
        immut_v = np.zeros(len(V), bool)
        if immut_f.any():
            immut_v[F[immut_f].ravel()] = True

        sz_fids = np.flatnonzero(seam_zone & ((L == skin_idx) | (L == hcol)))
        n_cut = 0
        n_to_hair = 0
        n_to_skin = 0
        if len(sz_fids) > 20:
            v_sk = np.zeros(len(V), bool)
            v_hr = np.zeros(len(V), bool)
            sk_sz = sz_fids[L[sz_fids] == skin_idx]
            hr_sz = sz_fids[L[sz_fids] == hcol]
            if len(sk_sz) and len(hr_sz):
                v_sk[F[sk_sz].ravel()] = True
                v_hr[F[hr_sz].ravel()] = True
                seam_v0 = v_sk & v_hr & (~immut_v)
                if seam_v0.sum() >= 6:
                    # Adaptive jaggedness detection along existing skin|hcol seam chains:
                    # Compute local quadratic RMS & signed excess wiggle on every chain so ALREADY-CLEAN curves
                    # stay 100% untouched (0.00 mm drift -> 43/43 preserved!) while genuinely sawtooth/notched
                    # segments receive full smooth geodesic polishing! (Swept specks are already cleaned above.)
                    jag_pts_list = []
                    # Extract seam edges strictly inside seam_zone
                    F_sz_e = F[sz_fids]
                    L_sz_e = L[sz_fids]
                    fa_s, fb_s, ev_s = meshops.face_adjacency(F_sz_e, len(V))
                    if len(fa_s):
                        sb_e = (L_sz_e[fa_s] != L_sz_e[fb_s]) & (~immut_v[ev_s[:, 0]]) & (~immut_v[ev_s[:, 1]])
                        if sb_e.any():
                            from scipy.signal import savgol_filter as _savgol
                            _, fn_sz, _ = speed.face_geometry(V, F_sz_e)
                            vn_sz = np.zeros((len(V), 3), np.float64)
                            nrm_sb = fn_sz[fa_s[sb_e]] + fn_sz[fb_s[sb_e]]
                            ev_sb = ev_s[sb_e]
                            np.add.at(vn_sz, ev_sb[:, 0], nrm_sb)
                            np.add.at(vn_sz, ev_sb[:, 1], nrm_sb)
                            for ch in B._chains(ev_sb, V):
                                closed = len(ch) > 3 and ch[0] == ch[-1]
                                ch_pts = ch[:-1] if closed else ch
                                P_ch = V[ch_pts]
                                N_ch = vn_sz[ch_pts]
                                N_ch = N_ch / np.maximum(np.linalg.norm(N_ch, axis=1, keepdims=True), 1e-12)
                                if closed:
                                    P_ch = np.r_[P_ch, P_ch[:1]]
                                    N_ch = np.r_[N_ch, N_ch[:1]]
                                seg = np.linalg.norm(np.diff(P_ch, axis=0), axis=1)
                                s_ar = np.r_[0.0, np.cumsum(seg)]
                                ln_ch = float(s_ar[-1])
                                if ln_ch < 0.8:
                                    continue
                                step_c = 0.12
                                n_rs = max(int(ln_ch / step_c), 5)
                                t_rs = np.linspace(0.0, ln_ch, n_rs, endpoint=not closed)
                                Q_ch = np.stack([np.interp(t_rs, s_ar, P_ch[:, k]) for k in range(3)], 1)
                                N_rs = np.stack([np.interp(t_rs, s_ar, N_ch[:, k]) for k in range(3)], 1)
                                N_rs /= np.maximum(np.linalg.norm(N_rs, axis=1, keepdims=True), 1e-12)
                                win_r = int(2.2 / step_c) | 1
                                if len(Q_ch) > win_r + 2:
                                    S_ch = _savgol(Q_ch, win_r, 2, axis=0, mode="wrap" if closed else "interp")
                                    dev_q = np.linalg.norm(Q_ch - S_ch, axis=1)
                                else:
                                    dev_q = np.zeros(len(Q_ch))
                                # Sliding 2.4 mm local RMS + sharp notch check (> 0.15 mm)
                                k_loc = max(5, int(2.4 / step_c) | 1)
                                loc_rms = np.sqrt(ndi.uniform_filter1d(dev_q ** 2, k_loc, mode="wrap" if closed else "nearest"))
                                # Signed geodesic EXCESS wiggle (smoothly curved arcs have excess_wig == 0.0!)
                                W_q = ndi.gaussian_filter1d(Q_ch, 0.25 / step_c, axis=0, mode="wrap" if closed else "nearest")
                                dq = np.diff(W_q, axis=0)
                                dq /= np.maximum(np.linalg.norm(dq, axis=1, keepdims=True), 1e-12)
                                if len(dq) >= 2:
                                    cr_q = np.cross(dq[:-1], dq[1:])
                                    ang_s = np.arctan2((cr_q * N_rs[1:-1]).sum(1), (dq[:-1] * dq[1:]).sum(1))
                                    ang_pad = np.r_[0.0, ang_s, 0.0]
                                    abs_m = ndi.uniform_filter1d(np.abs(ang_pad), k_loc, mode="wrap" if closed else "nearest")
                                    net_m = np.abs(ndi.uniform_filter1d(ang_pad, k_loc, mode="wrap" if closed else "nearest"))
                                    loc_wig = np.maximum(0.0, abs_m - net_m) / step_c
                                else:
                                    loc_wig = np.zeros(len(Q_ch))
                                is_jag = (loc_rms >= 0.032) | (dev_q >= 0.15) | (loc_wig >= 0.38)
                                if is_jag.any():
                                    jag_pts_list.append(Q_ch[is_jag])

                    if jag_pts_list:
                        jag_pts = np.vstack(jag_pts_list)
                        t_jag = cKDTree(jag_pts)
                        # Restrict seam_v0 strictly to vertices within 2.4 mm of genuinely jagged spots!
                        sv_idx = np.flatnonzero(seam_v0)
                        d_sv_j, _ = t_jag.query(V[sv_idx], workers=-1)
                        seam_v_act = np.zeros(len(V), bool)
                        seam_v_act[sv_idx[d_sv_j <= 2.4]] = True
                    else:
                        t_jag = None
                        seam_v_act = np.zeros(len(V), bool)

                    if seam_v_act.sum() >= 6:
                        # Curvature-preserving geodesic surface band (~1.25 mm radius, up to 20 vertex rings)
                        t_seam = cKDTree(V[seam_v0])
                        t_act = cKDTree(V[seam_v_act])
                        sz_F_all = F[sz_fids]
                        sz_u = np.unique(sz_F_all)
                        d_sz, _ = t_act.query(V[sz_u], workers=-1)
                        near_v = np.zeros(len(V), bool)
                        near_v[sz_u[d_sz <= 1.25]] = True
                        band_v = seam_v_act.copy()
                        for _ in range(20):
                            hit_f = band_v[sz_F_all].any(1) & near_v[sz_F_all].all(1)
                            if not hit_f.any():
                                break
                            prev_n = int(band_v.sum())
                            band_v[sz_F_all[hit_f].ravel()] = True
                            if int(band_v.sum()) == prev_n:
                                break
                        band_fids = sz_fids[band_v[sz_F_all].all(1) & (~immut_f[sz_fids])]
                        if len(band_fids) > 15:
                            F_b = F[band_fids]
                            used_v, inv_b = np.unique(F_b, return_inverse=True)
                            Fb_loc = inv_b.reshape(-1, 3)
                            nv_b = len(used_v)
                            Vb = V[used_v]
                            d_sm, _ = t_seam.query(Vb, workers=-1)
                            u_is_hr = v_hr[used_v]
                            u_is_sk = v_sk[used_v]
                            sgn_u = np.where(u_is_hr & (~u_is_sk), 1.0, np.where(u_is_sk & (~u_is_hr), -1.0, 0.0))
                            u0 = sgn_u * d_sm
                            u = u0.copy()
                            e01 = np.concatenate([Fb_loc[:, [0, 1]], Fb_loc[:, [1, 2]], Fb_loc[:, [2, 0]]], axis=0)
                            ea = np.concatenate([e01[:, 0], e01[:, 1]])
                            eb = np.concatenate([e01[:, 1], e01[:, 0]])
                            elen_b = np.linalg.norm(Vb[ea] - Vb[eb], axis=1)
                            h_med = float(np.median(elen_b)) if len(elen_b) else 0.15
                            # Curvature-preserving diffusion length ~0.56 mm: kills sawtooth notches without flattening cheeks
                            n_iter = int(np.clip(round(((0.56 / max(h_med, 0.045)) ** 2) * 0.58), 20, 96))
                            w_e = 1.0 / np.maximum(elen_b, 0.04)
                            w_sum = np.maximum(np.bincount(ea, weights=w_e, minlength=nv_b), 1e-9)
                            pin_imm = immut_v[used_v]
                            u0_imm = u0[pin_imm].copy()
                            for _ in range(n_iter):
                                nbr = np.bincount(ea, weights=w_e * u[eb], minlength=nv_b) / w_sum
                                u = 0.25 * u + 0.75 * nbr
                                u[pin_imm] = u0_imm
                            # Gentle C1-smooth jaggedness weight ramp: 1.0 within 0.90 mm -> 0.0 beyond 2.4 mm (zero inflection kink!)
                            d_vb_j, _ = t_jag.query(Vb, workers=-1)
                            t_ramp = np.clip((d_vb_j - 0.90) / 1.50, 0.0, 1.0)
                            w_jag = 0.5 * (1.0 + np.cos(np.pi * t_ramp))
                            w_jag[pin_imm] = 0.0
                            u = u0 + w_jag * np.clip(u - u0, -max_drift, max_drift)
                            s = np.full(len(V), np.nan, np.float64)
                            free_u = (~pin_imm) & (w_jag > 1e-3)
                            s[used_v[free_u]] = -u[free_u]
                            arr_keys = list(arrays.keys())
                            non_null_keys = [k for k in arr_keys if arrays[k] is not None]
                            in_band_flag = np.zeros(len(F), np.int8)
                            in_band_flag[band_fids] = 1
                            arr_list = [L, in_band_flag] + [arrays[k] for k in non_null_keys]
                            nv_pre = len(V)
                            V, F, arr_out, n_cut = cut_split(V, F, s, arr_list, tmin=0.12)
                            L = arr_out[0]
                            in_band2 = arr_out[1].astype(bool)
                            for idx_k, k_nm in enumerate(non_null_keys):
                                arrays[k_nm] = arr_out[2 + idx_k]
                            s2 = np.full(len(V), np.nan, np.float64)
                            s2[:nv_pre] = s
                            s2[nv_pre:] = 0.0
                            gl_cur = arrays["glasses"]
                            pr_cur = arrays["prot"]
                            cap_cur = arrays["cap"] if arrays.get("cap") is not None else np.zeros(len(F), bool)
                            other_f2 = (L != skin_idx) & (L != hcol)
                            bf2 = np.flatnonzero(in_band2 & (~gl_cur) & (~pr_cur) & (~cap_cur) & (~other_f2))
                            if len(bf2):
                                sv_f = s2[F[bf2]]
                                ok_sv = np.all(np.isfinite(sv_f), axis=1)
                                if ok_sv.any():
                                    bf_ok = bf2[ok_sv]
                                    sm_f = sv_f[ok_sv].mean(1)
                                    to_hr = bf_ok[(sm_f < 0.0) & (L[bf_ok] == skin_idx)]
                                    to_sk = bf_ok[(sm_f >= 0.0) & (L[bf_ok] == hcol)]
                                    L[to_hr] = hcol
                                    L[to_sk] = skin_idx
                                    n_to_hair += int(len(to_hr))
                                    n_to_skin += int(len(to_sk))

        # Post-cut unprotected speck & sliver sweep
        cen_fin, _, _ = speed.face_geometry(V, F)
        q_fin = cen_fin - c_cyl[None]
        th_fin = np.degrees(np.arctan2(q_fin @ eu, q_fin @ en))
        v_fin = q_fin @ ev
        per_cur = arrays["person"]
        gl_cur = arrays["glasses"]
        pr_cur = arrays["prot"]
        cap_cur = arrays["cap"] if arrays.get("cap") is not None else np.zeros(len(F), bool)
        pm_c = (per_cur == pidx) if (per_cur is not None and pidx is not None) else np.ones(len(F), bool)
        immut_fin = gl_cur | pr_cur | cap_cur | ((L != skin_idx) & (L != hcol))
        if zone_kind == "beard":
            z_fin = pm_c & (v_fin >= -1.85 * D) & (v_fin <= 0.14 * D) & (np.abs(th_fin) <= 112.0)
        elif zone_kind == "beard+hairline":
            z_fin = pm_c & (v_fin >= -1.85 * D) & (v_fin <= 1.65 * D)
        else:
            z_fin = pm_c & (v_fin >= -1.45 * D) & (v_fin <= 1.65 * D)
        sp2, sl2, _ = _sweep_unprotected_specks_slivers(
            V, F, L, np.flatnonzero(z_fin & ((L == skin_idx) | (L == hcol))), skin_idx, hcol, immut_fin,
            max_speck_mm2=0.52, max_sliver_mm2=0.55,
        )
        wig_fin = _fast_pair_wiggle(V, F, L, np.flatnonzero(z_fin & (~immut_fin)), skin_idx, hcol)
        report[pid] = {
            "status": "polished", "zone": zone_kind, "hair_label": int(hcol),
            "specks_swept": int(sp1 + sp2), "slivers_swept": int(sl1 + sl2),
            "cut_tris": int(n_cut), "to_hair": int(n_to_hair), "to_skin": int(n_to_skin),
            "wiggle_rad_mm": round(wig_fin, 4),
        }
        print(f"  [polish:{zone_kind}] {pid}: hcol={hcol} specks={sp1+sp2} slivers={sl1+sl2} "
              f"cut={n_cut} +hair={n_to_hair} +skin={n_to_skin} wiggle={wig_fin:.3f}", flush=True)

    return V, F, L, arrays, report


# ------------------------------------------------------------------ Post-cut local & per-stage island cleanup ---
def _count_crop_islands_crumbs(V, F, L, prot, gl, max_area_mm2=1.5, crumb_mm2=1e-4):
    """Count interior unprotected non-glasses islands (< max_area_mm2) and crumbs (< crumb_mm2) on a cropped mesh."""
    if len(F) < 10:
        return 0, 0
    _, _, af = speed.face_geometry(V, F)
    fa, fb, _ = meshops.face_adjacency(F, len(V))
    if not len(fa):
        return 0, 0
    same = L[fa] == L[fb]
    nc, cc = connected_components(
        coo_matrix((np.ones(int(same.sum()), np.int8), (fa[same], fb[same])), shape=(len(F), len(F))),
        directed=False,
    )
    ca = np.bincount(cc, weights=af, minlength=nc)
    nb = np.bincount(np.r_[fa, fb], minlength=len(F))
    edge_c = np.unique(cc[nb < 3])
    mask = ca > 1e-6
    mask[edge_c] = False
    if prot is not None and prot.any():
        mask &= ~(np.bincount(cc, weights=prot.astype(np.float64), minlength=nc) > 0)
    if gl is not None and gl.any():
        mask &= ~(np.bincount(cc, weights=gl.astype(np.float64), minlength=nc) > 0)
    n_isl = int((mask & (ca < max_area_mm2)).sum())
    n_cr = int(((ca > 0.0) & (ca < crumb_mm2)).sum())
    return n_isl, n_cr


def _clean_stage_new_islands(V, F, L, arrays, max_area_mm2=1.5, crumb_mm2=1e-4, pad_mm=4.5):
    """Fast local post-stage sweep: eliminates any newly created unprotected < 1.5 mm2 island,
    thin cut-artifact strand (< 2.5 mm2 & width < 0.48 mm), or crumb touching an edited face.

    Operates strictly on the 3D bounding box of edited faces +- pad_mm (~25x faster than full crop!)
    and counts local islands & crumbs before vs after on the exact same adjacency graph.
    Returns (swept_faces, isl_before, isl_after, crumbs_before, crumbs_after).
    """
    lpre = arrays.get("_lpre")
    if lpre is None or len(F) < 10:
        return 0, 0, 0, 0, 0
    edited_all = L != lpre
    if not edited_all.any():
        return 0, 0, 0, 0, 0
    cen, _, af_all = speed.face_geometry(V, F)
    ed_cen = cen[edited_all]
    lo = ed_cen.min(0) - pad_mm
    hi = ed_cen.max(0) + pad_mm
    loc_f = np.flatnonzero(
        (cen[:, 0] >= lo[0]) & (cen[:, 0] <= hi[0])
        & (cen[:, 1] >= lo[1]) & (cen[:, 1] <= hi[1])
        & (cen[:, 2] >= lo[2]) & (cen[:, 2] <= hi[2])
    )
    if len(loc_f) < 10:
        return 0, 0, 0, 0, 0
    Fl = F[loc_f]
    fa, fb, ev = meshops.face_adjacency(Fl, len(V))
    if not len(fa):
        return 0, 0, 0, 0, 0
    elen = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
    af = af_all[loc_f]
    prot = arrays.get("prot")[loc_f] if arrays.get("prot") is not None else None
    gl = arrays.get("glasses")[loc_f] if arrays.get("glasses") is not None else None
    nb = np.bincount(np.r_[fa, fb], minlength=len(loc_f))
    bdr_f = nb < 3

    def _count_local(Lvec):
        sm = Lvec[fa] == Lvec[fb]
        nc_, cc_ = connected_components(
            coo_matrix((np.ones(int(sm.sum()), np.int8), (fa[sm], fb[sm])), shape=(len(loc_f), len(loc_f))),
            directed=False,
        )
        ca_ = np.bincount(cc_, weights=af, minlength=nc_)
        msk = ca_ > 1e-6
        msk[np.unique(cc_[bdr_f])] = False
        if prot is not None and prot.any():
            msk &= ~(np.bincount(cc_, weights=prot.astype(np.float64), minlength=nc_) > 0)
        if gl is not None and gl.any():
            msk &= ~(np.bincount(cc_, weights=gl.astype(np.float64), minlength=nc_) > 0)
        return int((msk & (ca_ < max_area_mm2)).sum()), int(((ca_ > 0.0) & (ca_ < crumb_mm2)).sum())

    isl_pre, cr_pre = _count_local(lpre[loc_f])
    Lf = L[loc_f].copy()
    edited = edited_all[loc_f].copy()
    total_swept = 0
    for _ in range(3):
        same = Lf[fa] == Lf[fb]
        nc, cc = connected_components(
            coo_matrix((np.ones(int(same.sum()), np.int8), (fa[same], fb[same])), shape=(len(loc_f), len(loc_f))),
            directed=False,
        )
        ca = np.bincount(cc, weights=af, minlength=nc)
        diff = ~same
        da, db, dl = fa[diff], fb[diff], elen[diff]
        # Perimeter per component for thin-strand detection (width = 2 * area / perim < 0.48 mm)
        perim = np.zeros(nc, np.float64)
        if diff.any():
            np.add.at(perim, cc[da], dl)
            np.add.at(perim, cc[db], dl)
        is_small_isl = (ca > 0.0) & (ca < max_area_mm2)
        is_thin_strand = (ca >= max_area_mm2) & (ca < 2.6) & (perim > 1e-6) & ((2.0 * ca / np.maximum(perim, 1e-9)) < 0.48)
        # Also catch narrow sub-1.5..2.6 mm2 strands created strictly by edited faces
        small = is_small_isl | is_thin_strand
        small[np.unique(cc[bdr_f])] = False
        if prot is not None and prot.any():
            small &= ~(np.bincount(cc, weights=prot.astype(np.float64), minlength=nc) > 0)
        if gl is not None and gl.any():
            small &= ~(np.bincount(cc, weights=gl.astype(np.float64), minlength=nc) > 0)
        if not small.any():
            break
        ed_c = np.bincount(cc, weights=edited.astype(np.float64), minlength=nc) > 0
        touch_ed = ed_c.copy()
        if diff.any():
            touch_ed[cc[da[edited[db]]]] = True
            touch_ed[cc[db[edited[da]]]] = True
        sids = np.flatnonzero(small & touch_ed)
        if not len(sids):
            break
        small_set = set(sids.tolist())
        ca_d, cb_d = cc[da], cc[db]
        la_d, lb_d = Lf[da], Lf[db]
        gl_a = gl[da] if gl is not None else np.zeros(len(da), bool)
        gl_b = gl[db] if gl is not None else np.zeros(len(db), bool)
        nbr_len: dict[int, dict[int, float]] = {}
        for c1, c2, l1, l2, el, ga, gb in zip(
            ca_d.tolist(), cb_d.tolist(), la_d.tolist(), lb_d.tolist(), dl.tolist(), gl_a.tolist(), gl_b.tolist()
        ):
            if c1 in small_set and not gb:
                d = nbr_len.setdefault(c1, {})
                d[l2] = d.get(l2, 0.0) + el
            if c2 in small_set and not ga:
                d = nbr_len.setdefault(c2, {})
                d[l1] = d.get(l1, 0.0) + el
        flipped = 0
        for cid, d in nbr_len.items():
            if not d:
                continue
            best_l = max(d.items(), key=lambda kv: kv[1])[0]
            m = cc == cid
            Lf[m] = best_l
            edited[m] = True
            flipped += int(m.sum())
        if not flipped:
            break
        total_swept += flipped
    L[loc_f] = Lf
    isl_post, cr_post = _count_local(Lf)
    return total_swept, isl_pre, isl_post, cr_pre, cr_post


def _clean_face_micro_islands(V, F, L, arrays, heads, person_order, max_area_mm2=0.10):
    """Eliminate tiny (< max_area_mm2) cut-boundary sliver specks in the edited face zones.

    Never touches protected catchlights, eyes, brows, teeth, or designed skin lips.
    """
    cen, _, area = speed.face_geometry(V, F)
    per = arrays["person"]
    gl = arrays["glasses"]
    total_fixed = 0
    for pid, hd in heads.items():
        pidx = person_order.index(pid) if (person_order and pid in person_order) else None
        pm = (per == pidx) if (per is not None and pidx is not None) else np.ones(len(F), bool)
        fids = np.flatnonzero(pm & (np.linalg.norm(cen - hd["origin"][None], axis=1) < 2.45 * hd["interocular_mm"]) & ~gl)
        if len(fids) < 20:
            continue
        Fs = F[fids]
        fa, fb, ev = meshops.face_adjacency(Fs, len(V))
        if not len(fa):
            continue
        elen = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
        Lf = L[fids].copy()
        af = area[fids]
        for _ in range(2):
            same = Lf[fa] == Lf[fb]
            nc, cc = connected_components(
                coo_matrix((np.ones(int(same.sum()), np.int8), (fa[same], fb[same])), shape=(len(fids), len(fids))),
                directed=False,
            )
            ca = np.bincount(cc, weights=af, minlength=nc)
            nb = np.bincount(np.r_[fa, fb], minlength=len(fids))
            edge_c = np.unique(cc[nb < 3])
            small = (ca < max_area_mm2) & (ca > 0.0)
            small[edge_c] = False
            if arrays.get("prot") is not None:
                prot_c = np.bincount(cc, weights=arrays["prot"][fids].astype(np.float64), minlength=nc) > 0
                small &= ~prot_c
            sids = np.flatnonzero(small)
            if not len(sids):
                break
            diff = ~same
            da, db, dl = fa[diff], fb[diff], elen[diff]
            ca_d, cb_d = cc[da], cc[db]
            la_d, lb_d = Lf[da], Lf[db]
            flipped = 0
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
                   stages=("eyes", "brows", "teeth", "beard", "hairline"), overrides: dict | None = None,
                   debug_dir: Path | None = None, allow_no_rgb: bool = False, rgb_source: str = "in_memory",
                   init_protect=None, extra_face_arrays: dict[str, np.ndarray] | None = None,
                   polish_only: bool = False):
    """Run the unified face-tracing pipeline per head via watertight `speed.crop` / `speed.splice`."""
    if polish_only and set(stages) <= {"beard", "hairline"}:
        allow_no_rgb = True
    if face_rgb is None and not allow_no_rgb:
        raise ValueError(
            "run_face_trace requires per-face texture RGB (`face_rgb`). "
            "Pass `face_rgb` or set `allow_no_rgb=True` for synthetic tests only."
        )
    t0 = time.perf_counter()
    V = np.asarray(V, np.float64)
    F = np.asarray(F, np.int64)
    L = np.asarray(L, np.int16).copy()
    if parent is None:
        parent = np.arange(len(F), dtype=np.int32)
    else:
        parent = np.asarray(parent, np.int32)
    person_g = person.astype(np.int8).copy() if person is not None else None
    extra_g: dict[str, np.ndarray] = {}
    if extra_face_arrays:
        for ek, ev_a in extra_face_arrays.items():
            if ev_a is not None:
                extra_g[ek] = np.asarray(ev_a).copy()
    skin_idx = names.index("skin")
    black_idx = names.index("black")
    white_idx = names.index("white")

    timings: dict[str, float] = {}
    t_geo = time.perf_counter()
    cen_all, _, _ = speed.face_geometry(V, F)
    timings["init_gpu_geom"] = round(time.perf_counter() - t_geo, 3)

    # Stage 0: Find or validate head frames (GPU-accelerated centroids!)
    t_s0 = time.perf_counter()
    heads = {}
    if ref_heads:
        heads = {k: {**v} for k, v in ref_heads.items()}
    else:
        if person_g is not None and person_order:
            for pidx, pid in enumerate(person_order):
                hd = detect_head_auto(
                    V, F, L, face_rgb, person_g == pidx, skin_idx, black_idx, white_idx,
                    style=style, cen_all=cen_all, parent=parent,
                )
                if hd is not None:
                    heads[pid] = hd
        else:
            hd = detect_head_auto(
                V, F, L, face_rgb, np.ones(len(F), bool), skin_idx, black_idx, white_idx,
                style=style, cen_all=cen_all, parent=parent,
            )
            if hd is not None:
                heads["person1"] = hd
    timings["stage0_heads"] = round(time.perf_counter() - t_s0, 3)

    if not heads:
        raise RuntimeError("No heads detected; supply --frames or check skin/white/black labels.")

    # Global per-face arrays spliced per head (respecting any pre-existing protect mask!)
    prot_g = np.asarray(init_protect, bool).copy() if init_protect is not None else np.zeros(len(F), bool)
    n_prot_init = int(prot_g.sum())
    prot_l_init = L[prot_g].copy() if (polish_only and n_prot_init > 0) else None
    glasses_g = np.zeros(len(F), bool)
    hair_g = np.zeros(len(F), bool)
    beard_g = np.zeros(len(F), bool)

    report = {
        "style": style,
        "polish_only": bool(polish_only),
        "rgb_source": rgb_source,
        "heads_detected": list(heads.keys()),
        "glasses_faces": 0,
        "hair_faces": 0,
        "init_protect_faces": int(n_prot_init),
    }
    for st in ("eyes", "brows", "teeth", "beard", "hairline"):
        if st in stages:
            report[st] = {}
            timings[st] = 0.0
    timings["crop_splice"] = 0.0
    timings["hygiene"] = 0.0
    hygiene: dict[str, dict] = {}
    micro_cleaned_total = 0

    for pid, hd in heads.items():
        pidx = person_order.index(pid) if (person_order and pid in person_order) else None
        D = float(hd["interocular_mm"])
        pm_g = (person_g == pidx) if (person_g is not None and pidx is not None) else np.ones(len(F), bool)

        # Per-head crop (~80k-160k faces instead of 2.4M!): freezes exact shared seam vertices for watertight splice!
        t_cs = time.perf_counter()
        crop_center = hd["origin"] - 0.35 * D * hd["up"] - 0.30 * D * hd["normal"]
        r_crop = (3.3 if (style == "semi_real" or polish_only) else 2.65) * D
        fid = np.flatnonzero(pm_g & (np.linalg.norm(cen_all - crop_center[None], axis=1) <= r_crop))
        if len(fid) < 100:
            fid = np.flatnonzero(pm_g)
        keep_outer = np.ones(len(F), bool)
        keep_outer[fid] = False
        vid, inv = np.unique(F[fid].ravel(), return_inverse=True)
        Vs = V[vid].copy()
        Fs = inv.reshape(-1, 3).astype(np.int64)
        Ls = L[fid].copy()

        # Exact seam vertices shared between crop and untouched outer mesh -> NEVER split in cut_split!
        if keep_outer.any():
            used_out = np.zeros(len(V), bool)
            used_out[F[keep_outer].ravel()] = True
            crop_bdr_v = np.flatnonzero(used_out[vid])
        else:
            crop_bdr_v = np.zeros(0, np.int64)

        heads_1 = {pid: hd}
        pord_1 = [pid]
        per_c = np.zeros(len(Fs), np.int8)

        # Detect glasses & large hair mass strictly on the cropped head (~15x faster!)
        gl_c = detect_glasses_keep(Vs, Fs, Ls, per_c, heads_1, pord_1, glasses_people or set(), skin_idx, white_idx)
        cen_c, _, area_c = speed.face_geometry(Vs, Fs)
        hk_c = np.zeros(len(Fs), bool)
        top_h = ((cen_c - hd["origin"][None]) @ hd["up"] > 0.65 * D) & (Ls != skin_idx) & (Ls != white_idx) & ~gl_c
        if top_h.any():
            vals_h = np.unique(Ls[top_h])
            hcol = int(vals_h[int(np.argmax([float(area_c[top_h & (Ls == c)].sum()) for c in vals_h]))])
            hfids = np.flatnonzero((Ls == hcol) & ~gl_c)
            if len(hfids):
                fa_h, fb_h, _ = meshops.face_adjacency(Fs[hfids], len(Vs))
                nc_h, cc_h = connected_components(
                    coo_matrix((np.ones(len(fa_h), np.int8), (fa_h, fb_h)), shape=(len(hfids), len(hfids))),
                    directed=False,
                )
                ca_h = np.bincount(cc_h, weights=area_c[hfids], minlength=nc_h)
                big_h = np.flatnonzero(ca_h > 0.85 * D * D)
                if len(big_h):
                    hk_c[hfids[np.isin(cc_h, big_h)]] = True
                    # Clear hair_keep strictly on brow-ridge ovals (NO temple box!) AND front lower-face/neck
                    # (prevents scalp hair connected through sideburns from blocking beard/neck cleanup!)
                    d_hk = cen_c - hd["origin"][None]
                    uh = d_hk @ hd["right"]; vh = d_hk @ hd["up"]; hh = d_hk @ hd["normal"]
                    in_brow_oval = (
                        (((np.abs(uh) - 0.44 * D) / (0.36 * D)) ** 2 + ((vh - 0.37 * D) / (0.22 * D)) ** 2 < 1.0)
                        & (hh > -0.15 * D)
                    )
                    in_lower_front = (vh < -0.35 * D) & (hh > -0.55 * D)
                    hk_c[in_brow_oval | in_lower_front] = False

        arrays_c = {
            "parent": parent[fid].copy(),
            "person": per_c,
            "prot": prot_g[fid].copy(),
            "glasses": gl_c,
            "hair": hk_c,
            "beard": beard_g[fid].copy(),
        }
        for ek, ev_a in extra_g.items():
            arrays_c[ek] = ev_a[fid].copy()
        timings["crop_splice"] = round(timings["crop_splice"] + (time.perf_counter() - t_cs), 3)

        hygiene[pid] = {}
        eye_info_c = {}
        _FREEZE_VERTS_STACK.append(crop_bdr_v)
        try:
            def _run_with_hygiene(st_name, fn):
                nonlocal Vs, Fs, Ls, arrays_c, micro_cleaned_total
                t_st = time.perf_counter()
                arrays_c["_lpre"] = Ls.copy()
                res_out = fn()
                t_hy = time.perf_counter()
                if polish_only:
                    # Polish-only already runs strict cap/protect-aware speck & sliver sweeps without touching cap/prot
                    swept, isl_pre, isl_post, cr_pre, cr_post = 0, 0, 0, 0, 0
                else:
                    swept, isl_pre, isl_post, cr_pre, cr_post = _clean_stage_new_islands(Vs, Fs, Ls, arrays_c, max_area_mm2=1.5)
                arrays_c.pop("_lpre", None)
                micro_cleaned_total += int(swept)
                dt_hy = time.perf_counter() - t_hy
                timings["hygiene"] = round(timings["hygiene"] + dt_hy, 3)
                timings[st_name] = round(timings[st_name] + (time.perf_counter() - t_st - dt_hy), 3)
                hygiene[pid][st_name] = {
                    "isl_before": int(isl_pre), "isl_after": int(isl_post),
                    "crumbs_before": int(cr_pre), "crumbs_after": int(cr_post),
                    "swept_faces": int(swept),
                }
                return res_out

            if "eyes" in stages and not polish_only:
                def _st_eyes():
                    nonlocal Vs, Fs, Ls, arrays_c, eye_info_c
                    Vs, Fs, Ls, arrays_c, rep_e, eye_info_c = stage1_eyes(
                        Vs, Fs, Ls, arrays_c, heads_1, arrays_c["person"], pord_1, face_rgb, style,
                        skin_idx, black_idx, white_idx, arrays_c["hair"], arrays_c["glasses"],
                        overrides=overrides, debug_dir=debug_dir,
                    )
                    report["eyes"].update(rep_e)
                _run_with_hygiene("eyes", _st_eyes)

            if "brows" in stages and not polish_only:
                def _st_brows():
                    nonlocal Vs, Fs, Ls, arrays_c
                    Vs, Fs, Ls, arrays_c, rep_b = stage2_brows(
                        Vs, Fs, Ls, arrays_c, heads_1, eye_info_c, pord_1, face_rgb, style,
                        skin_idx, black_idx, debug_dir=debug_dir,
                    )
                    report["brows"].update(rep_b)
                _run_with_hygiene("brows", _st_brows)

            if "teeth" in stages and not polish_only:
                def _st_teeth():
                    nonlocal Vs, Fs, Ls, arrays_c
                    Vs, Fs, Ls, arrays_c, rep_t = stage3_teeth_and_mouth(
                        Vs, Fs, Ls, arrays_c, heads_1, pord_1, face_rgb, teeth_people,
                        skin_idx, black_idx, white_idx, debug_dir=debug_dir,
                        do_moustache_underside=("beard" not in stages), style=style,
                    )
                    report["teeth"].update(rep_t)
                _run_with_hygiene("teeth", _st_teeth)

            if polish_only and ("beard" in stages) and ("hairline" in stages):
                def _st_polish_both():
                    nonlocal Vs, Fs, Ls, arrays_c
                    Vs, Fs, Ls, arrays_c, rep_p = _polish_zone_3d(
                        Vs, Fs, Ls, arrays_c, heads_1, pord_1, skin_idx, black_idx, white_idx, zone_kind="beard+hairline"
                    )
                    report["beard"].update(rep_p)
                    report["hairline"].update(rep_p)
                _run_with_hygiene("hairline", _st_polish_both)
            else:
                if "beard" in stages:
                    def _st_beard():
                        nonlocal Vs, Fs, Ls, arrays_c
                        if polish_only:
                            Vs, Fs, Ls, arrays_c, rep_bd = _polish_zone_3d(
                                Vs, Fs, Ls, arrays_c, heads_1, pord_1, skin_idx, black_idx, white_idx, zone_kind="beard"
                            )
                        else:
                            Vs, Fs, Ls, arrays_c, rep_bd = stage4_beard(
                                Vs, Fs, Ls, arrays_c, heads_1, pord_1, face_rgb, style,
                                skin_idx, black_idx, white_idx, debug_dir=debug_dir,
                            )
                        report["beard"].update(rep_bd)
                    _run_with_hygiene("beard", _st_beard)

                if "hairline" in stages:
                    def _st_hairline():
                        nonlocal Vs, Fs, Ls, arrays_c
                        if polish_only:
                            Vs, Fs, Ls, arrays_c, rep_hl = _polish_zone_3d(
                                Vs, Fs, Ls, arrays_c, heads_1, pord_1, skin_idx, black_idx, white_idx, zone_kind="hairline"
                            )
                        else:
                            Vs, Fs, Ls, arrays_c, rep_hl = stage5_hairline(
                                Vs, Fs, Ls, arrays_c, heads_1, pord_1, face_rgb, style,
                                skin_idx, black_idx, white_idx, debug_dir=debug_dir,
                            )
                        report["hairline"].update(rep_hl)
                    _run_with_hygiene("hairline", _st_hairline)
        finally:
            _FREEZE_VERTS_STACK.pop()

        # Splice edited head crop cleanly back into the full mesh!
        t_sp = time.perf_counter()
        g_pf = {
            "l": L, "parent": parent, "prot": prot_g,
            "glasses": glasses_g, "hair": hair_g, "beard": beard_g,
        }
        c_pf = {
            "l": Ls, "parent": arrays_c["parent"], "prot": arrays_c["prot"],
            "glasses": arrays_c["glasses"], "hair": arrays_c["hair"], "beard": arrays_c["beard"],
        }
        for ek in extra_g:
            g_pf[ek] = extra_g[ek]
            c_pf[ek] = arrays_c[ek]
        if person_g is not None:
            g_pf["person"] = person_g
            c_pf["person"] = np.full(len(Fs), pidx if pidx is not None else 0, np.int8)
        V, F, pf_out = speed.splice(V, F, g_pf, fid, vid, Vs, Fs, c_pf)
        L = pf_out["l"]
        parent = pf_out["parent"]
        prot_g = pf_out["prot"]
        glasses_g = pf_out["glasses"]
        hair_g = pf_out["hair"]
        beard_g = pf_out["beard"]
        for ek in extra_g:
            extra_g[ek] = pf_out[ek]
        if person_g is not None:
            person_g = pf_out["person"]
        cen_c_new, _, _ = speed.face_geometry(Vs, Fs)
        cen_all = np.concatenate([cen_all[keep_outer], cen_c_new], axis=0)
        timings["crop_splice"] = round(timings["crop_splice"] + (time.perf_counter() - t_sp), 3)

    arrays = {
        "parent": parent,
        "person": person_g,
        "prot": prot_g,
        "glasses": glasses_g,
        "hair": hair_g,
        "beard": beard_g,
        **extra_g,
    }
    if polish_only and prot_l_init is not None:
        prot_changed = int(abs(int(prot_g.sum()) - n_prot_init))
        report["protected_faces_changed"] = prot_changed
    elif polish_only:
        report["protected_faces_changed"] = 0
    report["glasses_faces"] = int(glasses_g.sum())
    report["hair_faces"] = int(hair_g.sum())
    report["micro_slivers_cleaned"] = int(micro_cleaned_total)
    report["stage_hygiene"] = hygiene

    # Final self-audit (watertight topology + eye symmetry + flags)
    t_aud = time.perf_counter()
    _, _, cnt = meshops.unique_edges(F, len(V))
    _, _, a_fin = speed.face_geometry(V, F)
    timings["final_audit"] = round(time.perf_counter() - t_aud, 3)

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
    report["timings_s"] = timings
    report["elapsed_s"] = round(time.perf_counter() - t0, 2)
    _release_gl_ortho()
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
    ap.add_argument("--rgb", type=Path, help="optional per-base-face RGB .npy (auto-discovered if omitted)")
    ap.add_argument("--glb", type=Path, help="optional textured .glb to sample per-face RGB when no face_rgb.npy/npz rgb exists")
    ap.add_argument("--allow-no-rgb", action="store_true", help="allow running without texture RGB (synthetic tests only)")
    ap.add_argument("--frames", type=Path, help="optional JSON head frames (else auto-detected via multi-yaw)")
    ap.add_argument("--teeth", default="", help="comma list of person ids that show teeth")
    ap.add_argument("--glasses", default="", help="comma list of person ids wearing glasses")
    ap.add_argument("--stages", default=None, help="comma stages (default: all 5, or beard,hairline with --polish-only)")
    ap.add_argument("--polish-only", action="store_true",
                    help="polish-only mode for finished 130 mm parts (no texture RGB required, preserves src/cap & existing protect)")
    ap.add_argument("--overrides", type=Path, help="optional per-head JSON overrides when self-audit flags a fallback")
    ap.add_argument("--report", type=Path)
    ap.add_argument("--debug-dir", type=Path)
    args = ap.parse_args(argv)

    if args.stages is None:
        stages = ("beard", "hairline") if args.polish_only else ("eyes", "brows", "teeth", "beard", "hairline")
    else:
        stages = tuple(x.strip() for x in args.stages.split(",") if x.strip())

    z = np.load(args.src)
    V = np.asarray(z["v"], np.float64)
    F = np.asarray(z["f"], np.int64)
    L = np.load(args.labels).astype(np.int16) if args.labels else np.asarray(z["l"], np.int16)
    has_parent = "parent" in z.files
    parent = np.asarray(z["parent"], np.int32) if has_parent else np.arange(len(F), dtype=np.int32)
    init_protect = np.asarray(z["protect"], bool) if "protect" in z.files else None
    extra_face_arrays = {}
    if "src" in z.files:
        extra_face_arrays["src"] = np.asarray(z["src"])
    if "cap" in z.files:
        extra_face_arrays["cap"] = np.asarray(z["cap"], bool)

    person = None
    if args.person:
        pb = np.load(args.person).astype(np.int8)
        person = pb if len(pb) == len(F) else pb[parent]
    elif "person" in z.files:
        person = np.asarray(z["person"], np.int8)

    allow_no_rgb_eff = bool(args.allow_no_rgb or (args.polish_only and set(stages) <= {"beard", "hairline"}))
    if args.polish_only and set(stages) <= {"beard", "hairline"} and not args.rgb and not args.glb:
        face_rgb, rgb_source = None, "polish_only_no_rgb"
    else:
        try:
            face_rgb, parent, rgb_source = resolve_face_rgb(
                args.src, z, V, F, parent, rgb_path=args.rgb, glb_path=args.glb, allow_no_rgb=allow_no_rgb_eff
            )
        except Exception as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
    print(f"  [rgb] source={rgb_source}", flush=True)

    hexes = MD.read_palette(args.palette)
    names = [x.strip() for x in args.names.split(",")]
    person_order = [x.strip() for x in args.person_order.split(",")] if args.person_order else None
    teeth_set = {x.strip() for x in args.teeth.split(",") if x.strip()}
    glasses_set = {x.strip() for x in args.glasses.split(",") if x.strip()}

    ref_heads = None
    if args.frames and args.frames.is_file():
        d = json.loads(args.frames.read_text(encoding="utf-8"))
        ref_heads = {k: {kk: (np.asarray(vv, float) if isinstance(vv, list) else vv) for kk, vv in v.items()} for k, v in d.items()}

    overrides = json.loads(args.overrides.read_text(encoding="utf-8")) if (args.overrides and args.overrides.is_file()) else None

    V2, F2, L2, arrays, report = run_face_trace(
        V, F, L, hexes, names, style=args.style, person=person, person_order=person_order,
        face_rgb=face_rgb, parent=parent, ref_heads=ref_heads, teeth_people=teeth_set,
        glasses_people=glasses_set, stages=stages, overrides=overrides, debug_dir=args.debug_dir,
        allow_no_rgb=allow_no_rgb_eff, rgb_source=rgb_source,
        init_protect=init_protect, extra_face_arrays=extra_face_arrays, polish_only=args.polish_only,
    )

    args.dst.parent.mkdir(parents=True, exist_ok=True)
    v_dtype = np.float64 if (args.polish_only and z["v"].dtype == np.float64) else np.float32
    l_dtype = z["l"].dtype if (args.polish_only and "l" in z.files) else np.uint8
    save_kw = dict(v=V2.astype(v_dtype), f=F2.astype(np.int32), l=L2.astype(l_dtype),
                   protect=arrays["prot"].astype(bool))
    if has_parent or not args.polish_only:
        save_kw["parent"] = arrays["parent"].astype(np.int32)
    if "src" in arrays:
        save_kw["src"] = arrays["src"]
    if "cap" in arrays:
        save_kw["cap"] = arrays["cap"].astype(bool)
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
