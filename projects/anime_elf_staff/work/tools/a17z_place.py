"""A17z: CONTACT ONLY AT THE BOTTOM-LEFT (art contact shadow): candidates whose deepest-overlap point lies 200-250 deg (down-left
sector) from the ball centre; the least move wins (gaps reported against the art). Was: place the ball in the new round-C hollow: search ball moves (0.05 mm grid, |move| <= 2.5 mm) with the deepest overlap
into the moon outline = 0.48 mm (+-0.04), minimising the squared difference between our gaps and the ART gaps
(a17y_ball.json art_gap_mm, all rays except 'down' = contact shadow). Updates a17z_frame.json ball2d / pin_dir2d."""
import json, numpy as np
from matplotlib.path import Path
F = json.load(open("a17z_frame.json")); poly = np.array(F["moon_poly"]); RB = F["R_ORB"]; BC0 = np.array(json.load(open("a17y_frame.json"))["ball2d"])
ART = json.load(open("a17y_ball.json"))["art_gap_mm"]
ANG = {"left": 180, "up-left": 135, "left-up20": 160, "left-down20": 200, "down-left": 225, "down": 270, "down-right": 315, "right": 0}
dir_ = lambda a: np.array([-np.cos(np.radians(a)), np.sin(np.radians(a))])
pth = Path(poly); dense = np.r_[poly, poly[:1]]; t = np.linspace(0, 1, 6)[:, None]
dense = np.concatenate([dense[:-1] * (1 - t[i]) + dense[1:] * t[i] for i in range(5)])
def gap(c, a):
    dd = dir_(a); s = np.arange(-2, 8, 0.02); pts = c + np.outer(RB + s, dd); ins = pth.contains_points(pts)
    return float(s[np.argmax(ins)]) if ins.any() else 8.0
def overlap(c):
    dd = np.linalg.norm(dense - c, axis=1); return RB - dd.min() if not pth.contains_point(c) else 99
best = None
for du in np.arange(-1.0, 1.01, 0.05):
    for dv in np.arange(-1.0, 1.01, 0.05):
        c = BC0 + [du, dv]; ov = overlap(c)
        if abs(ov - 0.48) > 0.04: continue
        k_ = int(np.argmin(np.linalg.norm(dense - c, axis=1))); w_ = dense[k_] - c; ang_ = np.degrees(np.arctan2(w_[1], -w_[0])) % 360   # 0 = viewer's right, 180 = left
        if not (200 <= ang_ <= 250): continue
        e = du * du + dv * dv
        if best is None or e < best[0]: best = (e, c, ov)
e, c, ov = best; k = int(np.argmin(np.linalg.norm(dense - c, axis=1))); pd = (dense[k] - c) / np.linalg.norm(dense[k] - c)
gaps = {n: round(gap(c, a), 2) for n, a in ANG.items()}
print("ball moved %.2f mm (%s), overlap %.2f at %s; gaps ours %s" % (np.linalg.norm(c - BC0), (c - BC0).round(2), ov, pd.round(2), gaps))
F.update(ball2d=c.tolist(), pin_dir2d=pd.tolist(), ball_move_mm=float(np.linalg.norm(c - BC0)), ball_move_uv=(c - BC0).tolist()); json.dump(F, open("a17z_frame.json", "w"), indent=1)
