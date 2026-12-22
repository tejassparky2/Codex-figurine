"""color_v8x shared harness: head crops, flat renders, art registration (MediaPipe landmarks + thin-plate warp),
per-feature IoU vs the art palette mask, islands, lash band width.  Labels = JOB.yaml order
0 skin 1 black 2 white 3 gold 4 green 5 red.  Heads: color_v8/work/heads.json (frames_v8.py), 3D landmarks
color_v8/work/landmarks_<who>.npy (478 MediaPipe points ray-cast on the mesh)."""
import sys, json, math, time
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

X = Path(__file__).resolve().parents[1]
J = X.parents[1]          # local copy in color_v8/xlib: the job folder is two up
ROOT = J.parents[1]
V8 = J / "color_v8"
for p in (ROOT, ROOT / "scripts", V8, ROOT / "projects/couple_gown_sherwani/color_r8"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

HEADS = json.load(open(V8 / "work/heads.json"))
ART = J / "approved/couple_photo_v8_front_4k.png"
SKIN, BLACK, WHITE, GOLD, GREEN, RED = range(6)
BOX = dict(u=(-15.5, 15.5), v=(-14.0, 23.5), n=(-26.0, 9.0))
PPM_FRONT = 44.0
HALF = 15.0

EYE_L = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
EYE_R = [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466]
BROW_L = [46, 53, 52, 65, 55, 70, 63, 105, 66, 107]
BROW_R = [276, 283, 282, 295, 285, 300, 293, 334, 296, 336]
LIPS = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185]
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149,
        150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
IRIS_L = [468, 469, 470, 471, 472]
IRIS_R = [473, 474, 475, 476, 477]


def frame(who):
    h = HEADS[who]
    return (np.array(h["origin"]), np.array(h["right"]), np.array(h["up"]), np.array(h["normal"]))


def landmarks3d(who):
    return np.load(V8 / f"work/landmarks_{who}.npy")


def head_coords(V, who):
    o, r, u, n = frame(who)
    q = V - o
    return np.stack([q @ r, q @ u, q @ n], 1)


def crop(src, who, out=None, box=BOX):
    """crop one head (faces whose centroid is in the head-frame box and on this person) -> dict v f l src."""
    z = np.load(src)
    V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.uint8)
    C = head_coords(V[F].mean(1), who)
    sel = ((C[:, 0] > box["u"][0]) & (C[:, 0] < box["u"][1]) & (C[:, 1] > box["v"][0]) & (C[:, 1] < box["v"][1])
           & (C[:, 2] > box["n"][0]) & (C[:, 2] < box["n"][1]))
    if "person" in z.files:
        P = z["person"]
        core = sel & (np.abs(C[:, 0]) < 4) & (np.abs(C[:, 1]) < 4) & (C[:, 2] > -4)
        pid = np.bincount(P[core].astype(np.int64) - P.min()).argmax() + P.min()
        sel &= P == pid
    fi = np.flatnonzero(sel)
    Fs = F[fi]
    uv, inv = np.unique(Fs, return_inverse=True)
    d = dict(v=V[uv], f=inv.reshape(-1, 3).astype(np.int64), l=L[fi].copy(), src=fi)
    if "protect" in z.files:
        d["protect"] = z["protect"][fi].astype(bool)
    else:
        d["protect"] = np.zeros(len(fi), bool)
    if out:
        np.savez(out, **d)
    return d


def load(path):
    z = np.load(path)
    d = {k: z[k] for k in z.files}
    d["v"] = d["v"].astype(np.float64); d["f"] = d["f"].astype(np.int64)
    return d


def save(path, d):
    np.savez(path, **d)


# ---------------------------------------------------------------- geometry helpers
def face_areas(V, F):
    return 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)


def face_normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20)


def vertex_normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    vn = np.zeros_like(V)
    for k in range(3):
        np.add.at(vn, F[:, k], n)
    return vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-20)


def face_adj(F, nv):
    from meshops import face_adjacency
    a, b, e = face_adjacency(F, nv)
    return a, b, e


def open_edge_faces(F, nv):
    from meshops import unique_edges
    edges, fe, cnt = unique_edges(F, nv)
    return (cnt[fe] != 2).any(1)


def islands(d, max_mm2=0.5, ignore_border=True):
    """connected same-label components with area < max_mm2 (crop-border pieces ignored)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    V, F, L = d["v"], d["f"], d["l"]
    a, b, _ = face_adj(F, len(V))
    same = L[a] == L[b]
    n = len(F)
    g = coo_matrix((np.ones(same.sum()), (a[same], b[same])), shape=(n, n))
    nc, comp = connected_components(g, directed=False)
    ar = face_areas(V, F)
    carea = np.bincount(comp, ar, nc)
    border = np.zeros(nc, bool)
    if ignore_border:
        border[np.unique(comp[open_edge_faces(F, len(V))])] = True
    clab = np.zeros(nc, np.int64); clab[comp] = L
    small = (carea < max_mm2) & ~border
    res = {"n": int(small.sum()), "mm2": round(float(carea[small].sum()), 4)}
    for k, nm in ((BLACK, "black"), (WHITE, "white"), (SKIN, "skin")):
        res[f"n_{nm}"] = int((small & (clab == k)).sum())
    return res


# ---------------------------------------------------------------- rendering
_LOOK = {}


def look(d):
    import rv
    return rv.Look(d["v"].astype(np.float32), d["f"].astype(np.int32), d["l"].astype(np.int16))


def target(who):
    o, r, u, n = frame(who)
    return o + u * 3.5


def head_yaw(who):
    return HEADS[who]["yaw_deg"]


def render(lk, who, yaw=0.0, elev=0.0, ppm=PPM_FRONT, half=HALF, mode="flat", ids=False, p=None):
    W = int(round(2 * half * ppm))
    p = target(who) if p is None else p
    if ids:
        im, cam = lk.ids(p, half, yaw, elev, W)
        return np.asarray(im), cam
    im, cam = lk.shot(p, half, yaw, elev, W, mode=mode)
    return im, cam


def label_image(lk, d, who, yaw=0.0, elev=0.0, ppm=PPM_FRONT, half=HALF, p=None):
    ids, cam = render(lk, who, yaw, elev, ppm, half, ids=True, p=p)
    ids = np.asarray(ids).astype(np.int64)
    lab = np.where(ids >= 0, d["l"][np.maximum(ids, 0)].astype(np.int64), -1)
    return lab, ids, cam


# ---------------------------------------------------------------- art registration
_ART = {}


def art_landmarks():
    if "lm" in _ART:
        return _ART["lm"]
    import mediapipe as mp
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision
    det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=mpt.BaseOptions(model_asset_path=str(ROOT / "tools/models/face_landmarker.task")), num_faces=1))
    art = Image.open(ART).convert("RGB")
    W0, H0 = art.size
    out = {}
    for who, (xa, xb) in (("groom", (0, W0 // 2)), ("bride", (W0 // 2, W0))):
        crop_ = art.crop((xa, 0, xb, H0 // 3))
        r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(crop_))))
        assert r.face_landmarks, f"art {who}: no face"
        P = np.array([[p.x * crop_.width + xa, p.y * crop_.height] for p in r.face_landmarks[0]])
        out[who] = P
    _ART["lm"] = out; _ART["img"] = np.asarray(art)
    return out


def art_lab_classes(rgb):
    """art pixels -> class image: 0 skin, 1 dark (hair/brow/lash/iris), 2 white (eye white), 5 lip-red, -1 bg."""
    import cv2
    lab = cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
    Lc = lab[..., 0] * 100 / 255; a = lab[..., 1] - 128; b = lab[..., 2] - 128
    ch = np.hypot(a, b)
    cls = np.zeros(rgb.shape[:2], np.int16)
    cls[(Lc < ART_DARK)] = BLACK
    cls[(Lc > ART_WHITE) & (ch < ART_WCH)] = WHITE
    cls[(a > ART_RED_A) & (Lc < 70) & (Lc >= ART_DARK)] = RED
    return cls


ART_DARK = 36.0
ART_WHITE = 72.0
ART_WCH = 14.0
ART_RED_A = 28.0


def art_warp(who, cam, W, Hh):
    """art RGB resampled into this render's pixel grid via a thin-plate warp fitted on the 478 landmarks
    (render px = projection of the 3D landmarks, art px = MediaPipe on the art).  returns rgb (H,W,3), render landmarks"""
    import cv2
    from scipy.interpolate import RBFInterpolator
    A = art_landmarks()[who]
    L3 = landmarks3d(who)
    ok = np.isfinite(L3).all(1)
    R = np.full((len(L3), 2), np.nan)
    R[ok] = cam.project(L3[ok])[:, :2]
    tps = RBFInterpolator(R[ok], A[ok], kernel="thin_plate_spline", smoothing=2.0)
    st = 4
    gy, gx = np.mgrid[0:Hh:st, 0:W:st]
    m = tps(np.stack([gx.ravel(), gy.ravel()], 1).astype(np.float64)).reshape(gy.shape + (2,)).astype(np.float32)
    mx = cv2.resize(m[..., 0], (W, Hh), interpolation=cv2.INTER_LINEAR)
    my = cv2.resize(m[..., 1], (W, Hh), interpolation=cv2.INTER_LINEAR)
    rgb = cv2.remap(_ART["img"], mx, my, cv2.INTER_LINEAR, borderValue=(255, 255, 255))
    return rgb, R


def poly_mask(P, shape, dil_px=0):
    import cv2
    m = np.zeros(shape, np.uint8)
    P = P[np.isfinite(P).all(1)]
    cv2.fillPoly(m, [np.round(P).astype(np.int32)], 1)
    if dil_px > 0:
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * dil_px + 1, 2 * dil_px + 1))
        m = cv2.dilate(m, k)
    elif dil_px < 0:
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (-2 * dil_px + 1, -2 * dil_px + 1))
        m = cv2.erode(m, k)
    return m.astype(bool)


def hull_mask(P, shape, dil_px=0):
    import cv2
    P = P[np.isfinite(P).all(1)]
    h = cv2.convexHull(np.round(P).astype(np.int32))[:, 0]
    return poly_mask(h.astype(float), shape, dil_px)


def feature_rois(R, shape, ppm):
    """render-space ROIs from the projected landmarks R (478,2)."""
    rois = {}
    eye = {}
    for nm, ids, iris in (("L", EYE_L, IRIS_L), ("R", EYE_R, IRIS_R)):
        poly = poly_mask(R[ids], shape)
        roi = poly_mask(R[ids], shape, int(0.85 * ppm))
        c = R[iris[0]]; rad = np.nanmean(np.linalg.norm(R[iris[1:]] - c, axis=1))
        yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
        disc = (xx - c[0]) ** 2 + (yy - c[1]) ** 2 <= (rad * 1.15) ** 2
        eye[nm] = dict(poly=poly, roi=roi, disc=disc & roi)
    eyes_roi = eye["L"]["roi"] | eye["R"]["roi"]
    brow = (hull_mask(R[BROW_L], shape, int(1.1 * ppm)) | hull_mask(R[BROW_R], shape, int(1.1 * ppm))) & ~eyes_roi
    oval_out = poly_mask(R[OVAL], shape, int(3.0 * ppm))
    oval_in = poly_mask(R[OVAL], shape, -int(1.2 * ppm))
    eyeline = np.nanmean(R[[33, 263], 1])
    yy = np.mgrid[0:shape[0], 0:shape[1]][0]
    above = yy < eyeline + 0.5 * ppm
    hair = oval_out & ~oval_in & above & ~brow & ~eyes_roi
    lips = poly_mask(R[LIPS], shape, int(0.4 * ppm))
    return dict(eye=eye, eyes_roi=eyes_roi, brow=brow, hair=hair, lips=lips)


def feature_sets(cls, rois):
    """class image (render labels or art classes) -> dict feature -> bool mask"""
    out = {}
    dark = cls == BLACK; white = cls == WHITE
    out["brows"] = dark & rois["brow"]
    ew = np.zeros_like(dark); ir = np.zeros_like(dark); la = np.zeros_like(dark)
    for e in rois["eye"].values():
        ew |= white & e["roi"]
        ir |= dark & e["disc"] & e["poly"]
        la |= dark & e["roi"] & ~(e["disc"] & e["poly"])
    out["eye_white"] = ew; out["iris"] = ir; out["lash"] = la
    out["lips"] = (cls == RED) & rois["lips"]
    out["hair"] = dark & rois["hair"]
    return out


def iou(a, b):
    u = (a | b).sum()
    return float((a & b).sum() / u) if u else float("nan")


# ---------------------------------------------------------------- lash band width (face-frame camera)
def lash_width(lk, d, who, ppm=80.0):
    """face-frame front render; per eye, per column between the corners (inner/outer 12 % trimmed): black run
    directly above the top-most white pixel.  columns with no white (iris) are skipped."""
    o, r, u, n = frame(who)
    yaw = head_yaw(who)
    res = {}
    h = HEADS[who]
    for nm in ("eye_l", "eye_r"):
        e = h[nm]
        c = (np.array(e["inner"]) + np.array(e["outer"])) / 2
        half = 3.2
        lab, ids, cam = label_image(lk, d, who, yaw=yaw, elev=-HEADS[who]["pitch_deg"], ppm=ppm, half=half,
                                    p=c + u * 0.4)
        if "glasses" in d and d["glasses"].any():
            lab = np.where((ids >= 0) & d["glasses"][np.maximum(ids, 0)], -2, lab)
        pi = cam.project(np.array([e["inner"], e["outer"]]))[:, :2]
        x0, x1 = sorted([pi[0, 0], pi[1, 0]])
        wpx = x1 - x0
        xs = np.arange(int(x0 + 0.12 * wpx), int(x1 - 0.12 * wpx))
        widths = []; gaps = 0; skipped = 0
        cy = int(np.mean(pi[:, 1]))
        ic = cam.project(np.array([e["iris"]]))[0, :2]
        irpx = 1.0 * ppm                                  # iris radius ~0.98 mm (face_trace ft_report)
        for x in xs:
            if abs(x - ic[0]) < irpx:
                skipped += 1; continue
            col = lab[:, x]
            wh = np.flatnonzero(col[max(cy - int(1.6 * ppm), 0):cy + int(1.0 * ppm)] == WHITE)
            if len(wh) == 0:
                skipped += 1; continue
            y = wh[0] + max(cy - int(1.6 * ppm), 0) - 1
            k = 0
            while y - k >= 0 and col[y - k] == BLACK:
                k += 1
            widths.append(k / ppm)
            if k / ppm < 0.12:
                gaps += 1
        w = np.array(widths) if widths else np.array([np.nan])
        g = (w < 0.12).astype(int); run = 0; best = 0
        for v in g:
            run = run + 1 if v else 0; best = max(best, run)
        res[nm] = dict(min=round(float(np.nanmin(w)), 3), p05=round(float(np.nanpercentile(w, 5)), 3),
                       median=round(float(np.nanmedian(w)), 3), mean=round(float(np.nanmean(w)), 3),
                       p95=round(float(np.nanpercentile(w, 95)), 3), max=round(float(np.nanmax(w)), 3),
                       std_over_mean=round(float(np.nanstd(w) / max(np.nanmean(w), 1e-6)), 3),
                       cols=len(widths), gap_cols=gaps, iris_cols=skipped, gap_mm=round(gaps / ppm, 3),
                       worst_gap_run_mm=round(best / ppm, 3))
    return res


# ---------------------------------------------------------------- palette for drawing
HEXPV = ["#DEA485", "#141416", "#F4F4F4", "#FFCC33", "#00B51B", "#BB1D11", "#B9B9B9", "#2050E0", "#E020E0",
         "#20D0D0", "#FF8C00"]
PAL = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in HEXPV], np.uint8)


def cls_to_rgb(cls):
    out = np.full(cls.shape + (3,), 255, np.uint8)
    ok = cls >= 0
    out[ok] = PAL[np.clip(cls[ok], 0, len(PAL) - 1)]
    return out


def tag(img, t, color=(200, 0, 0)):
    img = img.copy(); dr = ImageDraw.Draw(img)
    dr.rectangle((0, 0, 10 + 7 * len(t), 18), fill=(255, 255, 255)); dr.text((4, 4), t, fill=color)
    return img


def log_to(path):
    def f(*a):
        s = " ".join(str(x) for x in a)
        print(s, flush=True)
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(s + "\n")
    return f


# ================================================================ shared toolkit for the methods (added 04:35)
PYLIB = Path(__file__).resolve().parent / "pylib"
if str(PYLIB) not in sys.path:
    sys.path.append(str(PYLIB))


def iris_centres(who):
    h = HEADS[who]
    return np.array(h["eye_l"]["iris"]), np.array(h["eye_r"]["iris"])


def fixed_mask(d, who):
    """faces no method may change: gold/green/red, and the groom's glasses (protect & black & > 2.3 mm from both irises)."""
    V, F, L = d["v"], d["f"], d["l"]
    cen = V[F].mean(1)
    fx = ~np.isin(L, [SKIN, BLACK, WHITE])
    if who == "groom":
        il, ir = iris_centres(who)
        far = (np.linalg.norm(cen - il, axis=1) > 2.3) & (np.linalg.norm(cen - ir, axis=1) > 2.3)
        g = d["protect"] & (L == BLACK) & far
        # grow the glasses to whole connected black protect components
        fx |= g
        d["glasses"] = g
    else:
        d["glasses"] = np.zeros(len(F), bool)
    return fx


def eye_zone(d, who, r=2.6):
    cen = d["v"][d["f"]].mean(1)
    il, ir = iris_centres(who)
    return (np.linalg.norm(cen - il, axis=1) < r) | (np.linalg.norm(cen - ir, axis=1) < r)


def view_weights(d, who, cam, ids, ppm):
    """per-pixel weight = visible (eroded 2 px at depth jumps) x ramp(n.v)^2 (0 below cos 0.25, 1 above 0.70)
    x registration confidence (1 inside the landmark hull + 1 mm, 0 at 4 mm outside)."""
    import cv2
    V, F = d["v"], d["f"]
    ok = ids >= 0
    fid = np.maximum(ids, 0)
    fn = face_normals(V, F)
    vd = np.asarray(cam.f, float)
    cosv = np.clip(-(fn @ vd), 0, 1)
    c = cosv[fid]
    t = np.clip((c - 0.25) / (0.70 - 0.25), 0, 1); ramp = t * t * (3 - 2 * t)
    cen = V[F].mean(1)
    dep = np.where(ok, (cen[fid] - np.asarray(cam.eye)) @ vd, np.nan)
    gy, gx = np.gradient(np.nan_to_num(dep, nan=1e6))
    jump = (np.hypot(gx, gy) > 0.2) | ~ok
    jump = cv2.dilate(jump.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    R = cam_landmarks(who, cam)
    hull = hull_mask(R, ids.shape, int(1.0 * ppm))
    dist = ndi.distance_transform_edt(~hull) / ppm
    reg = np.clip(1 - dist / 3.0, 0, 1)
    w = ok & ~jump
    return np.where(w, ramp ** 2 * reg, 0.0), cosv


def cam_landmarks(who, cam):
    L3 = landmarks3d(who)
    ok = np.isfinite(L3).all(1)
    R = np.full((len(L3), 2), np.nan)
    R[ok] = cam.project(L3[ok])[:, :2]
    return R


def art_classes_render(who, cam, W, Hh, ppm):
    """art warped into the render + classes, hair highlights closed (dark mask closing 0.25 mm + holes < 0.6 mm2)."""
    rgb, R = art_warp(who, cam, W, Hh)
    cls = art_lab_classes(rgb)
    import cv2
    dark = (cls == BLACK).astype(np.uint8)
    rad = max(int(0.25 * ppm), 1)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * rad + 1, 2 * rad + 1))
    dc = cv2.morphologyEx(dark, cv2.MORPH_CLOSE, k).astype(bool)
    rois = feature_rois(R, cls.shape, ppm)
    # brows: the art draws thin brown brows (bride L 38-50 vs skin 75): per-head Otsu on L inside the brow ROI
    Lc = cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2LAB)[..., 0].astype(np.float32) * 100 / 255
    v = Lc[rois["brow"]]
    # Otsu only when the brow ROI has no near-black pixels (brown brows: bride p10 L 49); the groom's brows are drawn
    # black (p10 L 6, ROI shared with the glasses frame) and keep the plain dark threshold
    if v.size > 100 and np.percentile(v, 10) > 20:
        t, _ = cv2.threshold(np.clip(v * 2.55, 0, 255).astype(np.uint8).reshape(-1, 1), 0, 255,
                             cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        t = float(np.clip(t / 2.55, 36, 60))
        cls[rois["brow"] & (Lc < t)] = BLACK
        cls[rois["brow"] & (Lc >= t) & (cls == BLACK)] = SKIN
        _ART["brow_thr_" + who] = t
    # eye whites: the art sclera is cream / pink (L 63-87, chroma up to 36): inside each eye contour (landmarks), light
    # pixels above a per-eye Otsu split (clamped 55-75) are WHITE, dark ones BLACK (iris + lash line)
    for e in rois["eye"].values():
        pm = e["poly"]
        v = Lc[pm]
        if v.size > 50:
            t, _ = cv2.threshold(np.clip(v * 2.55, 0, 255).astype(np.uint8).reshape(-1, 1), 0, 255,
                                 cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            t = float(np.clip(t / 2.55, 55, 75))
            cls[pm & (Lc >= t)] = WHITE
            cls[pm & (Lc < t) & (Lc < 45)] = BLACK
    # closing only in the hair band (never across eyes / brows / lips)
    hairz = rois["hair"] | (~poly_mask(R[OVAL], cls.shape, int(0.0 * ppm)))
    hairz &= ~rois["eyes_roi"] & ~rois["brow"]
    lab_, n = ndi.label(~dc)
    sizes = ndi.sum(np.ones_like(lab_), lab_, np.arange(1, n + 1))
    small = np.zeros(n + 1, bool); small[1:] = sizes < 0.6 * ppm * ppm
    filled = dc | small[lab_]
    cls2 = cls.copy()
    cls2[hairz & filled & (cls2 != BLACK)] = BLACK
    return cls2, rgb, R, rois


def face_votes(d, who, ppm=PPM_FRONT, yaw=0.0):
    """per-face weighted votes of the warped art (front view): P (nf,3) over skin/black/white, conf (nf,), npx."""
    lk = look(d)
    lab, ids, cam = label_image(lk, d, who, yaw=yaw, ppm=ppm)
    H_, W_ = ids.shape
    cls, rgb, R, rois = art_classes_render(who, cam, W_, H_, ppm)
    w, cosv = view_weights(d, who, cam, ids, ppm)
    nf = len(d["f"])
    ok = ids >= 0
    fid = ids[ok]; ww = w[ok]; cc = cls[ok]
    P = np.zeros((nf, 3))
    for k, kk in ((0, SKIN), (1, BLACK), (2, WHITE)):
        m = cc == kk
        P[:, k] = np.bincount(fid[m], ww[m], nf)
    m = cc == RED                       # lips are skin in this job
    P[:, 0] += np.bincount(fid[m], ww[m], nf)
    npx = np.bincount(fid, minlength=nf).astype(float)
    wsum = P.sum(1)
    conf = np.where(npx > 0, wsum / np.maximum(npx, 1), 0.0)
    return dict(P=P, wsum=wsum, conf=conf, npx=npx, cam=cam, ids=ids, cls=cls, R=R, rois=rois, w=w)


# ---------------------------------------------------------------- curvature (valley strength)
def cotan_laplacian(V, F):
    from scipy.sparse import coo_matrix
    i0, i1, i2 = F[:, 0], F[:, 1], F[:, 2]
    def cot(a, b, c):
        u = V[b] - V[a]; v = V[c] - V[a]
        return (u * v).sum(1) / np.maximum(np.linalg.norm(np.cross(u, v), axis=1), 1e-12)
    c0 = cot(i0, i1, i2); c1 = cot(i1, i2, i0); c2 = cot(i2, i0, i1)
    I = np.r_[i1, i2, i2, i0, i0, i1]; Jn = np.r_[i2, i1, i0, i2, i1, i0]
    W = 0.5 * np.r_[c0, c0, c1, c1, c2, c2]
    n = len(V)
    Wm = coo_matrix((W, (I, Jn)), shape=(n, n)).tocsr()
    Lm = Wm - coo_matrix((np.asarray(Wm.sum(1)).ravel(), (np.arange(n), np.arange(n))), shape=(n, n))
    return Lm.tocsr()


def smooth_field(F, nv, x, iters=4):
    from scipy.sparse import coo_matrix
    e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]
    A = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(nv, nv)).tocsr()
    deg = np.asarray(A.sum(1)).ravel()
    for _ in range(iters):
        dd = np.maximum(deg, 1)
        x = 0.5 * x + 0.5 * (A @ x) / (dd[:, None] if x.ndim == 2 else dd)
    return x


def valley_strength(d, smooth_iters=6, pos_iters=8):
    """signed mean curvature on a Laplacian-smoothed copy (scale ~0.15-0.3 mm); valley = concave (H < 0 w.r.t.
    outward normals) -> returns per-vertex valley (>= 0, mm^-1) and ridge (>= 0)."""
    V, F = d["v"].copy(), d["f"]
    Vs = V.copy()
    for _ in range(pos_iters):
        Vs = smooth_field(F, len(V), Vs, 1)
    Lm = cotan_laplacian(Vs, F)
    from scipy.sparse import diags
    ar = face_areas(Vs, F)
    va = np.bincount(F.ravel(), np.repeat(ar / 3, 3), len(V))
    Hn = -(Lm @ Vs) / np.maximum(va, 1e-12)[:, None] / 2       # mean curvature normal
    vn = vertex_normals(Vs, F)
    Hs = (Hn * vn).sum(1)                                        # + convex (normals outward), - concave
    Hs = smooth_field(F, len(V), Hs, smooth_iters)
    Hs = np.clip(Hs, -20, 20)
    return np.maximum(-Hs, 0), np.maximum(Hs, 0), Hs


# ---------------------------------------------------------------- geodesics (potpourri3d heat method, robust)
_HEAT = {}


def heat(d, key=None):
    import potpourri3d as pp
    k = key or id(d["v"])
    if k not in _HEAT:
        _HEAT.clear()
        _HEAT[k] = pp.MeshHeatMethodDistanceSolver(d["v"], d["f"], t_coef=1.0, use_robust=True)
    return _HEAT[k]


def region_vertices(F, nv, faces_mask):
    vm = np.zeros(nv, bool); vm[F[faces_mask].ravel()] = True
    return vm


def boundary_vertices(F, nv, faces_mask):
    a = region_vertices(F, nv, faces_mask); b = region_vertices(F, nv, ~faces_mask)
    return np.flatnonzero(a & b)


def signed_dist(d, faces_mask, solver=None):
    """signed geodesic distance to the boundary of a face region, + inside (vertex field)."""
    F = d["f"]; nv = len(d["v"])
    src = boundary_vertices(F, nv, faces_mask)
    if len(src) == 0:
        return np.full(nv, -1e3 if not faces_mask.any() else 1e3)
    s = solver or heat(d)
    D = s.compute_distance_multisource(src)
    inside = region_vertices(F, nv, faces_mask) & ~region_vertices(F, nv, ~faces_mask)
    return np.where(inside, D, -D)


# ---------------------------------------------------------------- contour split (conforming, watertight)
def split_only(d, s):
    """conforming cut along s = 0 without relabelling; returns d2, per-face mean field (nan where undefined)."""
    import cut, warnings
    V, F, L = d["v"], d["f"], d["l"]
    arrs = [L, d["protect"], d.get("glasses", np.zeros(len(F), bool)).astype(np.uint8), d["src"]]
    V2, F2, out, ncut = cut.split(V, F, s, arrs)
    L2, prot2, gl2, src2 = out
    s2 = np.full(len(V2), np.nan); s2[:len(V)] = s; s2[len(V):] = 0.0
    sv = s2[F2]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        ms = np.nanmean(sv, 1)
    d2 = dict(d); d2.update(v=V2, f=F2.astype(np.int64), l=L2.copy(), protect=prot2.astype(bool),
                            glasses=gl2.astype(bool), src=src2)
    return d2, ms, s2, int(ncut)


def split_by_field(d, s, a_label, b_label, may):
    """cut along s = 0 (vertex field, nan = not cut); faces in `may` take a_label where mean s > 0, b_label where < 0."""
    import cut
    import warnings
    V, F, L = d["v"], d["f"], d["l"]
    arrs = [L, d["protect"], may.astype(np.uint8), d.get("glasses", np.zeros(len(F), bool)).astype(np.uint8),
            d["src"]]
    V2, F2, out, ncut = cut.split(V, F, s, arrs)
    L2, prot2, may2, gl2, src2 = out
    may2 = may2.astype(bool)
    s2 = np.full(len(V2), np.nan); s2[:len(V)] = s; s2[len(V):] = 0.0
    sv = s2[F2]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        ms = np.nanmean(np.where(np.isfinite(sv), sv, np.nan), 1)
    fin = np.isfinite(ms) & may2
    L2 = L2.copy()
    L2[fin & (ms > 0)] = a_label; L2[fin & (ms < 0)] = b_label
    d2 = dict(d); d2.update(v=V2, f=F2.astype(np.int64), l=L2, protect=prot2.astype(bool), glasses=gl2.astype(bool),
                            src=src2)
    return d2, int(ncut)


def prune_islands(d, labels=(SKIN, BLACK, WHITE), max_mm2=0.5, keep=None):
    """components < max_mm2 of the given labels -> the neighbour label with the longest shared border."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    V, F, L = d["v"], d["f"], d["l"].copy()
    a, b, e = face_adj(F, len(V))
    elen = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)
    border = open_edge_faces(F, len(V))
    total = 0
    for _ in range(3):
        same = L[a] == L[b]
        n = len(F)
        g = coo_matrix((np.ones(same.sum()), (a[same], b[same])), shape=(n, n))
        nc, comp = connected_components(g, directed=False)
        ar = face_areas(V, F)
        carea = np.bincount(comp, ar, nc)
        cb = np.zeros(nc, bool); cb[np.unique(comp[border])] = True
        if keep is not None:
            cb[np.unique(comp[keep])] = True
        clab = np.zeros(nc, np.int64); clab[comp] = L
        small = (carea < max_mm2) & ~cb & np.isin(clab, labels)
        if not small.any():
            break
        diff = ~same
        ca, cbb = comp[a[diff]], comp[b[diff]]
        la, lb = L[a[diff]], L[b[diff]]
        ln = elen[diff]
        # for each small comp, sum border length per neighbour label
        rows = np.r_[ca, cbb]; nl = np.r_[lb, la]; lw = np.r_[ln, ln]
        m = small[rows]
        best = {}
        key = rows[m] * 16 + nl[m]
        uk, inv = np.unique(key, return_inverse=True)
        s = np.bincount(inv, lw[m])
        cc = uk // 16; ll = uk % 16
        order = np.lexsort((-s, cc))
        first = np.r_[True, cc[order][1:] != cc[order][:-1]]
        tgt = np.full(nc, -1); tgt[cc[order][first]] = ll[order][first]
        ch = small[comp] & (tgt[comp] >= 0)
        L[ch] = tgt[comp][ch]; total += int(ch.sum())
    d2 = dict(d); d2["l"] = L
    return d2, total


# ---------------------------------------------------------------- lash band: one-sided geodesic offset from the opening
def eye_opening(d, who, r_zone=2.6):
    """eye opening = faces on the fitted eyeball sphere (sclera = white faces of the zone, LSQ sphere), within the zone
    and in front (n.normal > 0); a face is on the ball when its centroid is within 0.06 mm of the sphere."""
    V, F, L = d["v"], d["f"], d["l"]
    cen = V[F].mean(1)
    o, r, u, n = frame(who)
    out = np.zeros(len(F), bool); info = {}
    for nm, c0 in zip(("eye_l", "eye_r"), iris_centres(who)):
        z = np.linalg.norm(cen - c0, axis=1) < r_zone
        wf = z & (L == WHITE)
        P = np.unique(F[wf].ravel()); P = V[P]
        A = np.c_[2 * P, np.ones(len(P))]; bb = (P ** 2).sum(1)
        sol, *_ = np.linalg.lstsq(A, bb, rcond=None)
        c = sol[:3]; R = math.sqrt(max(sol[3] + c @ c, 1e-6))
        dist = np.abs(np.linalg.norm(cen - c, axis=1) - R)
        on = z & (dist < 0.06) & (((cen - c) @ n) > 0)
        # keep the component containing the white
        on |= wf
        out |= on
        info[nm] = dict(sphere_r=round(R, 3), white_faces=int(wf.sum()), open_faces=int(on.sum()))
    return out, info


def lash_band(d, who, width=0.425, may_extra=None):
    """lash = skin side of the locked opening, geodesic 0..width, upper lid only (above the corner line);
    other black in the eye zone outside opening+band -> skin; iris clipped to the opening (black inside the opening kept)."""
    import potpourri3d as pp
    V, F, L = d["v"], d["f"], d["l"]
    fx = fixed_mask(d, who)
    cen = V[F].mean(1)
    zone = eye_zone(d, who, 2.9)
    op, info = eye_opening(d, who)
    o, r, u, n = frame(who)
    h = HEADS[who]
    # sub-mesh for the heat solve
    sub = np.flatnonzero(zone)
    uv_, inv = np.unique(F[sub], return_inverse=True)
    Fs = inv.reshape(-1, 3); Vs = V[uv_]
    opm = op[sub]
    src = boundary_vertices(Fs, len(Vs), opm)
    sm = np.zeros(len(Vs), bool); sm[src] = True
    Dsub = gdist(Vs, Fs, sm, limit=2.0)
    inside = region_vertices(Fs, len(Vs), opm) & ~region_vertices(Fs, len(Vs), ~opm)
    Dsub[inside] = -Dsub[inside]
    D = np.full(len(V), np.nan); D[uv_] = Dsub
    # upper side: above the line through both corners of the nearer eye (in the head frame)
    upper = np.zeros(len(F), bool)
    for nm in ("eye_l", "eye_r"):
        e = h[nm]
        pi, po = np.array(e["inner"]), np.array(e["outer"])
        a = head_coords(np.array([pi, po]), who)
        cc = head_coords(cen, who)
        t = np.clip((cc[:, 0] - a[0, 0]) / (a[1, 0] - a[0, 0] + 1e-9), -0.2, 1.2)
        vline = a[0, 1] + t * (a[1, 1] - a[0, 1])
        inside_x = (t > -0.08) & (t < 1.08)
        upper |= (np.linalg.norm(cen - np.array(e["iris"]), axis=1) < 2.9) & (cc[:, 1] > vline - 0.05) & inside_x
    may = zone & ~fx & ~op & (L != WHITE) | (zone & ~fx & ~op & (L == WHITE))
    if may_extra is not None:
        may &= may_extra
    Df = np.nanmean(D[F], 1)
    may &= np.isfinite(Df) & (Df < width + 0.55)          # only the old lid ring, never the brows
    # labels before the cut: band faces black, other may faces in the zone that were black -> skin
    Df = np.nanmean(D[F], 1)
    L2 = L.copy()
    band = may & upper & (Df <= width) & (Df > -1e-6)
    L2[may & (L == BLACK) & ~band] = SKIN
    L2[may & (L == WHITE)] = SKIN
    L2[band] = BLACK
    d1 = dict(d); d1["l"] = L2
    # cut at D = width on the upper side (vertex field only on vertices of upper may faces)
    vm = region_vertices(F, len(V), may & upper)
    s = np.where(vm & np.isfinite(D), width - D, np.nan)
    d2, ncut = split_by_field(d1, s, BLACK, SKIN, may & upper)
    info.update(cut_faces=ncut, band_faces=int(band.sum()))
    return d2, info


# ---------------------------------------------------------------- graph geodesics (Dijkstra on mesh edges)
# The potpourri3d heat method (use_robust) was tried first: on these crops (mean edge 0.21 mm, min 0.0003 mm after
# earlier contour splits) it returned up to 0.91 mm at the SOURCES and -0.52 mm elsewhere: useless for 0.22-0.45 mm
# offsets.  Edge-graph Dijkstra over-estimates by <= ~8 % on fine faces (0.03 mm at the 0.425 mm lash offset).
_G = {}


def edge_graph(V, F):
    from scipy.sparse import coo_matrix
    k = (id(V), len(V), len(F))
    if k not in _G:
        _G.clear()
        e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]
        e = np.unique(np.sort(e, 1), axis=0)
        w = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1) + 1e-9
        n = len(V)
        _G[k] = coo_matrix((np.r_[w, w], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
    return _G[k]


def gdist(V, F, src_vmask, limit=np.inf):
    from scipy.sparse.csgraph import dijkstra
    src = np.flatnonzero(src_vmask)
    if len(src) == 0:
        return np.full(len(V), 1e3)
    D = dijkstra(edge_graph(V, F), directed=False, indices=src, min_only=True, limit=limit)
    return np.where(np.isfinite(D), D, 1e3)


# ---------------------------------------------------------------- lash band v2: locked opening = lid envelope of the sclera
def lid_envelope(d, who, zone_r=2.6, bin_mm=0.03):
    """per eye, head frame (u, v): the upper lid line = top of the white where black (lash) sits directly above it
    (within 0.08 mm); columns over the iris (no white, or white with the iris above) are bridged by a quadratic fitted
    to the valid columns within 0.8 mm of the gap; Gaussian along u (0.08 mm).  returns u grid + v_top."""
    from scipy.ndimage import gaussian_filter1d
    V, F, L = d["v"], d["f"], d["l"]
    cen = V[F].mean(1)
    o, r, u, n = frame(who)
    eyes = []
    for nm, c0 in zip(("eye_l", "eye_r"), iris_centres(who)):
        q = cen - c0
        z = np.linalg.norm(q, axis=1) < zone_r
        fu, fv = q @ r, q @ u
        wf = z & (L == WHITE); bf = z & (L == BLACK)
        u0, u1 = fu[wf].min(), fu[wf].max()
        # painted iris circle: RANSAC on black|white edge midpoints (radius 0.75-1.15 mm, inliers within 0.03 mm)
        fa_, fb_, e_ = face_adj(F, len(V))
        bw_ = z[fa_] & z[fb_] & (((L[fa_] == BLACK) & (L[fb_] == WHITE)) | ((L[fa_] == WHITE) & (L[fb_] == BLACK)))
        M = (V[e_[bw_, 0]] + V[e_[bw_, 1]]) / 2 - c0
        P2 = np.c_[M @ r, M @ u]
        rng = np.random.default_rng(0); best = (0, 0.0, 0.0, 1.0)
        for _ in range(600):
            a3 = P2[rng.choice(len(P2), 3, replace=False)]
            A_ = np.c_[2 * a3, np.ones(3)]; b_ = (a3 ** 2).sum(1)
            try:
                sol = np.linalg.solve(A_, b_)
            except np.linalg.LinAlgError:
                continue
            cc = sol[:2]; rr = math.sqrt(max(sol[2] + cc @ cc, 0))
            if not 0.75 <= rr <= 1.15 or np.hypot(*cc) > 1.0:
                continue
            ni = int((np.abs(np.hypot(*(P2 - cc).T) - rr) < 0.03).sum())
            if ni > best[0]:
                best = (ni, cc[0], cc[1], rr)
        icu, icv, icr = best[1], best[2], best[3]
        grid = np.arange(u0, u1 + bin_mm, bin_mm)
        bw = np.floor((fu - u0) / bin_mm).astype(int)
        vt = np.full(len(grid), np.nan)
        for k in range(len(grid)):
            mw = wf & (bw == k)
            if not mw.any():
                continue
            top = fv[mw].max()
            if abs(grid[k] - icu) < icr + 0.06:
                continue                                    # iris columns: bridged below
            mb = bf & (bw == k) & (fv > top) & (fv < top + 0.08)
            if mb.any():
                vt[k] = top
        ok = np.isfinite(vt)
        # bridge gaps (iris columns) with a local quadratic
        if (~ok).any() and ok.sum() > 5:
            gi = np.flatnonzero(~ok)
            # contiguous runs
            runs = np.split(gi, np.flatnonzero(np.diff(gi) > 1) + 1)
            for rn in runs:
                lo, hi = grid[rn[0]], grid[rn[-1]]
                m = ok & (grid > lo - 0.8) & (grid < hi + 0.8)
                if m.sum() >= 4 and (grid[m] < lo).any() and (grid[m] > hi).any():
                    co = np.polyfit(grid[m], vt[m], 2)
                    vt[rn] = np.polyval(co, grid[rn])
        ok = np.isfinite(vt)
        if ok.sum() < 5:
            continue
        g2 = grid[ok]; v2 = gaussian_filter1d(vt[ok], 0.08 / bin_mm, mode="nearest")
        eyes.append(dict(name=nm, c0=c0, grid=g2, vtop=v2, u0=float(g2.min()), u1=float(g2.max()), r=r, u=u,
                         valid_frac=round(float(np.isfinite(vt).mean()), 3),
                         iris=[round(float(icu), 3), round(float(icv), 3), round(float(icr), 3), int(best[0])]))
    return eyes


def lash_band2(d, who, width=0.425, iris_r=0.98, planar=False):
    """semi-real eye rebuilt on the locked opening (lid envelope of the sclera):
    1) cut along the upper lid line v = v_top(u) (u inside the white extent);
    2) opening (below the lid line, above v_bot, inside the u range): white except black within iris_r of the iris
       centre (iris clipped to the opening);
    3) lash = one-sided band above the lid line, geodesic distance 0..width from the lid-line vertices, cut at width;
    4) other black / white in the lid ring above the band -> skin.  Never touches faces > 1.0 mm above the lid line."""
    fx0 = fixed_mask(d, who)
    eyes = lid_envelope(d, who)
    info = {}
    for e in eyes:
        V, F, L = d["v"], d["f"], d["l"].astype(np.int64)
        fx = fixed_mask(d, who)
        r_, u_ = e["r"], e["u"]
        q = V - e["c0"]; uu = q @ r_; vv = q @ u_
        zone_v = (np.linalg.norm(q, axis=1) < 2.6)
        inu = (uu > e["u0"] - 0.02) & (uu < e["u1"] + 0.02)
        s_top = np.interp(uu, e["grid"], e["vtop"]) - vv      # > 0 below the lid line
        s = np.where(zone_v & inu, s_top, np.nan)
        d, ms, s2, nc1 = split_only(d, s)
        V, F, L = d["v"], d["f"], d["l"].astype(np.int64)
        fx = fixed_mask(d, who)
        q = V - e["c0"]; uu = q @ r_; vv = q @ u_
        cen = V[F].mean(1); qc = cen - e["c0"]; fu, fv = qc @ r_, qc @ u_
        zone_f = np.linalg.norm(qc, axis=1) < 2.6
        inu_f = (fu > e["u0"]) & (fu < e["u1"])
        below = np.isfinite(ms) & (ms > 0)
        above_line = np.isfinite(ms) & (ms < 0)
        L2 = L.copy()                                      # 2) opening (below the lid line) keeps its labels
        # 3) lash band: geodesic distance from the lid-line vertices (s == 0 on the cut, u inside the range)
        nv = len(V)
        line_v = np.zeros(nv, bool)
        line_v[len(s2) - (len(s2) - len(s)):] = False
        lv = np.isfinite(s2) & (np.abs(s2) < 1e-9) & (np.abs(uu) < 5)
        lv &= (uu > e["u0"]) & (uu < e["u1"])
        if planar:
            # offset in the FACE-FRAME PLANE (front view): perpendicular 2D distance from the lid curve (u, v_top(u)).
            # The geodesic offset climbs over the sculpted lash clumps and shows a spiky outline from the front.
            gu = np.linspace(e["u0"], e["u1"], 2000); gv = np.interp(gu, e["grid"], e["vtop"])
            dd2, _ = cKDTree(np.c_[gu, gv]).query(np.c_[uu, vv])
            zv2 = np.linalg.norm(q, axis=1) < 2.6
            D = np.where(zv2 & (vv > np.interp(uu, e["grid"], e["vtop"]) - 0.02), dd2, np.inf)
            D[~((uu > e["u0"] - 0.6) & (uu < e["u1"] + 0.6))] = np.inf
        else:
            D = gdist(V, F, lv, limit=1.5)
        Df = D[F].mean(1)
        ring = zone_f & above_line & inu_f & (Df < width + 0.6) & ~fx
        L2[ring & (Df <= width)] = BLACK
        L2[ring & (Df > width) & np.isin(L, [BLACK, WHITE])] = SKIN
        d = dict(d); d["l"] = L2.astype(np.uint8)
        s3 = np.where(np.isfinite(D) & (D < width + 0.6) & region_vertices(F, nv, ring), width - D, np.nan)
        d, nc2 = split_by_field(d, s3, BLACK, SKIN, ring)
        info[e["name"]] = dict(lid_valid_frac=e["valid_frac"], iris_uvr_inliers=e["iris"], u_range=[round(e["u0"], 2), round(e["u1"], 2)],
                               cut1=nc1, cut2=nc2, ring_faces=int(ring.sum()))
    return d, info


def lash_width2(d, who, ppm=80.0):
    """lash band width as seen from the FRONT of the eye (face-frame camera), perpendicular to the lid line:
    per column inside the sclera's u-range, outside the RANSAC iris (+0.1 mm): black run directly above the top-most
    white pixel x cos(lid slope).  Uses lid_envelope (locked opening + fitted iris), not the heads.json corners."""
    lk = look(d)
    fixed_mask(d, who)
    res = {}
    for e in lid_envelope(d, who):
        r_, u_, c0 = e["r"], e["u"], e["c0"]
        icu, icv, icr = e["iris"][:3]
        lab, ids, cam = label_image(lk, d, who, yaw=head_yaw(who), elev=-HEADS[who]["pitch_deg"], ppm=ppm, half=3.2,
                                    p=c0 + u_ * 0.4)
        if "glasses" in d and d["glasses"].any():
            lab = np.where((ids >= 0) & d["glasses"][np.maximum(ids, 0)], -2, lab)
        A = cam.project(np.array([c0 + r_ * e["u0"], c0 + r_ * e["u1"], c0 + r_ * icu + u_ * icv,
                                  c0 + r_ * (icu + icr)]))[:, :2]
        x0, x1 = sorted([A[0, 0], A[1, 0]]); icx = A[2, 0]; irp = abs(A[3, 0] - A[2, 0]) + 0.1 * ppm
        cy = int(A[2, 1])
        cols, tops, runs = [], [], []
        for x in range(int(x0) + 2, int(x1) - 2):
            if abs(x - icx) < irp:
                continue
            col = lab[:, x]
            lo = max(cy - int(1.6 * ppm), 0)
            wh = np.flatnonzero(col[lo:cy + int(1.0 * ppm)] == WHITE)
            if len(wh) == 0:
                continue
            y = wh[0] + lo - 1; k = 0
            while y - k >= 0 and col[y - k] == BLACK:
                k += 1
            cols.append(x); tops.append(wh[0] + lo); runs.append(k)
        if len(cols) < 5:
            res[e["name"]] = None; continue
        cols = np.array(cols); tops = np.array(tops, float); runs = np.array(runs, float)
        # local slope of the white top edge (fit over +-0.3 mm)
        sl = np.zeros(len(cols))
        for i, x in enumerate(cols):
            m = np.abs(cols - x) < 0.3 * ppm
            if m.sum() >= 3:
                sl[i] = np.polyfit(cols[m], tops[m], 1)[0]
        w = runs / ppm * np.cos(np.arctan(sl))
        g = (w < 0.12).astype(int); run = 0; best = 0
        for v in g:
            run = run + 1 if v else 0; best = max(best, run)
        res[e["name"]] = dict(min=round(float(w.min()), 3), p05=round(float(np.percentile(w, 5)), 3),
                              median=round(float(np.median(w)), 3), p95=round(float(np.percentile(w, 95)), 3),
                              max=round(float(w.max()), 3), std_over_mean=round(float(w.std() / max(w.mean(), 1e-6)), 3),
                              cols=int(len(w)), gap_mm=round(float(g.sum() / ppm), 3), worst_gap_run_mm=round(best / ppm, 3))
    return res
