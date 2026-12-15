"""READY-2 before/after renders (lit, filament colours): feather and hem fold at yaw 0 / +35 / -35 (r1h | READY-2,
pixel difference counted on the true-colour renders) and a view that shows the added material in CYAN (feather: back,
yaw 180; hem: from below the plate edge, elev -60).  -> renders/READY2_strength.jpg + ready2/render_diff.json"""
import sys, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r, rv
from PIL import Image
from pathlib import Path
a = np.load("color_r1h/work/krishna_r1h.npz"); b = np.load(sys.argv[1])
la = rv.Look(a["v"].astype(float), a["f"].astype(np.int64), a["l"].astype(np.int16))
Lb = b["l"].astype(np.int16); lb = rv.Look(b["v"].astype(float), b["f"].astype(np.int64), Lb)
Lc = Lb.copy(); Lc[b["new"]] = 9; lc = rv.Look(b["v"].astype(float), b["f"].astype(np.int64), Lc)
W = 420; rows = []; diff = {}
for name, p, half, views in (("feather", np.array([6.0, -3.0, 119.0]), 13.0, [(0, 0), (35, 0), (-35, 0)]),
                              ("hem fold", np.array([-44.5, -18.0, 2.0]), 6.5, [(0, 0), (35, 0), (-35, 0)])):
    tiles = []
    for yaw, el in views:
        ia = la.shot(p, half, yaw, el, W, mode="lit")[0].convert("RGB"); ib = lb.shot(p, half, yaw, el, W, mode="lit")[0].convert("RGB")
        d = int((np.abs(np.asarray(ia, int) - np.asarray(ib, int)).sum(2) > 24).sum()); diff[f"{name} yaw{yaw:+d}"] = d
        tiles += [rv.label(ia, f"{name} r1h yaw{yaw:+d}"), rv.label(ib, f"READY-2 yaw{yaw:+d}: {d} px differ")]
    cyaw, cel = (180, 0) if name == "feather" else (0, -60)
    tiles += [rv.label(la.shot(p, half, cyaw, cel, W, mode="lit")[0].convert("RGB"), f"r1h {'back' if cyaw else 'below'}"),
              rv.label(lc.shot(p, half, cyaw, cel, W, mode="lit")[0].convert("RGB"), f"READY-2 {'back' if cyaw else 'below'}: added = cyan")]
    rows.append(tiles)
tw, th = rows[0][0].size
sheet = Image.new("RGB", (tw * 8, th * 2), "white")
for i, row in enumerate(rows):
    for j, t in enumerate(row): sheet.paste(t, (j * tw, i * th))
Path("renders").mkdir(exist_ok=True); sheet.save("renders/READY2_strength.jpg", quality=90)
json.dump(diff, open("ready2/render_diff.json", "w"), indent=1); print(diff)
