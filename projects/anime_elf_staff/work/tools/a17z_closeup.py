"""A17z: moon close-up, ART crop beside OURS at the same scale (20 px/mm), both turned so the stick is vertical, contact at
the same row. Ours = lit render face-on to the moon plane (yaw -1.5). -> renders/a17z_moon_closeup.png"""
import sys, json, math, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
from PIL import Image
T = json.load(open("a17w_moon_trace.json")); G = json.load(open("a2c_frame.json")); m, d = np.array(G["m"]), np.array(G["d"]); MB = 70.9
PPM = 20.0; Wc, Hc = int(36 * PPM), int(36 * PPM)
def place(img, cx, cy, ang_deg, scale):
    im = img.rotate(ang_deg, resample=Image.BICUBIC, center=(cx, cy), fillcolor=(255, 255, 255))
    im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS); cx, cy = cx * scale, cy * scale
    return im.crop((int(cx - Wc / 2), int(cy - Hc + 4 * PPM), int(cx + Wc / 2), int(cy + 4 * PPM)))
art = Image.open("../approved/wand_ref_owner.jpg").convert("RGB"); J = T["contact_px"]
a_art = -math.degrees(math.atan(7 / 30))                       # stick leans 13 deg (x grows downward) -> turn upright
A = place(art, J[0], J[1], a_art, PPM / (T["D_px"] / 4.5))
z = np.load("staff_a17z.npz"); lk = rv.Look(z["v"], z["f"], z["l"])
W = 1400; half = 35.0; im, cam = lk.shot(m + d * (MB + 14), half, -1.5, 0, W, mode="lit")
eye, f, s, u = (np.array(x, float) for x in (cam.eye, cam.f, cam.s, cam.u)); fpx = (cam.H / 2) / math.tan(cam.fov / 2)
def proj(p): r = p - eye; return np.array([W / 2 + fpx * (r @ s) / (r @ f), cam.H / 2 - fpx * (r @ u) / (r @ f)])
j0, j1 = proj(m + d * MB), proj(m + d * (MB + 10)); v_ = j1 - j0
a_ours = -math.degrees(math.atan2(v_[0], -v_[1]))
scale = PPM / (np.linalg.norm(v_) / 10)
B = place(im, j0[0], j0[1], a_ours, scale)
out = Image.new("RGB", (2 * Wc + 10, Hc), "white"); out.paste(A, (0, 0)); out.paste(B, (Wc + 10, 0))
rv.label(out, "art (left) | A17z (right), 20 px/mm, stick vertical, contact on the same row").save("renders/a17z_moon_closeup.png")
