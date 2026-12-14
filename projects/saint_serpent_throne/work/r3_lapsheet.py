"""r3_lap_3x.jpg: lap hands left end, before (r2) | after (r3) | clay, at yaw 0 / +-35 / +-60 and from above; plus the
whole lap box at 1x before/after. usage: r3_lapsheet.py BEFORE.npz AFTER.npz OUT.jpg"""
import sys, numpy as np
sys.path.insert(0, "tools"); import rv, pal
rv.GREY = 7
zb, za = np.load(sys.argv[1]), np.load(sys.argv[2])
kb = rv.Look(zb["v"], zb["f"], zb["l"].astype(np.int16), pal.PREVIEW_HEX)
ka = rv.Look(za["v"], za["f"], za["l"].astype(np.int16), pal.PREVIEW_HEX)
t = []
for c, half, views in (([-6, -16, 55], 5.0, ((0, 0), (35, 0), (-35, 0), (60, 0), (-60, 0), (0, 45))), ([1, -14, 54], 13.0, ((0, 0), (0, 40)))):
    for y, el in views:
        t.append(rv.label(kb.shot(c, half, y, el, 400, mode="lit")[0], f"r2 BEFORE yaw {y} el {el} ({'3x' if half < 6 else '1x'})"))
        t.append(rv.label(ka.shot(c, half, y, el, 400, mode="lit")[0], f"r3 AFTER yaw {y} el {el}"))
        t.append(rv.label(ka.shot(c, half, y, el, 400, mode="grey")[0], "clay"))
rv.grid(t, 6).save(sys.argv[3], quality=92)
