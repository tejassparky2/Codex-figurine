"""Mesh intake and measurement for any Tripo GLB (docs/WORKFLOW_V2.md S3): everything that can be MEASURED from the
mesh is measured here and written as data, so no script carries a model's millimetres.

  frame      Y-up GLB -> Z up, front -Y, mm at the ordered height, centred, standing on z = 0; welded by position
  front      the side on which faces are detected becomes the front (the mesh is turned if Tripo's front is wrong)
  topology   open edges, non-manifold edges, bodies (weld first: often already printable, RULES 1.8)
  soles      contact area on the floor and the plane cut that reaches 80 % (RULES 5.7); measured, not cut here
  texture    how much of the surface is shadow-dark (the texture is evidence only, RULES 4.7)
  people     one entry per detected head, left to right: head box + a seed point (the hook for the people split)
  heads      a FACE frame per head (eye axis, up, normal), yaw / roll of the head
  landmarks  eye openings traced on the GREY SCULPT in the face frame (RULES 4.10: never only on the texture):
             corners, width, height at the iris, outline; mouth corners and the mouth line; teeth seen or not
  cache      adjacency + dihedral angles keyed by the mesh hash (optional; ~27 bytes per face on disk)

Detectors: OpenCV's bundled Haar cascades find faces and eyes on the texture render (no download; they did find
the chibi hiker and the semi-realistic cap bust).  A detector only says WHERE to look; every number that is used for
design comes from the sculpt.  When a detector misses, give the two eye centres per head under "overrides" and
the rest is still measured.

Sides: "eye_l" / "eye_r" are the VIEWER's left and right (image sides), as in JOB.yaml measured.eyes.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

_SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

FACE_PPM = 40.0                # px/mm of the face-frame maps (as the family 70th front design)
SOLE_NEAR_MM = 0.6             # "in contact": within this of the floor (army couple measurement, SESSION_LOG 11-30)
SOLE_TARGET = 0.80             # RULES 5.7


# ------------------------------------------------------------------ load / frame / weld ---
def file_sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 22), b""):
            h.update(blk)
    return h.hexdigest()[:16]


def load_any(path):
    """GLB (Y up, front +Z) or .npz (v, f[, rgb]; already Z up) -> V float64, F int32, C uint8 per vertex, y_up."""
    path = Path(path)
    if path.suffix.lower() == ".npz":
        z = np.load(path)
        V = np.asarray(z["v"], np.float64)
        C = np.asarray(z["rgb"], np.uint8) if "rgb" in z.files else np.full((len(V), 3), 190, np.uint8)
        return V, np.asarray(z["f"], np.int32), C, False
    import glbread
    V, F, C = glbread.load_colored(path)
    return V, F.astype(np.int32), C, True


def to_print_frame(V, height, y_up=True, turn_deg=0.0):
    P = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1) if y_up else V.copy()
    if turn_deg:
        a = np.radians(turn_deg)
        R = np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]])
        P = P @ R.T
    s = height / np.ptp(P[:, 2]) if height else 1.0
    P = P * s
    P[:, 0] -= (P[:, 0].min() + P[:, 0].max()) / 2
    P[:, 1] -= (P[:, 1].min() + P[:, 1].max()) / 2
    P[:, 2] -= P[:, 2].min()
    return P.astype(np.float32), float(s)


def weld(V, F, C, tol=1e-5):
    """Weld by position (as glb_check.py: 1e-5 mm) with a lexsort on integers, which stays small in memory."""
    q = np.rint(V.astype(np.float64) / tol).astype(np.int64)
    order = np.lexsort((q[:, 2], q[:, 1], q[:, 0]))
    qs = q[order]
    new = np.r_[True, (np.diff(qs, axis=0) != 0).any(1)]
    gid = np.cumsum(new) - 1
    inv = np.empty(len(V), np.int64)
    inv[order] = gid
    first = order[new]
    Fw = inv[F]
    keep = (Fw[:, 0] != Fw[:, 1]) & (Fw[:, 1] != Fw[:, 2]) & (Fw[:, 0] != Fw[:, 2])
    return V[first], Fw[keep].astype(np.int32), C[first], int((~keep).sum())


def topology(V, F):
    import meshops
    _, _, cnt = meshops.unique_edges(F.astype(np.int64), len(V))
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = len(V)
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]]]).astype(np.int64)
    nb, lab = connected_components(coo_matrix((np.ones(len(e), bool), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)
    sizes = np.bincount(lab[F[:, 0]], minlength=nb)
    return {"open_edges": int((cnt == 1).sum()), "nonmanifold_edges": int((cnt > 2).sum()), "bodies": int(nb),
            "body_faces": sorted(map(int, sizes), reverse=True)[:6]}, lab[F[:, 0]]


def soles(V, F, cell=0.25, max_cut=3.0, foot_mm=1.5):
    """How flat the model stands: floor contact (within 0.6 mm) vs the footprint (downward faces within 1.5 mm, the
    two bands measured on the army couple), and the plane cut height at which 80 % of the cut's footprint touches."""
    P = V[F]
    zc = P[:, :, 2].min(1)
    low = np.flatnonzero(zc < max_cut + foot_mm + 0.5)
    if not len(low):
        return {}
    Pl = P[low].astype(np.float64)
    n = np.cross(Pl[:, 1] - Pl[:, 0], Pl[:, 2] - Pl[:, 0])
    down = n[:, 2] < -0.5 * np.linalg.norm(n, axis=1)
    c = Pl.mean(1)
    x0, y0 = c[:, 0].min(), c[:, 1].min()
    ix, iy = ((c[:, 0] - x0) / cell).astype(int), ((c[:, 1] - y0) / cell).astype(int)
    shape = (ix.max() + 1, iy.max() + 1)

    def raster(sel):
        g = np.zeros(shape, bool)
        g[ix[sel], iy[sel]] = True
        return ndi.binary_closing(g, iterations=2)

    out, cut_for = {}, None
    for h in np.arange(0.0, max_cut + 1e-6, 0.1):             # after a cut at h everything below h is floor
        foot = raster(down & (c[:, 2] < h + foot_mm))
        foot_mm2 = float(foot.sum() * cell * cell)
        if foot_mm2 <= 0:
            continue
        share = float((raster(down & (c[:, 2] < h + SOLE_NEAR_MM)) & foot).sum() * cell * cell) / foot_mm2
        if "contact_share" not in out:
            out.update(footprint_mm2=round(foot_mm2, 1), contact_mm2=round(share * foot_mm2, 1),
                       contact_share=round(share, 3))
        if share >= SOLE_TARGET and cut_for is None:
            cut_for = round(float(h), 1)
            break
    if not out:
        return {}
    out["cut_mm_for_80pct"] = cut_for
    out["flat_enough"] = bool(out["contact_share"] >= SOLE_TARGET)
    return out


def texture_stats(C, F, area):
    """The texture as evidence: how much of the surface is shadow-dark or blown out."""
    fc = C[F].astype(np.float32).mean(1)
    lum = fc @ np.array([0.299, 0.587, 0.114], np.float32)
    w = area / area.sum()
    return {"dark_share": round(float(w[lum < 40].sum()), 3), "bright_share": round(float(w[lum > 235].sum()), 3),
            "mean_lum": round(float((lum * w).sum()), 1), "untextured": bool(np.ptp(lum) < 3)}


def geometry_cache(V, F, out_npz):
    """Adjacency (fa, fb), edge length, dihedral angle and the concave flag per interior edge."""
    from . import boundary as B
    t = B.Topo(V, F)
    th, concave = t.dihedral()
    np.savez(out_npz, fa=t.fa.astype(np.int32), fb=t.fb.astype(np.int32), elen=t.elen.astype(np.float32),
             theta=th.astype(np.float32), concave=concave, area=t.area.astype(np.float32))
    return {"edges": int(len(t.fa)), "file": str(out_npz), "mb": round(Path(out_npz).stat().st_size / 2 ** 20, 1)}


# ------------------------------------------------------------------ orthographic maps ---
_VS = """#version 330
uniform vec3 O; uniform vec3 EU; uniform vec3 EV; uniform vec3 EN; uniform vec3 half_;
in vec3 pos; in vec3 col; out vec3 vc; out vec3 vp; out float vh;
void main(){ vec3 q = pos - O; vh = dot(q, EN);
  gl_Position = vec4(dot(q, EU) / half_.x, dot(q, EV) / half_.y, -vh / half_.z, 1.0); vc = col; vp = pos; }"""
_FS = """#version 330
uniform int mode; uniform vec3 EN; uniform vec3 EU; uniform vec3 EV;
in vec3 vc; in vec3 vp; in float vh; out vec4 o;
void main(){
  if (mode == 2) { o = vec4(vh, float(gl_PrimitiveID + 1), 0.0, 1.0); return; }
  if (mode == 1) { vec3 n = normalize(cross(dFdx(vp), dFdy(vp))); if (dot(n, EN) < 0.0) n = -n;
    vec3 L = normalize(0.8 * EN - 0.35 * EU + 0.5 * EV);
    o = vec4(vec3(0.18 + 0.75 * max(dot(n, L), 0.0)), 1.0); return; }
  o = vec4(vc, 1.0); }"""


class Ortho:
    """Orthographic maps of an indexed mesh in ANY frame: texture colour, flat grey clay, height along the view
    normal and the face id.  Indexed buffers, so a 5 M-face GLB costs about 100 MB of GPU memory."""

    def __init__(self, V, F, C):
        import moderngl as gl
        self.gl = gl
        try:
            self.ctx = gl.create_standalone_context(backend="egl")
        except Exception:
            self.ctx = gl.create_standalone_context()
        self.prog = self.ctx.program(vertex_shader=_VS, fragment_shader=_FS)
        vb = np.zeros(len(V), dtype=[("p", "f4", 3), ("c", "f4", 3)])
        vb["p"] = V
        vb["c"] = np.asarray(C, np.float32) / 255.0
        self.vao = self.ctx.vertex_array(self.prog, [(self.ctx.buffer(vb.tobytes()), "3f 3f", "pos", "col")],
                                         index_buffer=self.ctx.buffer(np.ascontiguousarray(F, np.uint32).tobytes()),
                                         index_element_size=4)
        self.depth = float(np.linalg.norm(np.ptp(V, 0))) + 10.0

    def maps(self, origin, eu, ev, en, half_u, half_v, ppm, what=("tex",)):
        """-> dict of images, row 0 = top (+v), column 0 = left (-u).  'height' is mm along en (nan = empty),
        'ids' is the face id (-1 = empty)."""
        gl = self.gl
        W, H = max(int(round(2 * half_u * ppm)), 8), max(int(round(2 * half_v * ppm)), 8)
        for nm, val in (("O", origin), ("EU", eu), ("EV", ev), ("EN", en)):
            self.prog[nm].value = tuple(float(x) for x in val)
        self.prog["half_"].value = (float(half_u), float(half_v), self.depth)
        out = {}
        for k in what:
            mode = {"tex": 0, "clay": 1}.get(k, 2)
            if k in ("height", "ids") and "height" in out:
                continue
            self.prog["mode"].value = mode
            fb = self.ctx.framebuffer([self.ctx.texture((W, H), 4, dtype="f4" if mode == 2 else "f1")],
                                      self.ctx.depth_renderbuffer((W, H)))
            fb.use()
            self.ctx.enable(gl.DEPTH_TEST)
            self.ctx.disable(gl.CULL_FACE)
            if mode == 2:
                fb.clear(0.0, 0.0, 0.0, 0.0, depth=1.0)
                self.vao.render()
                a = np.frombuffer(fb.read(components=4, dtype="f4"), np.float32).reshape(H, W, 4)[::-1]
                ids = np.rint(a[..., 1]).astype(np.int64) - 1
                out["ids"] = ids
                out["height"] = np.where(ids >= 0, a[..., 0], np.nan)
            else:
                fb.clear(1.0, 1.0, 1.0, 1.0, depth=1.0)
                self.vao.render()
                out[k] = np.frombuffer(fb.read(components=3), np.uint8).reshape(H, W, 3)[::-1].copy()
            fb.release()
        return out


def world_view(o, lo, hi, az, ppm, what, box=None):
    """A side of the whole model (az 0 = front seen from -Y, 90 = the figure's left side), or an (x0,x1,z0,z1) box."""
    a = np.radians(az)
    eu = np.array([np.cos(a), np.sin(a), 0.0])
    en = np.array([np.sin(a), -np.cos(a), 0.0])
    ev = np.array([0.0, 0.0, 1.0])
    c = (lo + hi) / 2
    if box is None:
        hu = float(np.linalg.norm((hi - lo)[:2])) / 2 * 1.02
        hv = float(hi[2] - lo[2]) / 2 * 1.02
    else:
        x0, x1, z0, z1 = box
        c = np.array([(x0 + x1) / 2, c[1], (z0 + z1) / 2])
        hu, hv = (x1 - x0) / 2, (z1 - z0) / 2
    return o.maps(c, eu, ev, en, hu, hv, ppm, what), (c, eu, ev, en, hu, hv)


def px_to_world(px, py, h, frame, ppm):
    c, eu, ev, en, hu, hv = frame
    u = (np.asarray(px, float) + 0.5) / ppm - hu
    v = hv - (np.asarray(py, float) + 0.5) / ppm
    return c[None] + np.outer(u, eu) + np.outer(v, ev) + np.outer(np.asarray(h, float), en)


# ------------------------------------------------------------------ detectors ---
def _cascade(name):
    import cv2
    return cv2.CascadeClassifier(cv2.data.haarcascades + name + ".xml")


def detect_faces(img, min_px=48):
    """Face boxes (x, y, w, h) on an RGB image; overlapping hits merged, largest first."""
    import cv2
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    hits = []
    for nm in ("haarcascade_frontalface_alt2", "haarcascade_frontalface_default"):
        for r in _cascade(nm).detectMultiScale(g, 1.08, 4, minSize=(min_px, min_px)):
            hits.append(tuple(int(x) for x in r))
    hits.sort(key=lambda r: -r[2] * r[3])
    keep = []
    for r in hits:
        cx, cy = r[0] + r[2] / 2, r[1] + r[3] / 2
        if not any(k[0] < cx < k[0] + k[2] and k[1] < cy < k[1] + k[3] for k in keep):
            keep.append(r)
    big = keep[0][2] if keep else 0
    return [r for r in keep if r[2] > 0.35 * big]            # a button or a knee is not a second head


def detect_eyes(img):
    """The two eye centres (px) in a face crop, viewer's left first, or None."""
    import cv2
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    H, W = g.shape
    cand = []
    for nm in ("haarcascade_eye", "haarcascade_eye_tree_eyeglasses"):
        for (x, y, w, h) in _cascade(nm).detectMultiScale(g, 1.05, 4, minSize=(W // 9, W // 9), maxSize=(W // 2, W // 2)):
            cand.append((x + w / 2, y + h / 2, float(w)))
    cand = [c for c in cand if 0.15 * H < c[1] < 0.65 * H]
    best = None
    for i in range(len(cand)):
        for j in range(len(cand)):
            a, b = cand[i], cand[j]
            dx = b[0] - a[0]
            if dx < 0.2 * W or abs(b[1] - a[1]) > 0.35 * dx or not (0.6 < a[2] / b[2] < 1.67):
                continue
            score = abs((a[0] + b[0]) / 2 - W / 2) + abs(b[1] - a[1])       # centred in the face box and level
            if best is None or score < best[0]:
                best = (score, a, b)
    return None if best is None else (best[1][:2], best[2][:2])


# ------------------------------------------------------------------ sculpt tracing ---
def _fill(h):
    """Height map with holes filled by the nearest value (so filters do not see the background as a cliff)."""
    bad = ~np.isfinite(h)
    if not bad.any():
        return h
    idx = ndi.distance_transform_edt(bad, return_distances=False, return_indices=True)
    return h[tuple(idx)]


def valley_map(h, ppm, sigma_mm):
    """Strength of concave creases (lid margins, the lip line): positive Laplacian of the smoothed height."""
    return np.maximum(ndi.gaussian_laplace(_fill(h).astype(np.float64), sigma_mm * ppm) * (sigma_mm * ppm) ** 2, 0.0)


def trace_opening(h, tex, centre_px, d_px, ppm):
    """One eye opening on the sculpt, in face-frame pixels.

    The iris centre (darkest spot of the texture near the detected eye) only seeds the search.  The opening is the
    basin around it bounded by the strongest creases of the sculpt (the lid margins): a watershed on the crease map
    between a small seed on the eyeball and a ring outside the eye.  -> dict or None."""
    from skimage.segmentation import watershed
    H, W = h.shape
    yy, xx = np.mgrid[0:H, 0:W]
    lum = ndi.gaussian_filter(tex.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32), 0.04 * d_px)
    win = ((xx - centre_px[0]) ** 2 + ((yy - centre_px[1]) * 1.3) ** 2) < (0.22 * d_px) ** 2
    if not win.any():
        return None
    k = np.argmin(np.where(win, lum, 1e9))
    cy, cx = np.unravel_index(k, lum.shape)
    val = valley_map(h, ppm, 0.12) + 0.5 * valley_map(h, ppm, 0.25)
    seg, ring_scale = None, None
    for k in (1.0, 0.8, 0.65, 0.5):                           # a glasses rim or a brow inside the ring is a stronger
        e = ((xx - cx) / (0.46 * k * d_px)) ** 2 + ((yy - cy) / (0.30 * k * d_px)) ** 2   # crease than a lid:
        mk = np.zeros((H, W), np.int32)                       # shrink the ring until the basin stops short of it
        mk[e > 1.0] = 2
        mk[((xx - cx) ** 2 + (yy - cy) ** 2) < (0.035 * d_px) ** 2] = 1
        sg = watershed(val, mk) == 1
        sg = ndi.binary_fill_holes(ndi.binary_opening(sg, iterations=max(1, int(0.05 * ppm))))
        lb, n = ndi.label(sg)
        if not n or not lb[cy, cx]:
            continue
        sg = lb == lb[cy, cx]
        touch = bool((ndi.binary_dilation(sg, iterations=2) & (e > 0.97)).any())
        if seg is None or not touch:
            seg, ring_scale, touches = sg, k, touch
        if not touch:
            break
    if seg is None:
        return None
    ys, xs = np.nonzero(seg)
    col = np.abs(xs - cx) <= max(1, int(0.03 * ppm))
    i0, i1 = xs.argmin(), xs.argmax()
    cols = np.unique(xs)
    top = np.array([ys[xs == c].min() for c in cols])
    bot = np.array([ys[xs == c].max() for c in cols])
    return {"iris_px": (float(cx), float(cy)), "left_px": (float(xs[i0]), float(ys[xs == xs[i0]].mean())),
            "right_px": (float(xs[i1]), float(ys[xs == xs[i1]].mean())),
            "width_mm": float((xs.max() - xs.min() + 1) / ppm),
            "height_at_iris_mm": float((ys[col].max() - ys[col].min() + 1) / ppm) if col.any() else 0.0,
            "height_max_mm": float((bot - top + 1).max() / ppm), "area_mm2": float(seg.sum() / ppm ** 2),
            "touches_ring": touches, "ring_scale": ring_scale,
            "mask": seg, "cols": cols, "top": top, "bot": bot}


def trace_mouth(h, tex, d_px, ppm, org_px):
    """The mouth on the sculpt, in the window below the nose.

    line     the widest crease that is centred under the nose and does not run out of the window (a jaw line or a
             collar does); its ends are the mouth corners
    opening  only when the texture shows teeth: the basin around the teeth bounded by the lip creases (the same
             watershed as the eyes), so a teeth crescent can fill the opening up to the lip crease."""
    from skimage.filters import apply_hysteresis_threshold
    from skimage.segmentation import watershed
    H, W = h.shape
    ox, oy = org_px
    x0, x1 = int(max(ox - 0.95 * d_px, 0)), int(min(ox + 0.95 * d_px, W))
    y0, y1 = int(max(oy + 0.55 * d_px, 0)), int(min(oy + 1.55 * d_px, H))
    if x1 - x0 < 8 or y1 - y0 < 8:
        return None
    full = valley_map(h, ppm, 0.20)
    hs = ndi.gaussian_filter(_fill(h).astype(np.float64), (0.15 * ppm, 0.5 * ppm))     # smooth ALONG the mouth
    lvl = np.maximum(ndi.convolve1d(hs, [1.0, -2.0, 1.0], axis=0), 0.0)                  # creases that run level
    val = lvl[y0:y1, x0:x1]
    hi = np.percentile(val, 96)
    m = apply_hysteresis_threshold(val, 0.35 * hi, hi)
    lb, n = ndi.label(m, np.ones((3, 3)))
    best, bs = 0, 0.0
    for i, sl in enumerate(ndi.find_objects(lb), 1):
        wd, ht = sl[1].stop - sl[1].start, sl[0].stop - sl[0].start
        if sl[1].start <= 1 or sl[1].stop >= (x1 - x0) - 1 or sl[0].stop >= (y1 - y0) - 1 or ht > 0.5 * wd:
            continue                                         # runs out of the window (jaw, collar) or is not level
        cx = (sl[1].start + sl[1].stop) / 2 + x0
        cyc = (sl[0].start + sl[0].stop) / 2 + y0
        score = wd - 2.0 * abs(cx - ox) - 0.5 * abs(cyc - (oy + 1.0 * d_px))
        if wd > 0.3 * d_px and score > bs:
            best, bs = i, score
    out = {"teeth_seen": False, "teeth_mm2": 0.0}
    if best:
        ys, xs = np.nonzero(lb == best)
        iso = full[y0:y1, x0:x1][ys, xs]                      # trim the ends the along-mouth smoothing added
        cols_ = np.unique(xs)
        strength = np.array([iso[xs == c].max() for c in cols_])
        good = cols_[strength > 0.3 * np.median(strength)]
        if len(good) > 4:
            k = (xs >= good.min()) & (xs <= good.max())
            ys, xs = ys[k], xs[k]
        i0, i1 = xs.argmin(), xs.argmax()
        out.update(left_px=(float(xs[i0] + x0), float(ys[xs == xs[i0]].mean() + y0)),
                   right_px=(float(xs[i1] + x0), float(ys[xs == xs[i1]].mean() + y0)),
                   width_mm=float((xs.max() - xs.min() + 1) / ppm), line=(xs + x0, ys + y0), corners_from="crease")
    t = tex[y0:y1, x0:x1].astype(np.float32)
    white = (t.min(2) > 140) & ((t.max(2) - t.min(2)) < 50)
    if best:
        white &= ndi.binary_dilation(lb == best, iterations=int(0.25 * d_px))
    wl, wn = ndi.label(ndi.binary_opening(white, iterations=max(1, int(0.08 * ppm))))
    if wn:
        idx = range(1, wn + 1)
        sz = np.asarray(ndi.sum(np.ones_like(wl), wl, idx))
        com = np.asarray(ndi.center_of_mass(np.ones_like(wl), wl, idx))
        off = np.hypot(com[:, 1] + x0 - ox, com[:, 0] + y0 - (oy + 1.0 * d_px))
        pick = int(np.argmax(sz - (0.08 * d_px) * off))          # the big white piece under the nose
        blob = wl == (pick + 1)
        if off[pick] > 0.45 * d_px:
            blob[:] = False
        out["teeth_mm2"] = round(float(blob.sum() / ppm ** 2), 2)
        if out["teeth_mm2"] > 0.5:
            out["teeth_seen"] = True
            by, bx = np.nonzero(blob)
            cx, cy = bx.mean() + x0, by.mean() + y0
            yy, xx = np.mgrid[0:H, 0:W]
            ru = (0.5 * (xs.max() - xs.min()) if best else 0.5 * (bx.max() - bx.min())) + 0.12 * d_px
            e = ((xx - cx) / ru) ** 2 + ((yy - cy) / (0.42 * d_px)) ** 2
            mk = np.zeros((H, W), np.int32)
            mk[e > 1.0] = 2
            core = ndi.binary_erosion(blob, iterations=max(1, int(0.12 * ppm)))
            core = core if core.any() else blob
            mk[y0:y1, x0:x1][core] = 1
            seg = watershed(valley_map(h, ppm, 0.12) + 0.5 * full, mk) == 1
            seg = ndi.binary_fill_holes(ndi.binary_opening(seg, iterations=max(1, int(0.05 * ppm))))
            if seg.any():
                sy, sx = np.nonzero(seg)
                cols = np.unique(sx)
                top = np.array([sy[sx == c].min() for c in cols])
                bot = np.array([sy[sx == c].max() for c in cols])
                mid = np.abs(cols - cx) <= 0.1 * (cols.max() - cols.min() + 1)
                out.update(opening_mask=seg, cols=cols, top=top, bot=bot,
                           opening_width_mm=float((cols.max() - cols.min() + 1) / ppm),
                           opening_height_mm=float(np.median((bot - top + 1)[mid]) / ppm) if mid.any() else 0.0,
                           opening_area_mm2=float(seg.sum() / ppm ** 2),
                           opening_touches_ring=bool((ndi.binary_dilation(seg, iterations=2) & (e > 0.97)).any()))
                if not best:                                  # no clean lip crease (beard, moustache): the opening's ends
                    out.update(left_px=(float(cols.min()), float(sy[sx == cols.min()].mean())),
                               right_px=(float(cols.max()), float(sy[sx == cols.max()].mean())),
                               width_mm=out["opening_width_mm"], corners_from="teeth opening")
    return out if "left_px" in out else None


def trace_brow(h, eye, d_px, ppm, tex=None):
    """A brow on the sculpt: the raised ridge above one traced eye opening (white top-hat of the height map, the
    family 70th face_geo method), as a mask.  eye = the dict from trace_opening."""
    H, W = h.shape
    cx = (eye["cols"].min() + eye["cols"].max()) / 2
    top = float(eye["top"].min())
    x0, x1 = int(max(cx - 0.50 * d_px, 0)), int(min(cx + 0.50 * d_px, W))
    y1 = int(max(top - 0.03 * d_px, 1))
    y0 = int(max(top - 0.55 * d_px, 0))
    if x1 - x0 < 8 or y1 - y0 < 8:
        return None
    f = 4                                                     # the top-hat at quarter resolution is plenty
    hf = _fill(h)[::f, ::f].astype(np.float32)
    k = max(3, int(0.24 * d_px / f) | 1)
    yy, xx = np.mgrid[-(k // 2):k // 2 + 1, -(k // 2):k // 2 + 1]
    th = hf - ndi.grey_opening(hf, footprint=(yy ** 2 + xx ** 2) <= (k // 2) ** 2)
    th = np.kron(th, np.ones((f, f), np.float32))[:H, :W]
    win = np.zeros((H, W), bool)
    win[y0:y1, x0:x1] = True
    m = win & (th > max(0.12, 0.008 * d_px / ppm))
    if tex is not None:                                       # and the texture's darker-than-skin band (the approved
        lum = ndi.gaussian_filter(tex.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32), 0.25 * ppm)
        bot = int(min(eye["bot"].max() + 0.12 * d_px, H - 2))  # cap-bust recipe); skin = the cheek under the eye
        ref = lum[bot:int(min(bot + 0.12 * d_px, H)), x0:x1]
        if ref.size:
            m |= win & (lum < float(np.median(ref)) - 28.0)
    m = ndi.binary_opening(m, iterations=max(1, int(0.04 * ppm)))
    lb, n = ndi.label(m)
    if not n:
        return None
    best, bs = 0, 0.0
    for i, sl in enumerate(ndi.find_objects(lb), 1):
        wd, ht = sl[1].stop - sl[1].start, sl[0].stop - sl[0].start
        sc = wd - 0.5 * ht
        if wd > 0.2 * d_px and sc > bs:
            best, bs = i, sc
    if not best:
        return None
    m = ndi.binary_fill_holes(lb == best)
    ys, xs = np.nonzero(m)
    return {"mask": m, "width_mm": float((xs.max() - xs.min() + 1) / ppm), "area_mm2": float(m.sum() / ppm ** 2),
            "touches": bool(xs.min() <= x0 + 1 or xs.max() >= x1 - 2 or ys.min() <= y0 + 1)}


# ------------------------------------------------------------------ heads ---
def face_frame(pl, pr, n_hint):
    """Frame from the two eye centres (viewer's left, right) and a rough outward normal."""
    eu = pr - pl
    d = float(np.linalg.norm(eu))
    eu = eu / d
    en = n_hint - (n_hint @ eu) * eu
    en /= np.linalg.norm(en)
    ev = np.cross(en, eu)
    if ev[2] < 0:
        ev = -ev
    return (pl + pr) / 2, eu, ev, en, d


def measure_head(o, V, F, face_box_world, eyes_world, ppm=FACE_PPM):
    """One head: face frame, eye openings and mouth from the sculpt.  face_box_world = (x0, x1, z0, z1) of the
    detected face; eyes_world = (viewer-left eye centre, right eye centre) as 3D points on the surface."""
    pl, pr = (np.asarray(p, float) for p in eyes_world)
    x0, x1, z0, z1 = face_box_world
    mid = (pl + pr) / 2
    d0 = float(np.linalg.norm(pr - pl))
    c = V[F[::7]].mean(1)                                      # a sample of the surface around the face
    near = np.linalg.norm(c - (mid - [0, 0, 0.5 * d0])[None], axis=1) < 0.9 * d0
    P = c[near] - c[near].mean(0)
    n_hint = np.linalg.svd(P, full_matrices=False)[2][2] if near.sum() > 20 else np.array([0, -1.0, 0])
    if n_hint[1] > 0:
        n_hint = -n_hint
    org, eu, ev, en, d = face_frame(pl, pr, n_hint)
    hu, hv_up, hv_dn = 1.7 * d, 1.5 * d, 2.3 * d
    centre = org + ev * (hv_up - hv_dn) / 2
    hv = (hv_up + hv_dn) / 2
    m = o.maps(centre, eu, ev, en, hu, hv, ppm, ("tex", "clay", "height"))
    frame = (centre, eu, ev, en, hu, hv)
    H, W = m["height"].shape
    opx = (hu * ppm - 0.5, hv_up * ppm - 0.5)                  # the eye midpoint in pixels
    d_px = d * ppm
    out = {"origin": org.round(3).tolist(), "right": eu.round(4).tolist(), "up": ev.round(4).tolist(),
           "normal": en.round(4).tolist(), "interocular_mm": round(d, 2),
           "yaw_deg": round(float(np.degrees(np.arctan2(en[0], -en[1]))), 1),
           "pitch_deg": round(float(np.degrees(np.arcsin(np.clip(en[2], -1, 1)))), 1),
           "roll_deg": round(float(np.degrees(np.arctan2(eu[2], np.hypot(eu[0], eu[1])))), 1),
           "face_box": [round(float(x), 2) for x in face_box_world], "ppm": ppm}
    hfill = _fill(m["height"])
    draw = {}

    def w3(px):
        ix, iy = int(np.clip(round(px[0]), 0, W - 1)), int(np.clip(round(px[1]), 0, H - 1))
        return px_to_world([px[0]], [px[1]], [hfill[iy, ix]], frame, ppm)[0]

    def uv(px):
        return [round((px[0] - opx[0]) / ppm, 3), round((opx[1] - px[1]) / ppm, 3)]

    for side, sx in (("eye_l", -0.5), ("eye_r", 0.5)):
        tr = trace_opening(m["height"], m["tex"], (opx[0] + sx * d_px, opx[1]), d_px, ppm)
        if tr is None:
            out[side] = {"status": "not traced"}
            continue
        inner, outer = (tr["right_px"], tr["left_px"]) if sx < 0 else (tr["left_px"], tr["right_px"])
        step = max(1, len(tr["cols"]) // 24)
        outline = [uv((cx_, t_)) for cx_, t_ in zip(tr["cols"][::step], tr["top"][::step])] + \
                  [uv((cx_, b_)) for cx_, b_ in zip(tr["cols"][::-step], tr["bot"][::-step])]
        ok = (not tr["touches_ring"]) and 0.12 * d < tr["width_mm"] < 0.85 * d and tr["height_at_iris_mm"] > 0.2
        out[side] = {"status": "ok" if ok else "check", "iris_uv": uv(tr["iris_px"]), "inner_uv": uv(inner),
                     "outer_uv": uv(outer), "iris": w3(tr["iris_px"]).round(3).tolist(),
                     "inner": w3(inner).round(3).tolist(), "outer": w3(outer).round(3).tolist(),
                     "width_mm": round(tr["width_mm"], 2), "opening_mm": round(tr["height_at_iris_mm"], 2),
                     "opening_max_mm": round(tr["height_max_mm"], 2), "area_mm2": round(tr["area_mm2"], 2),
                     "outline_uv": outline}
        draw[side] = tr
        br = trace_brow(m["height"], tr, d_px, ppm, m["tex"])
        bk = "brow_l" if side == "eye_l" else "brow_r"
        if br is None:
            out[bk] = {"status": "not traced"}
        else:
            from .contact import fit_band
            by, bx = np.nonzero(br["mask"])
            band = fit_band((bx - opx[0]) / ppm, (opx[1] - by) / ppm, 0.5 / ppm)
            out[bk] = {"status": "check" if (br["touches"] or band is None) else "ok",
                       "width_mm": round(br["width_mm"], 2), "area_mm2": round(br["area_mm2"], 2), "band": band}
            draw[bk] = br
    el, er = out.get("eye_l", {}), out.get("eye_r", {})
    if "width_mm" in el and "width_mm" in er:                # in the FACE frame the two eyes of a person are alike
        dw = abs(el["width_mm"] - er["width_mm"]) / max(el["width_mm"], er["width_mm"])
        dh = abs(el["opening_mm"] - er["opening_mm"]) / max(el["opening_mm"], er["opening_mm"], 1e-6)
        out["eye_asymmetry"] = {"width": round(dw, 2), "opening": round(dh, 2)}
        if dw > 0.25 or dh > 0.30:
            el["status"] = er["status"] = "check"
            out["eye_asymmetry"]["note"] = ("the two traced openings differ by more than 25 % / 30 %: one trace is "
                                            "wrong (hair, a lash ridge, a closed lid) or the sculpt is; look at the sheet")
    mo = trace_mouth(m["height"], m["tex"], d_px, ppm, opx)
    if mo is None:
        out["mouth"] = {"status": "not traced"}
    else:
        out["mouth"] = {"status": "ok" if 0.35 * d < mo["width_mm"] < 1.6 * d else "check",
                        "left_uv": uv(mo["left_px"]), "right_uv": uv(mo["right_px"]),
                        "left": w3(mo["left_px"]).round(3).tolist(), "right": w3(mo["right_px"]).round(3).tolist(),
                        "width_mm": round(mo["width_mm"], 2), "teeth_seen": mo["teeth_seen"],
                        "teeth_mm2": mo["teeth_mm2"], "corners_from": mo["corners_from"]}
        if "opening_mask" in mo:
            step = max(1, len(mo["cols"]) // 24)
            out["mouth"].update(
                opening_width_mm=round(mo["opening_width_mm"], 2), opening_height_mm=round(mo["opening_height_mm"], 2),
                opening_area_mm2=round(mo["opening_area_mm2"], 2),
                opening_top_uv=[uv((c_, t_)) for c_, t_ in zip(mo["cols"][::step], mo["top"][::step])],
                opening_bottom_uv=[uv((c_, b_)) for c_, b_ in zip(mo["cols"][::step], mo["bot"][::step])])
            if mo["opening_touches_ring"]:
                out["mouth"]["status"] = "check"
        draw["mouth"] = mo
    return out, m, draw, opx


def head_sheet(m, draw, opx, ppm, title):
    """texture | grey sculpt | grey sculpt with what was measured, so a wrong landmark is seen in seconds."""
    from PIL import Image, ImageDraw
    over = m["clay"].copy()
    for side in ("eye_l", "eye_r", "brow_l", "brow_r"):
        if side in draw:
            edge = draw[side]["mask"] & ~ndi.binary_erosion(draw[side]["mask"], iterations=2)
            over[edge] = (255, 40, 40) if side.startswith("eye") else (30, 170, 60)
    if "mouth" in draw:
        if "line" in draw["mouth"]:
            xs, ys = draw["mouth"]["line"]
            over[ys, xs] = (40, 90, 255)
        if "opening_mask" in draw["mouth"]:
            mk = draw["mouth"]["opening_mask"]
            over[mk & ~ndi.binary_erosion(mk, iterations=2)] = (255, 40, 40)
    im = Image.fromarray(np.concatenate([m["tex"], m["clay"], over], 1))
    dr = ImageDraw.Draw(im)
    W = m["tex"].shape[1]
    for side in ("eye_l", "eye_r"):
        if side in draw:
            for key, colr in (("iris_px", (0, 200, 0)), ("left_px", (255, 200, 0)), ("right_px", (255, 200, 0))):
                x, y = draw[side][key]
                dr.ellipse([x + 2 * W - 5, y - 5, x + 2 * W + 5, y + 5], outline=colr, width=2)
    if "mouth" in draw:
        for key in ("left_px", "right_px"):
            x, y = draw["mouth"][key]
            dr.ellipse([x + 2 * W - 5, y - 5, x + 2 * W + 5, y + 5], outline=(255, 200, 0), width=2)
    step = int(ppm)                                           # 1 mm ticks along the top edge
    for x in range(0, W * 3, step):
        dr.line([(x, 0), (x, 6 if (x // step) % 5 else 14)], fill=(0, 0, 0))
    dr.text((8, 18), title, fill=(0, 0, 0))
    return im


# ------------------------------------------------------------------ the whole intake ---
def run(src, out_dir, height=150.0, cache=False, overrides=None, sheet=True, log=print, save_mesh=True):
    """-> the measurement dict (also written to out_dir/measure.json), mesh.npz (v, f, rgb) and the sheets."""
    from PIL import Image
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    overrides = overrides or {}
    V0, F0, C0, y_up = load_any(src)
    rep = {"source": str(src), "sha1": file_sha1(src), "height_mm": height, "faces_raw": int(len(F0)),
           "vertices_raw": int(len(V0))}
    turn = float(overrides.get("turn_deg", 0.0))
    for attempt in range(2):
        P, s = to_print_frame(V0, height, y_up, turn)
        V, F, C, degen = weld(P, F0, C0)
        o = Ortho(V, F, C)
        lo, hi = V.min(0).astype(float), V.max(0).astype(float)
        ppm_w = float(np.clip(1500.0 / (hi[2] - lo[2]), 4.0, 16.0))
        found = {}
        for az in (0, 90, 180, 270):
            img, fr = world_view(o, lo, hi, az, ppm_w, ("tex",))
            found[az] = (detect_faces(img["tex"]), fr, img["tex"])
        if "turn_deg" in overrides or attempt == 1:
            break
        score = {az: sum(r[2] * r[3] for r in found[az][0]) for az in found}
        best = max(score, key=score.get)
        if best == 0 or score[best] == 0 or score[0] >= 0.6 * score[best]:
            break
        turn = float(best)                                    # the faces are on another side: turn the model
        log(f"faces found on the {best} deg side, not the front: turning the model")
        del o
    del V0, F0, C0
    faces, fr0, tex0 = found[0]
    import meshops
    _, area = meshops.face_normals_areas(V.astype(np.float64), F)
    topo, body = topology(V, F)
    rep.update(faces=int(len(F)), vertices=int(len(V)), degenerate_dropped=degen, units_per_mm=round(1 / s, 6),
               turned_deg=turn, size_mm=[round(float(x), 2) for x in hi - lo], **topo,
               printable_as_is=bool(topo["open_edges"] == 0 and topo["nonmanifold_edges"] == 0),
               soles=soles(V, F), texture=texture_stats(C, F, area))
    if save_mesh:
        np.savez(out_dir / "mesh.npz", v=V, f=F, rgb=C)
    if cache:
        rep["cache"] = geometry_cache(V, F, out_dir / f"geom_{rep['sha1']}.npz")
    if sheet:
        strip = [found[az][2] for az in (0, 90, 180, 270)]
        Image.fromarray(np.concatenate(strip, 1)).save(out_dir / "sides-texture.png")
        clay, _ = world_view(o, lo, hi, 0, ppm_w, ("clay",))
        Image.fromarray(clay["clay"]).save(out_dir / "front-clay.png")
    # heads, left to right
    heads_in = []
    for (x, y, w, h) in sorted(faces, key=lambda r: r[0]):
        c3 = px_to_world([x, x + w], [y, y + h], [0, 0], fr0, ppm_w)
        heads_in.append([float(c3[0][0]), float(c3[1][0]), float(c3[1][2]), float(c3[0][2])])
    for hb in overrides.get("heads", []):                     # {"box": [x0, x1, z0, z1]} added by hand
        heads_in.append(list(map(float, hb["box"])))
    rep["people"], rep["heads"] = [], {}
    names = overrides.get("ids") or [f"person{i + 1}" for i in range(len(heads_in))]
    for i, box in enumerate(heads_in):
        pid = names[i] if i < len(names) else f"person{i + 1}"
        x0, x1, z0, z1 = box
        ppm_h = float(np.clip(700.0 / (x1 - x0), 8.0, 60.0))
        hm, frh = world_view(o, lo, hi, 0, ppm_h, ("tex", "height"), box=box)
        hfill = _fill(hm["height"])
        seed = px_to_world([hm["tex"].shape[1] / 2], [hm["tex"].shape[0] / 2],
                           [hfill[hm["tex"].shape[0] // 2, hm["tex"].shape[1] // 2]], frh, ppm_h)[0]
        rep["people"].append({"id": pid, "head_box": [round(v, 2) for v in box], "seed": seed.round(2).tolist()})
        ov = (overrides.get("eyes") or {}).get(pid)
        if ov:
            eyes_w = [np.asarray(ov[0], float), np.asarray(ov[1], float)]
            src_e = "override"
        else:
            ey = detect_eyes(hm["tex"])
            if ey is None:
                rep["heads"][pid] = {"status": "eyes not detected: give overrides.eyes." + pid +
                                               " = [[x,y,z],[x,y,z]] (viewer's left eye first)", "face_box": box}
                continue
            eyes_w = [px_to_world([e[0]], [e[1]], [hfill[int(e[1]), int(e[0])]], frh, ppm_h)[0] for e in ey]
            src_e = "haar"
        hd, m, draw, opx = measure_head(o, V, F, box, eyes_w)
        hd["eyes_from"] = src_e
        st = [hd[k].get("status") for k in ("eye_l", "eye_r", "mouth")]
        hd["status"] = "ok" if all(x == "ok" for x in st) else "check: " + ", ".join(
            f"{k} {x}" for k, x in zip(("eye_l", "eye_r", "mouth"), st) if x != "ok")
        rep["heads"][pid] = hd
        if sheet:
            head_sheet(m, draw, opx, hd["ppm"], f"{pid}: {hd['status']}  yaw {hd['yaw_deg']} roll {hd['roll_deg']}").save(
                out_dir / f"measure_{pid}.png")
    rep["measured"] = {"eyes": {pid: {"left_opening_mm": h["eye_l"].get("opening_mm"),
                                      "right_opening_mm": h["eye_r"].get("opening_mm")}
                                for pid, h in rep["heads"].items() if "eye_l" in h}}
    (out_dir / "measure.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    return rep
