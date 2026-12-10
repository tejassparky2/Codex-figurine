"""A17y (owner: "Red ball to close"): gaps between the ball and the moon's inner edge, ART vs OURS, along rays from the ball
centre in the stick frame (u + = viewer's left, v up, mm, origin = bottom contact). Art: first raw-gold pixel beyond the ball
edge (0 where the ball covers the gold). Ours: same ray against the a17x smoothed outline. Also the sink of the ball below
the inner arc (art: inner circle fitted to the VISIBLE inner-edge pixels only). -> a17y_ball.json"""
import json, sys, numpy as np
from PIL import Image
from scipy import ndimage
from matplotlib.path import Path
T = json.load(open("a17w_moon_trace.json")); OL = json.load(open("a17w_moon_outline.json")); D = 4.5
im = np.asarray(Image.open("../approved/wand_ref_owner.jpg").convert("RGB")).astype(int); R, G, B = im[..., 0], im[..., 1], im[..., 2]
red = (R > 100) & (G < 90) & (R - G > 70); gold = (R - B > 45) & (G > 50) & (R > 90) & ~red & (G > 0.55 * R) & (B < 0.55 * R)   # A17y: no red/white antialias halo
gold = ndimage.binary_opening(gold, iterations=1)
k = 7 / 30; ad = np.array([k, 1.0]); ad /= np.linalg.norm(ad); up = -ad; left = np.array([-1.0, k]); left /= np.linalg.norm(left)
J = np.array(T["contact_px"]); Dpx = T["D_px"]; pxmm = Dpx / D
to_px = lambda u, v: J + left * u * pxmm + up * v * pxmm
bu, bv = OL["ball_uv_mm"]; br = OL["ball_r_mm"]
ANG = {"left": 180, "up-left": 135, "left-up20": 160, "left-down20": 200, "down-left": 225, "down": 270, "down-right": 315, "right": 0}   # angle in (u, v) with u+ = viewer's left... see below
def dir_(a): a = np.radians(a); return np.array([-np.cos(a), np.sin(a)])      # 0 = viewer's RIGHT (u-), 180 = viewer's left (u+)
def gap_art(a):
    dd = dir_(a)
    for s in np.arange(-1.5, 8, 0.05):
        if s < 0 and not gold[tuple(np.round(to_px(*(np.array([bu, bv]) + dd * (br + s))))[::-1].astype(int))]: continue
        x, y = to_px(*(np.array([bu, bv]) + dd * (br + s))); x, y = int(round(x)), int(round(y))
        if gold[y, x]: return float(s)
    return None
def gap_ours(poly, c, r, a):
    dd = dir_(a); pth = Path(poly)
    for s in np.arange(-2, 8, 0.02):
        if pth.contains_point(np.array(c) + dd * (r + s)): return float(s)
    return None
art = {n: gap_art(a) for n, a in ANG.items()}
F = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "a17x_frame.json")); poly = np.array(F["moon_poly"]); O = np.array(T["outer"]["c"]) * D
ours_c = np.array(F["ball2d"]) + O; ours = {n: gap_ours(poly + O, ours_c, F["R_ORB"], a) for n, a in ANG.items()}
# sink: visible inner-edge pixels (gold with background just inside the hollow), circle fit, then the ball's depth below it
print(json.dumps(dict(art=art, ours=ours, ball_art=[bu, bv, br], ball_ours=[*ours_c.tolist(), F["R_ORB"]]), indent=0))
json.dump(dict(note=__doc__, art_gap_mm=art, ours_gap_mm=ours, ball_art_uvr=[bu, bv, br], ball_ours_uvr=[*ours_c.tolist(), F["R_ORB"]]), open(sys.argv[2] if len(sys.argv) > 2 else "a17y_ball.json", "w"), indent=1)
