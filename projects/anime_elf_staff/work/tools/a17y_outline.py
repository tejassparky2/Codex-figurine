"""A17y (owner on A17x: "Red ball to close"): the A17w outline filled the art's visible gap round the ball with gold (red dilated
6 px + circle model). Now: the BALL region is left hollow (not filled), only the ribbon and neck are filled from the model, the
ball's shadow on the arc counts as gold, halo-free gold mask. Outline points along the ball are flagged hidden (the smoothing
spline bridges them). Was A17w: crescent OUTLINE from the art (the 2-circle fit reached IoU 0.76 only: the art's left horn is longer and curls in).
Outline mask = art gold mask, with the circle model filling the pixels hidden by the ball, the ribbon and the neck; smoothed
(sigma 1.2 px), largest contour, resampled every ~0.25 mm. Written in the stick frame in mm (u = viewer's left, v = up the
axis, origin = bottom contact; D = 4.5 mm) -> a17y_moon_outline.json (+ horn tips, ball, IoU of the outline vs the art mask)."""
import json, numpy as np
from PIL import Image
from scipy import ndimage
from skimage import measure
T = json.load(open("a17w_moon_trace.json")); Dmm = 4.5
im = np.asarray(Image.open("../approved/wand_ref_owner.jpg").convert("RGB")).astype(int)
X0, Y0, X1, Y1 = 95, 490, 268, 690
c = im[Y0:Y1, X0:X1]; R, G, B = c[..., 0], c[..., 1], c[..., 2]
red = (R > 100) & (G < 90) & (R - G > 70); gold = (R - B > 45) & (G > 50) & (R > 90) & ~red & (G > 0.55 * R) & (B < 0.55 * R)
yy, xx = np.mgrid[Y0:Y1, X0:X1].astype(float)
rb = ndimage.binary_fill_holes(red & (yy < 650) & (xx > 140)); lab, n = ndimage.label(rb); sz = ndimage.sum(rb, lab, range(1, n + 1)); ball = lab == (1 + int(np.argmax(sz)))
dark = (R + G + B < 330) & ~red & ndimage.binary_dilation(ball, iterations=10) & ~ndimage.binary_dilation(ball, iterations=1)   # the ball's shadow ON the arc = gold
byy, bxx = np.nonzero(ball); bcy, bcx = byy.mean(), bxx.mean(); ang = np.degrees(np.arctan2(yy - Y0 - bcy, xx - X0 - bcx))   # image y down: 90 = straight down
wedge = np.abs(ang - (90 - 13)) < 25          # straight down the STICK axis (tilted 13 deg in the image)
gold = gold  # A17y-2: shadow not gold (lower ball zone is bridged by the spline)                   # shadow counts as gold only in the contact wedge under the ball; elsewhere it is the visible gap
unknown = ndimage.binary_dilation(red & ~ball, iterations=2) | (yy > 655) | ((xx > 252) & (yy > 625))   # ribbon + neck + ear (NOT the ball)
lab, n = ndimage.label(gold & ~unknown); sz = ndimage.sum(lab > 0, lab, range(1, n + 1)); art = lab == (1 + int(np.argmax(sz)))
xo, yo, ro = T["px"]["outer"]; xi, yi, ri = T["px"]["inner"]
model = ((xx - xo) ** 2 + (yy - yo) ** 2 < ro ** 2) & ((xx - xi) ** 2 + (yy - yi) ** 2 > ri ** 2)
m_ = (art | (model & unknown)) & ~ndimage.binary_dilation(ball, iterations=1)
m_ &= ~((yy > yo) & ((xx - xo) ** 2 + (yy - yo) ** 2 > (ro + 2) ** 2))   # A17w-2: lower half stays inside the outer circle (the ear's skin is gold-ish)
m_ = ndimage.binary_opening(ndimage.binary_closing(m_, iterations=3), iterations=3); m_ = ndimage.binary_fill_holes(m_)   # A17w-2: no spurs
lab, n = ndimage.label(m_); sz = ndimage.sum(m_, lab, range(1, n + 1)); m_ = lab == (1 + int(np.argmax(sz)))
iou = ((m_ & art) & ~unknown).sum() / ((m_ | art) & ~unknown).sum()
sm = ndimage.gaussian_filter(m_.astype(float), 2.0)
cs = measure.find_contours(np.pad(sm, 2), 0.5); cnt = max(cs, key=len) - 2          # (row, col)
P = np.c_[cnt[:, 1] + X0, cnt[:, 0] + Y0]
k = 7 / 30; ad = np.array([k, 1.0]); ad /= np.linalg.norm(ad); up = -ad; left = np.array([-1.0, k]); left /= np.linalg.norm(left)
J = np.array(T["contact_px"]); Dpx = T["D_px"]
UV = np.c_[(P - J) @ left, (P - J) @ up] / Dpx * Dmm
seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(UV, axis=0), axis=1))]; L = seg[-1]
s_ = np.linspace(0, L, int(L / 0.25), endpoint=False); UV = np.c_[np.interp(s_, seg, UV[:, 0]), np.interp(s_, seg, UV[:, 1])]
if np.sum(UV[:, 0] * np.roll(UV[:, 1], -1) - np.roll(UV[:, 0], -1) * UV[:, 1]) < 0: UV = UV[::-1]   # counter-clockwise
bu, bv = np.array(T["ball"]["c"]) * Dmm; br = T["ball"]["r"] * Dmm
tipL = UV[np.argmax(UV[:, 1])]                                                       # long left horn: highest point
cand = UV[(UV[:, 0] < bu - 2.0)]; tipR = cand[np.argmax(cand[:, 1])]                  # short right horn
hid = np.abs(np.linalg.norm(UV - [bu, bv], axis=1) - br) < 0.5
json.dump(dict(note=__doc__, hidden=hid.tolist(), outline_uv_mm=UV.tolist(), iou_vs_art=float(iou), tips_uv_mm=[tipL.tolist(), tipR.tolist()],
               ball_uv_mm=[float(bu), float(bv)], ball_r_mm=float(br)), open("a17y_moon_outline.json", "w"))
print("outline %d pts, %.1f mm long, IoU vs art mask %.3f, tips %s, ball (%.2f, %.2f) r %.2f mm, u range %.1f..%.1f v %.1f..%.1f" % (len(UV), L, iou, np.round([tipL, tipR], 2).tolist(), bu, bv, br, UV[:, 0].min(), UV[:, 0].max(), UV[:, 1].min(), UV[:, 1].max()))
np.savez("a17y_art_mask.npz", moon=m_, art=art, unknown=unknown, x0=X0, y0=Y0)   # for tools/a17w_iou.py
