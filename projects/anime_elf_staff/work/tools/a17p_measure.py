"""A17p: MEASURE the neck against the ref (owner a17o: "See how stick is joined to moon").
Ref = renders/ref_neck_crop_x4.png; ours = the staff alone rendered at the art angle (yaw -20) at the same px per shaft D.
Same code on both: per row the coloured run on the staff (sat > 55), centre line fitted through the cylinder rows,
width = 2 x (right edge - centre line) (the ref's left edge is mixed with the knot/ribbon), divided by the shaft width D
(red rows under the gold); height s above the gold/red junction in D along the slanted axis (rows / (D cos^2 a)).
Prints the feature table (ref | ours | %) and writes renders/a17p_neck_measure.png (profiles) + a17p_measure.json."""
import sys, json, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
from PIL import Image, ImageDraw
G = json.load(open("a2c_frame.json")); m, d = np.array(G["m"]), np.array(G["d"])

def measure(c, x_start, y_bot):
    c = c.astype(int); sat = c.max(-1) - c.min(-1); fg = (sat > 55) & (c[..., 0] > 60)
    red = (c[..., 1] / np.maximum(c[..., 0], 1) < 0.5) & (c[..., 0] > 80)   # gold G/R ~0.6-0.8, red shaft highlight 0.44
    rows = {}; x = x_start
    for y in range(y_bot, 150, -1):                        # track the run upward
        row = fg[y]; xs = [x + k for k in range(-12, 13) if 0 <= x + k < len(row) and row[x + k]]
        if not xs: continue
        x0 = min(xs, key=lambda q: abs(q - x)); a = b = x0
        while a > 0 and row[a - 1]: a -= 1
        while b < len(row) - 1 and row[b + 1]: b += 1
        rows[y] = (a, b, bool(red[y, (a + b) // 2]))
        if b - a < 200: x = (a + b) // 2
    ys = sorted(rows)
    # junction: lowest row (going up) where the centre stops being red for 6 rows
    yj = None
    for y in sorted(ys, reverse=True):
        if all((y - k) in rows and not rows[y - k][2] for k in range(6)): yj = y; break
    shaft = [rows[y][1] - rows[y][0] + 1 for y in ys if yj + 8 < y <= yj + 60 and rows[y][2]]
    Dh = float(np.median(shaft))
    cyl = [y for y in ys if yj - 2.6 * Dh < y < yj - 1.6 * Dh]
    k, b0 = np.polyfit(cyl, [(rows[y][0] + rows[y][1]) / 2 for y in cyl], 1)
    ca = np.cos(np.arctan(k)) ** 2
    prof = [((yj - y) / (Dh * ca), 2 * (rows[y][1] - (k * y + b0)) / Dh) for y in ys if y <= yj + 10 and rows[y][1] - rows[y][0] < 2.5 * Dh]
    return np.array(prof), dict(junction=yj, D_px=Dh, slope=k)

ref = np.asarray(Image.open("renders/ref_neck_crop_x4.png").convert("RGB"))
Pr, ir = measure(ref, 560, 870)
z = np.load(sys.argv[1] if len(sys.argv) > 1 else "staff_a17p.npz"); L = z["l"].astype(np.int16).copy()
lk = rv.Look(z["v"], z["f"], L)
moon_up = json.load(open("a17p_prof.json"))["moon_up"]
im, _ = lk.shot(m + 61.1 * d, 16.3, -20, 0, 760, mode="lit", Hh=880); im.save("renders/a17p_neck_artcam.png")
ours = np.asarray(im.convert("RGB"))
# start column for ours: the red shaft in the bottom row
a_ = ours[860].astype(int); rr = np.where((a_[:, 1] / np.maximum(a_[:, 0], 1) < 0.3) & (a_[:, 0] > 80))[0]
Po, io = measure(ours, int(np.median(rr)), 860)
FEAT = [("double band (peak)", 0.45, 1.37, "max"), ("plain cylinder", 1.6, 2.6, "med"), ("ring / taper", 2.87, 3.2, "max"),
        ("bead (peak)", 3.25, 3.55, "max"), ("groove", 3.56, 3.79, "min"), ("bell/cup under the moon", 3.8, 4.1, "max")]
def feat(P, a, b, how):
    s = (P[:, 0] >= a) & (P[:, 0] <= b); v = P[s, 1]
    return float(np.max(v) if how == "max" else np.min(v) if how == "min" else np.median(v)) if s.any() else float("nan")
def top(P):                                                # moon bottom: first s where the width jumps past 2.6 D
    s = P[P[:, 1] > 2.6, 0]; s = s[s > 2.0]; return float(s.min()) if len(s) else float("nan")
tab = []
for nm, a, b, how in FEAT:
    r_, o_ = feat(Pr, a, b, how), feat(Po, a, b, how); tab.append((nm + " width/D", r_, o_))
tab.append(("gold neck length (junction -> moon), D", top(Pr), top(Po)))
print("%-44s %6s %6s %6s" % ("feature", "ref", "ours", "%"))
for nm, r_, o_ in tab: print("%-44s %6.2f %6.2f %+5.0f%%" % (nm, r_, o_, 100 * (o_ - r_) / r_))
print("ref", ir, "ours", io)
json.dump(dict(table=tab, ref=Pr.tolist(), ours=Po.tolist(), ref_info=ir, ours_info={k: float(v) for k, v in io.items()}), open("a17p_measure.json", "w"))
# plot both profiles (s up, width right)
W_, H_ = 700, 760; pl = Image.new("RGB", (W_, H_), "white"); dr = ImageDraw.Draw(pl)
def X(w): return 60 + w * 220
def Y(s): return H_ - 40 - s * 150
for s_ in range(0, 5): dr.line((40, Y(s_), W_, Y(s_)), fill=(220, 220, 220)); dr.text((5, Y(s_) - 6), "%d D" % s_, fill=(0, 0, 0))
for w_ in (1, 1.5, 2): dr.line((X(w_), 0, X(w_), H_), fill=(220, 220, 220)); dr.text((X(w_) + 2, 5), "%.1f D" % w_, fill=(0, 0, 0))
for P, col in ((Pr, (200, 0, 0)), (Po, (0, 0, 200))):
    P = P[(P[:, 0] > -0.3) & (P[:, 0] < 4.6) & (P[:, 1] < 2.9)]; dr.line([(X(w), Y(s)) for s, w in P[np.argsort(P[:, 0])]], fill=col, width=2)
dr.text((X(2.0), Y(4.5)), "red = ref, blue = A17p", fill=(0, 0, 0)); pl.save("renders/a17p_neck_measure.png")
