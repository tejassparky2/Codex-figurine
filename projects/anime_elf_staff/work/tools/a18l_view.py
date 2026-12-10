"""A18l comparison: rows = before / after; columns = eye_L front, eye_R front MIRRORED, eye_L hero art angle, eye_R hero art angle.
python tools/a18l_view.py BEFORE AFTER OUT.png"""
import sys, numpy as np
sys.path.insert(0, "tools"); import rv
from a18l_front import front
from PIL import Image, ImageOps
pal = {-1: (240, 240, 240), 0: (210, 180, 140), 1: (20, 20, 20), 2: (255, 255, 255), 3: (212, 175, 55), 5: (200, 30, 30)}
sz = np.load("staff_a17z.npz"); rows = []
for f in sys.argv[1:3]:
    z = np.load(f); V, F, l = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64); t = []
    for nm in ("eye_L", "eye_R"):
        LB, g = front(V, F, l, nm); im = np.zeros(LB.shape + (3,), np.uint8)
        for k, c in pal.items(): im[LB == k] = c
        im = Image.fromarray(im).crop((0, 300, 960, 840)).resize((640, 360), Image.LANCZOS)
        t.append(rv.label(ImageOps.mirror(im) if nm == "eye_R" else im, f"{f[7:-4]} {nm} front" + (" MIRRORED" if nm == "eye_R" else "")))
    FL = l.astype(np.int16).copy(); FL[FL == 5] = 3; SL = sz["l"].astype(np.int16).copy(); SL[np.isin(sz["kind"], [2, 3])] = 3
    AV = np.vstack([z["v"], sz["v"]]); AF = np.vstack([z["f"], sz["f"] + len(z["v"])]); lk = rv.Look(AV, AF, np.r_[FL, SL])
    lo, hi = AV.min(0), AV.max(0); c = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.04
    im, _ = lk.shot(c, half, yaw=-20, elev=0, W=1400, mode="lit", Hh=2400)
    if f == sys.argv[2]: im.save("renders/a18l_hero_art_angle.png")
    t.append(rv.label(im.crop((480, 820, 720, 955)).resize((640, 360), Image.LANCZOS), f"{f[7:-4]} eye_L art angle"))
    t.append(rv.label(im.crop((760, 820, 1000, 955)).resize((640, 360), Image.LANCZOS), f"{f[7:-4]} eye_R art angle"))
    rows += t
rv.grid(rows, 4).save(sys.argv[3]); print("ok")
