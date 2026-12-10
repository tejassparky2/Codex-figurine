"""A18 eye renders: renders/a18_eyes_front.png (both eyes, before | after, flat slicer colours, face-frame front) and
renders/a18_eyes_yaw.png (after: yaw 0 / +-35 / +-60 about the face, both eyes; plus each eye close)."""
import sys, json, numpy as np
sys.path.insert(0, "tools"); import rv
from PIL import Image
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
Y0 = float(np.degrees(np.arctan2(-en[0], -en[1])))
def look(f):
    z = np.load(f); l = z["l"].astype(np.int16).copy(); l[l == 5] = 3; return rv.Look(z["v"], z["f"], l)
B, A = look(sys.argv[1]), look(sys.argv[2]); p = o - 0.4 * ev
ti = []
for nm, lk in (("before", B), ("after", A)):
    im, _ = lk.shot(p, 13.0, Y0, 0, 900, Hh=480, mode="flat"); ti.append(rv.label(im, f"{nm} (viewer's left = eye_L)"))
for nm, lk in (("before", B), ("after", A)):
    im, _ = lk.shot(o - 8.2 * eu + 0.0 * ev, 4.2, Y0, 0, 600, mode="flat"); ti.append(rv.label(im, f"eye_L {nm} 70 px/mm"))
im, _ = A.shot(o + 8.2 * eu - 0.9 * ev, 4.2, Y0, 0, 600, mode="flat"); ti.append(rv.label(im, "eye_R (target, unchanged)"))
rv.grid(ti[:2], 1).save("renders/a18_eyes_front.png"); rv.grid(ti[2:], 3).save("renders/a18_eyes_front_close.png")
ty = []
for dy in (0, 35, -35, 60, -60):
    im, _ = A.shot(p, 13.0, Y0 + dy, 0, 700, Hh=380, mode="lit"); ty.append(rv.label(im, "after yaw %+d" % dy))
rv.grid(ty, 1).save("renders/a18_eyes_yaw.png")
