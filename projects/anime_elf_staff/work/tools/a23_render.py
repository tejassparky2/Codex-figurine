"""before/after eye render: a23_render.py BEFORE.npz AFTER.npz out.jpg"""
import sys, json, numpy as np
sys.path.insert(0, "tools"); import rv
from PIL import Image
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
Y0 = float(np.degrees(np.arctan2(-en[0], -en[1]))); p = o - 0.4 * ev
def look(f):
    z = np.load(f); return rv.Look(z["v"], z["f"], z["l"].astype(np.int16))
A, B = look(sys.argv[1]), look(sys.argv[2]); t = []
for lk, n in ((A, "BEFORE"), (B, "AFTER")):
    im, _ = lk.shot(p + 1.5 * ev, 8.0, Y0, 0, 1800, Hh=720, mode="flat"); t.append(rv.label(im, n))
for dy in (35, -35):
    im, _ = B.shot(p, 13.0, Y0 + dy, 0, 900, Hh=450, mode="flat"); t.append(rv.label(im, "AFTER turned %+d" % dy))
S = Image.new("RGB", (1800, 1890), "white"); S.paste(t[0], (0, 0)); S.paste(t[1], (0, 720)); S.paste(t[2], (0, 1440)); S.paste(t[3], (900, 1440))
S.save(sys.argv[3], quality=92)
