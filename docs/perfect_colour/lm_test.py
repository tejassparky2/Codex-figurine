"""kill test: MediaPipe face landmarks on a front TEXTURE render of the cached final -> landmark polygons lifted to
mesh faces -> do they agree with the owner-accepted labels (brow = black, eye opening = white/black, lips = skin)?"""
import sys, json, numpy as np
from pathlib import Path
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/qa"); sys.path.insert(0, ".")
from PIL import Image, ImageDraw
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
from qa_az import render as RD
import clay_parts as CP
C, out, names = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=mpt.BaseOptions(model_asset_path="tools/models/face_landmarker.task"), num_faces=1))
POLY = dict(brow_R=[70, 63, 105, 66, 107, 55, 65, 52, 53, 46], brow_L=[300, 293, 334, 296, 336, 285, 295, 282, 283, 276],
            eye_R=[33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246],
            eye_L=[362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398],
            lips=[61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185])
for nm in names:
    meta = json.load(open(f"{C}/{nm}.json")); P = CP.load_part(f"{C}/{nm}.npz")
    N = meta["names"]; H = P.V[:, 2].max() - P.V[:, 2].min()
    wi = N.index("white") if "white" in N else 2
    top = (P.L == wi) & (P.cent[:, 2] > P.V[:, 2].min() + 0.55 * H)
    c = np.median(P.cent[top], 0); r = 0.16 * H
    E = RD.EmbreeIds(P.V, P.F)
    res = {}
    for yaw in (0, -20, 20):
        d = RD.view_dir(yaw, 0); ppm = 24
        ids, fr = RD.ortho(E, P, d, c, r, r, ppm)
        ok = ids >= 0
        img = np.full(ids.shape + (3,), 235, np.uint8)
        sh = 0.55 + 0.45 * np.abs(P.normal[ids[ok]] @ fr["d"])
        img[ok] = np.clip(P.extra["frgb"][ids[ok]] * sh[:, None], 0, 255)
        k = max(1, int(round(900 / img.shape[0])))
        big = Image.fromarray(img).resize((img.shape[1] * k, img.shape[0] * k), Image.LANCZOS)
        R = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.asarray(big)))
        if not R.face_landmarks:
            print(nm, "yaw", yaw, "NO FACE"); big.save(out / f"{nm}_y{yaw}_noface.jpg"); continue
        L = np.array([[p.x * big.width / k, p.y * big.height / k] for p in R.face_landmarks[0]])
        iod = np.linalg.norm((L[33] + L[133]) / 2 - (L[362] + L[263]) / 2) / ppm
        row = {}
        ov = big.copy(); dr = ImageDraw.Draw(ov)
        lab_img = np.where(ok, P.L[np.clip(ids, 0, None)], -1)
        for key, idx in POLY.items():
            m = Image.new("L", (img.shape[1], img.shape[0]), 0)
            ImageDraw.Draw(m).polygon([tuple(x) for x in L[idx]], fill=255)
            m = np.asarray(m) > 0
            px = lab_img[m & ok]
            sh_ = {N[i]: round(float((px == i).mean()), 2) for i in np.unique(px)} if len(px) else {}
            row[key] = dict(mm2=round(float(m.sum() / ppm ** 2), 2), labels=sh_)
            dr.line([tuple(x * k) for x in L[idx]] + [tuple(L[idx[0]] * k)], fill=(0, 255, 0), width=2)
        # accepted truth outline for the eye: label render side by side
        lab_rgb = RD.shade(P, ids, fr, meta["hexes"])
        lb = Image.fromarray(lab_rgb).resize(big.size, Image.NEAREST); dl = ImageDraw.Draw(lb)
        for key, idx in POLY.items():
            dl.line([tuple(x * k) for x in L[idx]] + [tuple(L[idx[0]] * k)], fill=(0, 255, 0), width=2)
        sheet = Image.new("RGB", (big.width * 2, big.height)); sheet.paste(ov, (0, 0)); sheet.paste(lb, (big.width, 0))
        sheet.save(out / f"{nm}_y{yaw}.jpg", quality=88)
        print(nm, "yaw", yaw, "IOD %.1f mm" % iod, json.dumps(row))
