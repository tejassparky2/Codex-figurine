"""A18 eye renders (flat slicer colours, face-frame front):
renders/a18e_eyes_front.png = eye_L before | eye_L after | eye_R mirrored left-right (the target), same scale; plus both eyes after
renders/a18e_eyes_yaw.png   = after, both eyes, yaw 0 / +-35 / +-60 about the face normal.   python tools/a18_eyes.py BEFORE AFTER"""
import sys, json, numpy as np
sys.path.insert(0, "tools"); import rv
from PIL import Image, ImageOps
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
E = json.load(open("a3b_eyes.json"))["eyes"]
Y0 = float(np.degrees(np.arctan2(-en[0], -en[1])))
def look(f):
    z = np.load(f); l = z["l"].astype(np.int16).copy(); l[l == 5] = 3; return rv.Look(z["v"], z["f"], l)
B, A = look(sys.argv[1]), look(sys.argv[2])
cL = np.array(E["eye_L"]["iris_c_ab"]); cR = np.array(E["eye_R"]["iris_c_ab"])
pL = o + eu * (cL[0] - 1.0) + ev * (cL[1] - 0.6); pR = o + eu * (cR[0] + 1.0) + ev * (cR[1] - 0.6)
t = []
im, _ = B.shot(pL, 6.0, Y0, 0, 600, mode="flat"); t.append(rv.label(im, "eye_L BEFORE"))
im, _ = A.shot(pL, 6.0, Y0, 0, 600, mode="flat"); t.append(rv.label(im, "eye_L AFTER"))
im, _ = A.shot(pR, 6.0, Y0, 0, 600, mode="flat"); t.append(rv.label(ImageOps.mirror(im), "eye_R mirrored (target)"))
row = rv.grid(t, 3)
im, _ = A.shot(o - 0.4 * ev, 13.0, Y0, 0, 1800, Hh=900, mode="flat"); both = rv.label(im, "after, both eyes (viewer's left = eye_L)")
out = Image.new("RGB", (max(row.width, both.width), row.height + both.height), "white"); out.paste(row, (0, 0)); out.paste(both, (0, row.height))
out.save("renders/a18e_eyes_front.png")
ty = []
for dy in (0, 35, -35, 60, -60):
    im, _ = A.shot(o - 0.4 * ev, 13.0, Y0 + dy, 0, 900, Hh=480, mode="flat"); ty.append(rv.label(im, "after yaw %+d" % dy))
rv.grid(ty, 1).save("renders/a18e_eyes_yaw.png")
