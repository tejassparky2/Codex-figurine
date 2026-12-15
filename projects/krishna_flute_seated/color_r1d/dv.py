"""r1d look helper: python dv.py MESH.npz OUT.jpg [clay]  -> chin + brow-tail close-ups (paint, and clay = all skin)
views: chin yaw 0/-35/+35, brows yaw +60/+90/-60/-90"""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r, rv
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
o, U, FY = r.O, r.EV, r.h["yaw"]
lk = rv.Look(V, F, L); clay = len(sys.argv) > 3
pc = o - U * 11.0; pf = o - U * 2.0; pb = o + U * 1.5
views = [("chin y0", pc, 8, 0, -10), ("chin y-35", pc, 8, -35, -10), ("chin y+35", pc, 8, 35, -10),
         ("brow y+60", pb, 7, 60, 0), ("brow y+90", pb, 7, 90, 0), ("brow y-60", pb, 7, -60, 0), ("brow y-90", pb, 7, -90, 0)]
tiles = []
for nm, p, hh, y, el in views:
    lk.set_labels(L); tiles.append(rv.label(lk.shot(p, hh, FY + y, el, 600, mode="lit")[0], nm))
    if clay:
        lk.set_labels(np.zeros_like(L)); tiles.append(rv.label(lk.shot(p, hh, FY + y, el, 600, mode="lit")[0], nm + " clay"))
rv.grid(tiles, 4 if clay else 4).convert("RGB").save(sys.argv[2], quality=88)
print("ok", sys.argv[2])
