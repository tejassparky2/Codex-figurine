"""r1g crops: grey | r1f | r1g | owner reference, her face frame, yaw 0 / +-35 / +-60 and 35 above / below.
  <out>_both_*.png : both eyes + brows, 50 px/mm (half 7.5 mm, 750 px)
  <out>_L.png, <out>_R.png : one eye + brow at 100 px/mm (half 3.2 mm)
The reference (approved/eye_ref/ref_bride_eyes.png, local only) is placed on the face frame by the two iris centres
(similarity), shown only next to the yaw-0 rows (it is a front view).
usage: mid_crops.py r1f.npz r1g.npz design.json out_prefix"""
import sys, os, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "color_r1e"))
import r1e, rv, ffcam  # noqa
REF = os.path.join(H, "..", "approved", "eye_ref", "ref_bride_eyes.png")
REF_EYES = np.array(((255.0, 294.0), (840.0, 266.0)))
pa, pb, dj, out = sys.argv[1:5]
d = json.load(open(dj))
Q0 = np.array([d["eyes"]["l"]["iris_centre_ab"], d["eyes"]["r"]["iris_centre_ab"]])
ref = np.asarray(Image.open(REF).convert("RGB")).astype(float)
za = complex(*(Q0[1] - Q0[0])); zx = complex(REF_EYES[1, 0] - REF_EYES[0, 0], -(REF_EYES[1, 1] - REF_EYES[0, 1])); kz = zx / za


def ref_tile(ab, half, W):
    s = 2 * half / W
    jj, ii = np.meshgrid(np.arange(W), np.arange(W))
    A = ab[0] - half + (jj + 0.5) * s; B = ab[1] + half - (ii + 0.5) * s
    px = kz * ((A - Q0[0, 0]) + 1j * (B - Q0[0, 1]))
    X = REF_EYES[0, 0] + px.real; Y = REF_EYES[0, 1] - px.imag
    im = np.stack([ndi.map_coordinates(ref[..., c], [Y.ravel(), X.ravel()], order=1, cval=255).reshape(W, W) for c in range(3)], -1)
    return Image.fromarray(im.astype(np.uint8))


za_ = r1e.load(pa, "bride"); zb_ = r1e.load(pb, "bride")
lka = rv.Look(za_["V"], za_["f"], za_["l"]); lkb = rv.Look(zb_["V"], zb_["f"], zb_["l"])
o, eu, ev, en, _ = r1e.frame("bride")
VIEWS = [(0, 0), (35, 0), (-35, 0), (60, 0), (-60, 0), (0, 35), (0, -35)]
for tag, ab, half, W in (("both", (0.0, 1.0), 7.5, 750), ("L", (-4.6, 1.0), 3.2, 640), ("R", (4.4, 1.0), 3.2, 640)):
    rows = []
    for (y, e) in VIEWS:
        c = ffcam.cam(o, eu, ev, en, ab, half, W, yaw=y, elev=e, fov_deg=4.0)
        t = [rv.label(ffcam.shot(lkb, c, mode="grey"), f"grey y{y:+d} e{e:+d}"),
             rv.label(ffcam.shot(lka, c, mode="flat"), f"r1f y{y:+d} e{e:+d}"),
             rv.label(ffcam.shot(lkb, c, mode="flat"), f"r1g y{y:+d} e{e:+d}")]
        t.append(rv.label(ref_tile(ab, half, W), "owner reference (front)") if (y, e) == (0, 0) else Image.new("RGB", (W, W), (255, 255, 255)))
        rows.append(r1e.row(t))
    if tag == "both":
        r1e.col(rows[:4]).save(f"{out}_both_0.png"); r1e.col(rows[4:]).save(f"{out}_both_1.png")
    else:
        r1e.col(rows).save(f"{out}_{tag}.png")
print("crops done")
