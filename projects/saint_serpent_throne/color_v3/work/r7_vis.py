"""r7: visibility of the saint's stray coil black (black below z 108 outside the loops z 44-68) in the 3-part assembly,
split into FRONT views (yaw -90..90, el -15..45) and the rest (back, top).  usage: r7_vis.py SAINT PART1 POT"""
import sys, json
import numpy as np
sys.path[:0] = ["tools", "../../../../scripts"]; import rv, pal, meshops
Z = [np.load(p) for p in sys.argv[1:4]]
Vs, Fs, Ls = [], [], []; off = 0
for z in Z:
    keep = ~z["cap"].astype(bool); f = z["f"].astype(np.int64)
    Vs.append(z["v"]); Fs.append(f + off); Ls.append(z["l"].astype(np.int64)); off += len(z["v"])
V = np.vstack(Vs); F = np.vstack(Fs); L = np.concatenate(Ls); ns = len(Z[0]["f"])
lk = rv.Look(V, F, L, pal.PREVIEW_HEX); c = (V.min(0) + V.max(0)) / 2
def seen_of(views):
    s = np.zeros(len(F), np.int32)
    for y, e in views:
        ids, _ = lk.ids(c, 80, y, e, 900, 1300); ids = np.asarray(ids).ravel(); ids = ids[(ids >= 0) & (ids < len(F))]; np.add.at(s, ids, 1)
    return s
front = seen_of([(y, e) for y in range(-90, 91, 15) for e in (-15, 0, 20, 45)])
rest = seen_of([(y, e) for y in range(105, 256, 15) for e in (0, 30)] + [(y, 70) for y in range(0, 360, 30)])
front_all, rest_all = front, rest; front = front[:ns]; rest = rest[:ns]
np.save("r7_seen_front_p1.npy", front_all[ns:ns + len(Z[1]["f"])])
z = Z[0]; Fs0 = z["f"].astype(np.int64); cc = z["v"][Fs0].mean(1); ar = meshops.face_areas(z["v"], Fs0); l = z["l"]; cap = z["cap"].astype(bool)
blk = (l == pal.BLACK) & ~cap; loops = blk & (cc[:, 2] > 44) & (cc[:, 2] < 68); stray = blk & (cc[:, 2] < 108) & ~loops
np.save("r7_seen_front.npy", front); np.save("r7_seen_rest.npy", rest)
print(json.dumps({"stray_mm2": round(float(ar[stray].sum()), 2), "front_visible_mm2": round(float(ar[stray & (front > 0)].sum()), 2),
                  "back_or_top_only_mm2": round(float(ar[stray & (front == 0) & (rest > 0)].sum()), 2), "hidden_mm2": round(float(ar[stray & (front == 0) & (rest == 0)].sum()), 2),
                  "front_visible_where": [np.round(cc[stray & (front > 0)].min(0), 1).tolist(), np.round(cc[stray & (front > 0)].max(0), 1).tolist()] if (stray & (front > 0)).any() else None}))
