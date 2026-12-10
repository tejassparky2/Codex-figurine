"""A17m: trace the gold neck silhouette from the owner's ref (approved/wand_ref_owner.jpg) -> (r, t) profile for the wand lathe.
Neck rows 77-163 of the crop (moon base -> red shaft), axis slanted ~13 deg; width per row perpendicular to the axis, smoothed.
Radius scaled so the plain cylinder (rows 113-128) = r 2.6; heights compressed to our neck span t 49.85 -> 67.5 (ref neck is
~16 % longer at that radius scale; compressing keeps the staff length and the shaft start). -> work/a17m_neck_trace.json"""
import json, numpy as np
from PIL import Image
im = np.asarray(Image.open("approved/wand_ref_owner.jpg").convert("RGB")).astype(int)
c = im[600:830, 110:290]; R, G, B = c[..., 0], c[..., 1], c[..., 2]
gold = (R - B > 45) & (G > 50) & (R > 90) & ~((R > 110) & (G < 75) & (R - G > 80))
cx = lambda y: 103 + (y - 111) * 7 / 30
Y0, Y1 = 77, 163; W = []
for y in range(Y0, Y1 + 1):
    x = int(round(cx(y))); cand = [x + k for k in (0, -1, 1, -2, 2, -3, 3) if gold[y, x + k]]
    if not cand: W.append(np.nan); continue
    x = cand[0]; a = b = x
    while gold[y, a - 1]: a -= 1
    while gold[y, b + 1]: b += 1
    W.append(b - a + 1)
W = np.array(W, float); bad = ~np.isfinite(W)
W[83 - Y0:85 - Y0] = np.nan                                    # rows 83-84: strap shadow over the neck edge (noise)
ok = np.isfinite(W); W = np.interp(np.arange(len(W)), np.where(ok)[0], W[ok])
W = np.convolve(np.pad(W, 1, mode="edge"), np.ones(3) / 3, "valid")    # light smoothing (keeps the grooves)
r = W * 2.6 / np.median(W[113 - Y0:129 - Y0]) * np.cos(np.radians(0))  # width ratio (the slant cancels in the ratio)
t = 67.0 - (np.arange(len(W))) * (67.0 - 49.85) / (len(W) - 1)        # row 77 -> t 67.0 (rounded top added above), row 163 -> 49.85
prof = [(round(float(a), 3), round(float(b), 3)) for a, b in zip(r[::-1], t[::-1])]
json.dump(dict(profile_bottom_up=prof, rows=[Y0, Y1], cyl_rows=[113, 128], note=__doc__), open("work/a17m_neck_trace.json", "w"), indent=0)
for a, b in prof[::4]: print("t %.2f r %.2f" % (b, a))
