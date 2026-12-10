"""A17w (owner: "Moon and ball not matching art"): TRACE the crescent and the ball from the owner's art (approved/wand_ref_owner.jpg,
the same picture as work/renders/owner_art_moon_ball.jpg).
Crescent = outer disc minus an offset inner disc: the 6 circle numbers are fitted to the gold mask by maximising IoU
(ball, ribbon and the neck below the crescent are 'unknown' pixels, left out of the score). Ball = least-squares circle on
the red component's outer boundary (its white highlight filled). Then everything goes to the STICK frame: the stick axis
from the neck trace (A17m: x = 213 + (y - 711) * 7/30 in the image, ~13 deg), unit = shaft width D (24 px across the
image = 23.4 px true), u = across the axis (+ = viewer's left), v = up the axis, origin = where the axis crosses the
outer circle (the bottom contact). -> work/a17w_moon_trace.json + renders/a17w_trace_overlay.png"""
import json, numpy as np
from PIL import Image, ImageDraw
from scipy import optimize, ndimage
im = np.asarray(Image.open("../approved/wand_ref_owner.jpg").convert("RGB")).astype(int)
X0, Y0, X1, Y1 = 95, 490, 268, 690
c = im[Y0:Y1, X0:X1]; R, G, B = c[..., 0], c[..., 1], c[..., 2]
red = (R > 100) & (G < 90) & (R - G > 70)
gold = (R - B > 45) & (G > 50) & (R > 90) & ~red
yy, xx = np.mgrid[Y0:Y1, X0:X1].astype(float)
unknown = ndimage.binary_dilation(red, iterations=2) | (yy > 660) | ((xx > 250) & (yy > 600))
gold &= ~unknown
lab, n = ndimage.label(gold); sizes = ndimage.sum(gold, lab, range(1, n + 1)); gold = lab == (1 + int(np.argmax(sizes)))
known = ~unknown
def crescent(p):
    xo, yo, ro, xi, yi, ri = p
    return ((xx - xo) ** 2 + (yy - yo) ** 2 < ro ** 2) & ((xx - xi) ** 2 + (yy - yi) ** 2 > ri ** 2)
def loss(p):
    cm = crescent(p); i = (cm & gold & known).sum(); u = ((cm | gold) & known).sum(); return 1 - i / max(u, 1)
p0 = [180, 590, 66, 192, 575, 49.6]   # hand-read start (left edge, right horn outer, left tip; inner: left horn inner edges, right horn inner)
best = None
for dx in (-10, 0, 10):
    for dr in (-8, 0, 8):
        q = list(p0); q[3] += dx; q[5] += dr
        r_ = optimize.minimize(loss, q, method="Powell", options=dict(xtol=0.2, ftol=1e-5, maxiter=4000))
        if best is None or r_.fun < best.fun: best = r_
xo, yo, ro, xi, yi, ri = best.x; iou_fit = 1 - best.fun
# ball
rb = ndimage.binary_fill_holes(red & (yy < 650) & (xx > 140))
lab, n = ndimage.label(rb); sizes = ndimage.sum(rb, lab, range(1, n + 1)); rb = lab == (1 + int(np.argmax(sizes)))
edge = rb & ~ndimage.binary_erosion(rb)
ey, ex_ = np.nonzero(edge); ex_ = ex_ + X0; ey = ey + Y0
A = np.c_[2 * ex_, 2 * ey, np.ones(len(ex_))]; s_ = np.linalg.lstsq(A, ex_ ** 2 + ey ** 2, rcond=None)[0]
bx, by = s_[0], s_[1]; br = np.sqrt(s_[2] + bx ** 2 + by ** 2)
# stick frame
k = 7 / 30; ax0 = np.array([213 - 711 * k, 0.0]); ad = np.array([k, 1.0]); ad /= np.linalg.norm(ad)   # axis x = 213 + (y-711)k, pointing DOWN the image
up = -ad; left = np.array([-up[1], up[0]]) * -1                                                       # up the axis; across (+ = image left)
left = left if left[0] < 0 else -left
Dpx = 24 * np.cos(np.arctan(k))
# axis x outer circle: lower intersection
def axis_pt(s): return ax0 + ad * s
ss = np.arange(0, 1200, 0.05); inside = np.hypot(*(np.array([axis_pt(q) for q in ss]) - [xo, yo]).T) < ro
s_lo = ss[np.where(inside)[0].max()]   # lowest point of the axis inside the outer circle = bottom contact
J = axis_pt(s_lo)
def to_st(px, py): q = np.array([px, py]) - J; return [float(q @ left / Dpx), float(q @ up / Dpx)]
out = dict(note=__doc__, D_px=float(Dpx), contact_px=J.tolist(), fit_iou=float(iou_fit),
           outer=dict(c=to_st(xo, yo), r=float(ro / Dpx)), inner=dict(c=to_st(xi, yi), r=float(ri / Dpx)),
           ball=dict(c=to_st(bx, by), r=float(br / Dpx)),
           px=dict(outer=[xo, yo, ro], inner=[xi, yi, ri], ball=[bx, by, br]))
# horn tips = circle intersections
d_ = np.hypot(xi - xo, yi - yo); a_ = (ro ** 2 - ri ** 2 + d_ ** 2) / (2 * d_); h_ = np.sqrt(max(ro ** 2 - a_ ** 2, 0))
pm = np.array([xo, yo]) + a_ * (np.array([xi, yi]) - [xo, yo]) / d_; nrm = np.array([-(yi - yo), xi - xo]) / d_
out["tips"] = [to_st(*(pm + nrm * h_)), to_st(*(pm - nrm * h_))]
json.dump(out, open("a17w_moon_trace.json", "w"), indent=1)
print("fit IoU %.3f | outer c %s r %.2f D | inner c %s r %.2f D | ball c %s r %.2f D | tips %s" % (iou_fit, np.round(out["outer"]["c"], 2), out["outer"]["r"], np.round(out["inner"]["c"], 2), out["inner"]["r"], np.round(out["ball"]["c"], 2), out["ball"]["r"], np.round(out["tips"], 2)))
img = Image.open("../approved/wand_ref_owner.jpg").convert("RGB"); dr = ImageDraw.Draw(img)
for (cx, cy, r), col in (((xo, yo, ro), (0, 160, 255)), ((xi, yi, ri), (0, 220, 0)), ((bx, by, br), (255, 0, 255))):
    dr.ellipse((cx - r, cy - r, cx + r, cy + r), outline=col, width=1)
dr.line([tuple(axis_pt(400)), tuple(axis_pt(800))], fill=(0, 0, 0)); dr.ellipse((J[0] - 3, J[1] - 3, J[0] + 3, J[1] + 3), outline=(255, 0, 0))
cr = img.crop((60, 450, 320, 760)); cr.resize((cr.width * 3, cr.height * 3), Image.LANCZOS).save("renders/a17w_trace_overlay.png")
