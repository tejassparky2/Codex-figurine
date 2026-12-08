"""r1f face sweep (PROVEN B4 for the changed area): her face-frame views at 50 px/mm (and 100 px/mm), grey | before | after.
usage: face_sweep.py before.npz after.npz outdir"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "color_r1e"))
import r1e, rv, ffcam  # noqa
from r1d import FACE_VIEWS
a, b, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
za = r1e.load(a, "bride"); zb = r1e.load(b, "bride")
lka = rv.Look(za["V"], za["f"], za["l"]); lkb = rv.Look(zb["V"], zb["f"], zb["l"])
o, eu, ev, en, _ = r1e.frame("bride")
VIEWS = FACE_VIEWS + [(0, 60), (0, -60), (35, 35), (-35, 35), (35, -35), (-35, -35)]
for half, ab, tag in ((5.0, (0.0, 1.0), "50ppmm"), (2.5, (-4.1, 1.0), "L100ppmm"), (2.5, (4.1, 1.0), "R100ppmm")):
    rows = []
    for (y, e) in VIEWS:
        c = ffcam.cam(o, eu, ev, en, ab, half, 500, yaw=y, elev=e, fov_deg=4.0)
        rows.append(r1e.row([rv.label(ffcam.shot(lkb, c, mode="grey"), f"grey y{y} e{e}"),
                             rv.label(ffcam.shot(lka, c, mode="flat"), f"r1e y{y} e{e}"),
                             rv.label(ffcam.shot(lkb, c, mode="flat"), f"r1f y{y} e{e}")]))
    for k in range(0, len(rows), 5):
        r1e.col(rows[k:k + 5]).save(os.path.join(out, f"sweep_{tag}_{k // 5}.png"))
print("done")
