"""color_v8 acceptance: per-feature IoU of the flat FRONT render vs the art palette mask (coordinator 2026-12-14,
owner "software side ... perfectly coloring").  Registration: MediaPipe FaceLandmarker (478 pts) on the v8 art (both
faces) <-> the same 478 landmarks hit on the mesh (work/landmarks_<who>.npy) projected with the render camera;
similarity fit (cv2.estimateAffinePartial2D, RANSAC) on the landmarks that are NOT on his glasses.  The art is warped
into the render frame, both are classified into the filament palette (art: Lab rules, model: nearest render colour),
and IoU is measured per feature inside a region built from the landmarks (dilated hull):
  brows (black), eyes = sclera (white) + iris/lash (black), bindi (red), nath (gold), hairline band (black).
Lips: art red vs model skin is the owner rule ("lips skin"), reported but not a target.
usage: iou_art.py model.npz TAG [model2.npz TAG2 ...]   -> check/iou_<TAG>.json + renders/iou_<TAG>_<who>.png"""
import sys, json, math
from pathlib import Path
H = Path(__file__).resolve().parent
ROOT = H.parents[2]
sys.path.insert(0, str(H))
import numpy as np, cv2, v8, rv
from PIL import Image
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision

ART = H.parent / "approved/couple_photo_v8_front_4k.png"
HALF, WPX = 12.0, 960                      # 40 px/mm
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=mpt.BaseOptions(model_asset_path=str(ROOT / "tools/models/face_landmarker.task")), num_faces=1))
art = np.asarray(Image.open(ART).convert("RGB"))
AH, AW = art.shape[:2]
ART_LM = {}
for who, (cx, cy) in (("groom", (1152, 340)), ("bride", (1660, 500))):    # face centres in the 4K art (by eye)
    x0, y0 = max(cx - 400, 0), max(cy - 400, 0)
    crop = np.ascontiguousarray(art[y0:y0 + 800, x0:x0 + 800])
    res = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=crop))
    assert res.face_landmarks, f"art {who}: no face"
    ART_LM[who] = np.array([[p.x * 800 + x0, p.y * 800 + y0] for p in res.face_landmarks[0]])
faces = [ART_LM["groom"], ART_LM["bride"]]
print("art faces at x", [round(float(P[:, 0].mean())) for P in faces])

BROW = {"L": [70, 63, 105, 66, 107, 55, 65, 52, 53, 46], "R": [300, 293, 334, 296, 336, 285, 295, 282, 283, 276]}
EYE = {"L": [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246],
       "R": [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466]}
LIPS = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185]
GLASS_IDX = set(sum(BROW.values(), []) + sum(EYE.values(), []) + [i for i in range(468, 478)])


def art_classes(img):
    lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB).astype(float); Lc = lab[..., 0] * 100 / 255
    a = lab[..., 1] - 128; b = lab[..., 2] - 128; ch = np.hypot(a, b)
    k = np.zeros(img.shape[:2], np.int8)                  # skin
    k[(Lc < 52) & (ch < 30)] = 1                           # black: brows are dark BROWN-grey in the art (L 35-50), hair, lashes, iris
    k[(Lc > 76) & (ch < 16)] = 2                           # white (sclera is shaded grey-white, catchlight)
    k[(a > 30) & (Lc < 70) & (Lc >= 40) & (ch > 38)] = 5   # red (bindi, lips, sindoor)
    k[(b > 38) & (a < 22) & (Lc >= 50)] = 3                # gold
    return k


def model_classes(img):
    pal = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in rv.HEXPV[:6]], float)
    d = ((img[..., None, :].astype(float) - pal[None, None]) ** 2).sum(-1)
    k = d.argmin(-1).astype(np.int8); k[(img.astype(int).sum(-1) > 3 * 236) & (d.min(-1) > 400)] = -1   # background
    return k


def project(cam_p, half, W, X):
    cam = rv.cam_at(cam_p, half, 0, 0, W)
    eye = np.array(cam.eye if hasattr(cam, "eye") else cam_p);
    return cam


rows_all = {}
for npz, TAG in zip(sys.argv[1::2], sys.argv[2::2]):
    z = np.load(npz); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
    per = z["person"].astype(int)
    out = {}
    for who in ("groom", "bride"):
        pid = 0 if who == "groom" else 1
        o, R, U, N, D = v8.frame(who)
        c = V[F].mean(1); m = (np.linalg.norm(c - o, axis=1) < 30) & (per == pid)
        rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
        lk = rv.Look(V[vs], rm[F[m]], L[m])
        p = o + U * (0.2 * D)
        img, cam = lk.shot(p, HALF, 0, 0, WPX, mode="flat")
        img = np.asarray(img.convert("RGB"))
        gimg = np.asarray(lk.shot(p, HALF, 0, 0, WPX, mode="grey")[0].convert("RGB"))     # T0: grey clay, same lens
        # projection of the 3D landmarks with the same camera (rv.cam_at: perspective, fov 8 deg)
        a_ = 0.0; d = np.array([0, 1.0, 0]); fov = math.radians(8); dist = HALF / math.tan(fov / 2)
        eye = p - d * (dist + 80); s = np.cross(d, [0, 0, 1.0]); s /= np.linalg.norm(s); u = np.cross(s, d)
        f = (WPX / 2) * (dist + 80) / HALF
        X = np.load(H / f"work/landmarks_{who}.npy"); ok = np.isfinite(X).all(1)
        q = X - eye; xs = WPX / 2 + (q @ s) / (q @ d) * f; ys = WPX / 2 - (q @ u) / (q @ d) * f
        Pm = np.stack([xs, ys], 1)
        Pa = ART_LM[who]
        use = ok.copy()
        if who == "groom":
            use &= ~np.isin(np.arange(478), list(GLASS_IDX))
        Mx, inl = cv2.estimateAffinePartial2D(Pa[use].astype(np.float32), Pm[use].astype(np.float32), method=cv2.RANSAC,
                                              ransacReprojThreshold=6.0)
        resid = np.linalg.norm((np.c_[Pa[use], np.ones(use.sum())] @ Mx.T) - Pm[use], axis=1)
        aw = cv2.warpAffine(art, Mx, (WPX, WPX), flags=cv2.INTER_LINEAR, borderValue=(235, 235, 235))
        ka = art_classes(aw); km = model_classes(img)
        PmA = np.c_[Pa, np.ones(478)] @ Mx.T          # art landmarks in the render frame (regions follow the ART)
        ppm = WPX / (2 * HALF)

        def region(idx, grow_mm):
            r = np.zeros((WPX, WPX), np.uint8)
            hull = cv2.convexHull(PmA[idx].astype(np.float32)).astype(np.int32)
            cv2.fillConvexPoly(r, hull, 1)
            k = int(grow_mm * ppm) * 2 + 1
            return cv2.dilate(r, np.ones((k, k), np.uint8)).astype(bool)

        def iou(reg, cls):
            A = reg & np.isin(ka, cls); B = reg & np.isin(km, cls)
            i = (A & B).sum(); un = (A | B).sum()
            return round(float(i / un), 3) if un else None, round(float(A.sum()) / ppm ** 2, 3), round(float(B.sum()) / ppm ** 2, 3)

        rws = {}
        for sd in ("L", "R"):
            rws[f"brow_{sd} black"] = iou(region(BROW[sd], 0.6), [1])
            er = region(EYE[sd], 0.25)
            rws[f"eye_{sd} white"] = iou(er, [2]); rws[f"eye_{sd} black"] = iou(er, [1])
        rws["lips red (owner rule: model lips skin)"] = iou(region(LIPS, 0.2), [5])
        if who == "bride":
            nb = np.zeros((WPX, WPX), bool); nm = np.zeros((WPX, WPX), bool)
            # nath region: from the nose wing (lm 294/278) down to the upper lip (lm 0/267/269) on her left side
            box_pts = PmA[[294, 278, 327, 410, 270, 269, 391, 393]]
            x0, y0 = box_pts.min(0) - 0.8 * ppm; x1, y1 = box_pts.max(0) + 0.8 * ppm
            nm[int(y0):int(y1), int(x0):int(x1)] = True
            rws["nath gold"] = iou(nm, [3])
            bp = PmA[[9, 151, 8]]; bx0, by0 = bp.min(0) - 1.0 * ppm; bx1, by1 = bp.max(0) + 1.0 * ppm
            nb[int(by0):int(by1), int(bx0):int(bx1)] = True
            rws["bindi red"] = iou(nb, [5])
        # hairline band: 1.2 mm either side of the art hair|skin edge above the brows
        top = PmA[[10, 338, 297, 332, 284, 251, 21, 54, 103, 67, 109]]
        hb = np.zeros((WPX, WPX), bool)
        hy = int(top[:, 1].min() - 3.0 * ppm)
        hb[max(hy, 0):int(top[:, 1].max() + 0.5 * ppm), int(top[:, 0].min()):int(top[:, 0].max())] = True
        rws["hairline band black"] = iou(hb, [1])
        out[who] = {"registration_resid_px_median": round(float(np.median(resid)), 2),
                    "registration_resid_mm_median": round(float(np.median(resid)) / ppm, 3), "features": rws}
        print(f"{TAG} {who}: registration residual median {np.median(resid) / ppm:.3f} mm")
        for k, v in rws.items():
            print(f"   {k:42s} IoU {v[0]}  art {v[1]} mm2  model {v[2]} mm2")
        # picture: art warped | model | XOR overlay
        col = np.zeros((WPX, WPX, 3), np.uint8) + 230
        diff = (ka != km) & (km >= 0)
        col[diff & np.isin(ka, [1, 2, 3, 5])] = (220, 0, 220)     # art has a feature colour the model lacks
        col[diff & np.isin(km, [1, 2, 3, 5]) & ~np.isin(ka, [1, 2, 3, 5])] = (0, 160, 255)   # model paint not in art
        tile = np.hstack([aw, gimg, img, col])
        Image.fromarray(tile).resize((WPX * 2, WPX // 2)).save(H / f"renders/iou_{TAG}_{who}.png")
    rows_all[TAG] = out
    json.dump(out, open(H / f"check/iou_{TAG}.json", "w"), indent=1)
