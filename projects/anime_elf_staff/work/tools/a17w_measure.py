"""A17w fixes (coordinator): ours rendered at the ref's px per D (auto re-scaled), the same gold/red join rule on both
images, centre line fitted on the cylinder rows only (narrow width plateau), features found from the profile, not fixed windows.
A17p: MEASURE the neck against the ref (owner a17o: "See how stick is joined to moon").
Ref = renders/ref_neck_crop_x4.png; ours = the staff alone rendered at the art angle (yaw -20) at the same px per shaft D.
Same code on both: per row the coloured run on the staff (sat > 55), centre line fitted through the cylinder rows,
width = 2 x (right edge - centre line) (the ref's left edge is mixed with the knot/ribbon), divided by the shaft width D
(red rows under the gold); height s above the gold/red junction in D along the slanted axis (rows / (D cos^2 a)).
Prints the feature table (ref | ours | %) and writes renders/a17w_neck_measure.png (profiles) + a17w_measure.json."""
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
    cand = [y for y in ys if yj - 3.4 * Dh < y < yj - 0.9 * Dh]
    wf = np.array([rows[y][1] - rows[y][0] + 1 for y in cand]); wmin = np.percentile(wf, 15)
    cyl = [y for y, w in zip(cand, wf) if w < wmin * 1.06]                     # cylinder rows only: the narrow plateau
    k, b0 = np.polyfit(cyl, [(rows[y][0] + rows[y][1]) / 2 for y in cyl], 1)
    ca = np.cos(np.arctan(k)) ** 2
    def wid(y):                      # full run width; 2 x right half only where the left edge is polluted (knot/ribbon): same rule on both images
        full = rows[y][1] - rows[y][0] + 1; half = 2 * (rows[y][1] - (k * y + b0))
        return (half if full - half > 0.15 * Dh else full) / Dh
    prof = [((yj - y) / (Dh * ca), wid(y)) for y in ys if y <= yj + 10 and rows[y][1] - rows[y][0] < 2.5 * Dh]
    return np.array(prof), dict(junction=yj, D_px=Dh, slope=float(k), cyl_rows=[min(cyl), max(cyl)], cyl_s=[(yj - max(cyl)) / (Dh * ca), (yj - min(cyl)) / (Dh * ca)])

ref = np.asarray(Image.open("renders/ref_neck_crop_x4.png").convert("RGB"))
Pr, ir = measure(ref, 560, 870)
z = np.load(sys.argv[1] if len(sys.argv) > 1 else "staff_a17w.npz"); L = z["l"].astype(np.int16).copy()
lk = rv.Look(z["v"], z["f"], L)
moon_up = json.load(open("a17w_prof.json"))["moon_up"]
HALF = 21.4
for it in range(3):                                         # render at the ref's px per D
    im, _ = lk.shot(m + 63.0 * d, HALF, -20, 0, 760, mode="lit", Hh=880); ours = np.asarray(im.convert("RGB"))
    a_ = ours[860].astype(int); rr = np.where((a_[:, 1] / np.maximum(a_[:, 0], 1) < 0.5) & (a_[:, 0] > 80))[0]
    Po, io = measure(ours, int(np.median(rr)), 860); print("render half %.2f -> D %.1f px (ref %.1f)" % (HALF, io["D_px"], ir["D_px"]))
    if abs(io["D_px"] / ir["D_px"] - 1) < 0.03: break
    HALF *= io["D_px"] / ir["D_px"]
im.save("renders/a17w_neck_artcam.png")
def feats(P, info):
    c0, c1 = info["cyl_s"]; S, Wd = P[:, 0], P[:, 1]
    def mx(a, b): q = (S >= a) & (S <= b); return (float(Wd[q].max()), float(S[q][np.argmax(Wd[q])])) if q.any() else (np.nan, np.nan)
    def mn(a, b): q = (S >= a) & (S <= b); return (float(Wd[q].min()), float(S[q][np.argmin(Wd[q])])) if q.any() else (np.nan, np.nan)
    ms = S[(Wd > 2.3) & (S > c1)]; moon = float(ms.min()) if len(ms) else np.nan
    q = (S >= c0) & (S <= c1); cyl = float(np.median(Wd[q]))
    band, _ = mx(0.0, c0); bead, sb = mx(c1, c1 + 1.0); groove, sg = mn(sb, min(sb + 0.7, moon - 0.05)); cup, _ = mx(sg, moon - 0.02)
    return [("double band peak, width", band), ("double band + step, height", c0), ("plain cylinder, width", cyl), ("plain cylinder, length", c1 - c0),
            ("ring+bead peak, width", bead), ("bead peak height above cylinder", sb - c1), ("groove, width", groove), ("cup/bell under moon, width", cup),
            ("gold neck, join -> moon edge, length", moon)]
tab = [(a[0], a[1], b[1]) for a, b in zip(feats(Pr, ir), feats(Po, io))]
print("%-44s %6s %6s %6s" % ("feature", "ref", "ours", "%"))
for nm, r_, o_ in tab: print("%-44s %6.2f %6.2f %+5.0f%%" % (nm, r_, o_, 100 * (o_ - r_) / r_))
print("ref", ir, "ours", io)
json.dump(dict(table=tab, ref=Pr.tolist(), ours=Po.tolist(), ref_info=json.loads(json.dumps(ir, default=float)), ours_info=json.loads(json.dumps(io, default=float))), open("a17w_measure.json", "w"))
# plot both profiles (s up, width right)
W_, H_ = 700, 760; pl = Image.new("RGB", (W_, H_), "white"); dr = ImageDraw.Draw(pl)
def X(w): return 60 + w * 220
def Y(s): return H_ - 40 - s * 150
for s_ in range(0, 5): dr.line((40, Y(s_), W_, Y(s_)), fill=(220, 220, 220)); dr.text((5, Y(s_) - 6), "%d D" % s_, fill=(0, 0, 0))
for w_ in (1, 1.5, 2): dr.line((X(w_), 0, X(w_), H_), fill=(220, 220, 220)); dr.text((X(w_) + 2, 5), "%.1f D" % w_, fill=(0, 0, 0))
for P, col in ((Pr, (200, 0, 0)), (Po, (0, 0, 200))):
    P = P[(P[:, 0] > -0.3) & (P[:, 0] < 4.6) & (P[:, 1] < 2.9)]; dr.line([(X(w), Y(s)) for s, w in P[np.argsort(P[:, 0])]], fill=col, width=2)
dr.text((X(2.0), Y(4.5)), "red = ref, blue = A17w", fill=(0, 0, 0)); pl.save("renders/a17w_neck_measure.png")
