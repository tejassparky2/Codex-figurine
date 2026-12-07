"""Face likeness check, art vs Tripo models (both people): front texture renders of each head at the same scale,
MediaPipe face landmarks on art and renders, shape ratios normalised by the inter-ocular distance (IOD).
usage: face_compare.py out_dir art.png name1=intake_dir1 name2=intake_dir2 ...
out: faces_<person>.jpg (art | models, texture + clay) and face_metrics.json / printed table."""
import sys, json
from pathlib import Path
sys.path.insert(0, "scripts")
import numpy as np
from PIL import Image, ImageDraw
import glb_check as g
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
art = Image.open(sys.argv[2]).convert("RGB")
models = [a.split("=", 1) for a in sys.argv[3:]]
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=mpt.BaseOptions(model_asset_path="tools/models/face_landmarker.task"), num_faces=2))

def landmarks(img):
    r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.asarray(img.convert("RGB"))))
    W, H = img.size
    return [np.array([[p.x * W, p.y * H] for p in f]) for f in r.face_landmarks]

def metrics(P):
    d = lambda a, b: float(np.linalg.norm(P[a] - P[b]))
    le, re = (P[33] + P[133]) / 2, (P[362] + P[263]) / 2
    iod = float(np.linalg.norm(le - re))
    up = (re - le) / iod; dn = np.array([-up[1], up[0]])            # face frame: x along the eyes, y down
    if dn[1] < 0: dn = -dn
    y = lambda i: float((P[i] - le) @ dn); 
    mouth_mid_y = (y(13) + y(14)) / 2
    m = {
        "mouth_width": d(61, 291) / iod,
        "upper_lip": d(0, 13) / iod,
        "lower_lip": d(14, 17) / iod,
        "smile_lift": (mouth_mid_y - (y(61) + y(291)) / 2) / iod,      # + = corners above the lip centre
        "smile_asym": abs(y(61) - y(291)) / iod,
        "face_width": d(234, 454) / iod,
        "jaw_width": d(172, 397) / iod,
        "face_height": (y(152) - y(10)) / iod,
        "nose_width": d(129, 358) / iod,
        "nose_to_mouth": (mouth_mid_y - y(2)) / iod,
        "mouth_to_chin": (y(152) - mouth_mid_y) / iod,
        "eye_open": (d(159, 145) + d(386, 374)) / 2 / iod,
        "brow_height": ((y(33) - y(105)) + (y(263) - y(334))) / 2 / iod,
    }
    return m

# --- art faces: left = him, right = her
# the art is small (faces ~80 px): look for each face in the top third of its half, upscaled x4
A = []
W0, H0 = art.size
for xa, xb in ((0, W0 // 2), (W0 // 2, W0)):
    crop = art.crop((xa, 0, xb, H0 // 3)); k = 4
    f = landmarks(crop.resize((crop.width * k, crop.height * k), Image.LANCZOS))
    if f:
        A.append(f[0] / k + [xa, 0])
assert len(A) == 2, f"art: {len(A)} faces found"
art_m = {"him": metrics(A[0]), "her": metrics(A[1])}

def head_crops(intake):
    z = np.load(Path(intake) / "mesh.npz"); V, F, C = z["v"].astype(float), z["f"].astype(np.int64), z["rgb"].astype(float)
    S = 3600
    tex = g.render(V, F, C, [0], size=S)[0]; clay = g.render(V, F, C, [0], size=S, clay=True)[0]
    lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2; ext = hi - lo
    r = float(np.linalg.norm(ext[:2])) / 2 * 1.04; hz = ext[2] / 2 * 1.04; W, H = tex.size
    px = lambda X, Z: (int((X - c[0]) / r * W / 2 + W / 2), int(H / 2 - (Z - c[2]) / hz * H / 2))
    crops = {}; L = []
    for nm, (xa, xb) in (("him", (lo[0], c[0] + 2)), ("her", (c[0] - 8, hi[0]))):
        zt = V[(V[:, 0] > xa) & (V[:, 0] < xb), 2].max()
        b0 = px(xa, zt + 2); b1 = px(xb, zt - 48)
        reg = tex.crop((b0[0], b0[1], b1[0], b1[1]))
        f = landmarks(reg)
        if not f:
            continue
        P = f[0] + [b0[0], b0[1]]; L.append(P)
        x0, y0 = P.min(0); x1, y1 = P.max(0); m = 0.35 * (x1 - x0)
        b = (int(x0 - m), int(y0 - 1.2 * m), int(x1 + m), int(y1 + 0.5 * m))
        crops[nm] = (tex.crop(b), clay.crop(b), metrics(P))
    return crops, len(L)

res = {"art": art_m}; panels = {"him": [], "her": []}
for name, intake in models:
    crops, n = head_crops(intake)
    print(f"{name}: {n} faces detected in the front render")
    res[name] = {}
    for nm, (t, cl, m) in crops.items():
        res[name][nm] = m; panels[nm].append((name, t, cl))
json.dump(res, open(out / "face_metrics.json", "w"), indent=1)

for nm in ("him", "her"):
    P = A[0] if nm == "him" else A[1]
    x0, y0 = P.min(0); x1, y1 = P.max(0); m = 0.35 * (x1 - x0)
    a = art.crop((int(x0 - m), int(y0 - 1.2 * m), int(x1 + m), int(y1 + 0.5 * m)))
    Hh = 560; tiles = [("approved art", a)] + [(f"{n} texture", t) for n, t, _ in panels[nm]] + [(f"{n} clay", c) for n, _, c in panels[nm]]
    tiles = [(l, i.resize((int(i.width * Hh / i.height), Hh), Image.LANCZOS)) for l, i in tiles]
    s = Image.new("RGB", (sum(i.width + 10 for _, i in tiles), Hh + 34), "white"); dr = ImageDraw.Draw(s); x = 0
    for l, i in tiles:
        s.paste(i, (x, 34)); dr.text((x + 6, 10), l, fill="black"); x += i.width + 10
    s.save(out / f"faces_{nm}.jpg", quality=92)

keys = list(art_m["him"].keys())
for nm in ("him", "her"):
    print(f"\n== {nm}: metric (/IOD)   art   " + "   ".join(f"{n:>8s}" for n, _ in models))
    tot = {n: 0.0 for n, _ in models}
    for k in keys:
        a = art_m[nm][k]; row = f"{k:14s} {a:7.3f}"
        for n, _ in models:
            v = res[n][nm][k]; row += f"  {v:7.3f}"; tot[n] += abs(v - a)
        print(row)
    print("sum |diff| vs art: " + "  ".join(f"{n} {t:.3f}" for n, t in tot.items()))
