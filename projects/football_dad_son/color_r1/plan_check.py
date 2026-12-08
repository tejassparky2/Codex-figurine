"""color_r1 step 0 (PROVEN P1): pause plan FIRST, on coarse designed labels of the whole one-piece model.
Coarse labels = s1 texture labels + DESIGNED: dad eye whites (intake outline x 0.9, white), boy's mouth: everything
orange/red in the mouth box -> white (one teeth crescent; conservative: the whole mouth white for the count), boy watch
orange (texture red -> orange already), dad watch black (texture).  Then a turn (Z) x tilt (X) scan with
assign_heads_min_pauses + count_stops (margin 0.3, min gap 1.0, 4 heads), p' = p @ Rz(turn) then tilt (tilt_project
--turn convention).  usage: plan_check.py [tilts] -> plan_check.json, work/plan_labels.npz"""
import sys, json
sys.path.insert(0, "projects/football_dad_son/color_r1")
import numpy as np, job
import pause_plan as pp
from matplotlib.path import Path as MPath

V, F, rgb = job.base(); L = np.load(job.H / "work/labels_s1.npy").astype(int); c = V[F].mean(1)
HD = job.heads(); h = HD["person1"]
d = c - h["origin"]; uv = np.stack([d @ h["right"], d @ h["up"]], 1); dn = d @ h["normal"]
design = {}
for e in ("eye_l", "eye_r"):
    ol = np.array(h[e]["outline_uv"]); cen = ol.mean(0); ol = cen + 0.9 * (ol - cen)
    m = MPath(ol).contains_points(uv) & (np.abs(dn) < 4)
    L[m & (L != job.BLACK)] = job.WHITE; design[e] = int(m.sum())
# boy mouth box (texture: open smile, teeth + red lips -> orange in s1)
mb = (c[:, 0] > 18) & (c[:, 0] < 34) & (c[:, 2] > 121) & (c[:, 2] < 131) & (c[:, 1] < -28)
m = mb & np.isin(L, [job.ORANGE, job.WHITE])
L[m] = job.WHITE; design["boy_mouth_white"] = int(m.sum())
print("design", design, "boy mouth z", c[m, 2].min().round(2) if m.any() else None, c[m, 2].max().round(2) if m.any() else None)
np.savez_compressed(job.H / "work/plan_labels.npz", v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.int8))
N = job.NAMES
TILTS = [int(t) for t in sys.argv[1].split(",")] if len(sys.argv) > 1 else [0, -15, -30, -45]
res = {"design": design, "grid": {}, "plans": []}
best = []
for yaw in range(-90, 91, 15):
    cz, sz = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    Vy = V @ np.array([[cz, sz, 0], [-sz, cz, 0], [0, 0, 1]])
    row = []
    for tilt in TILTS:
        Vt = pp.tilt(Vy, tilt)
        r, _, _ = pp.slot_ranges(Vt, F, L)
        pl = pp.assign_heads_min_pauses(r, 4, 0.3, node_cap=20000)
        s = None if pl is None else pp.count_stops(pl)[0]
        row.append(f"{tilt:+d}:{'-' if s is None else s}")
        res["grid"][f"{yaw},{tilt}"] = s
        if s is not None:
            best.append((s, yaw, tilt, pl))
    print(f"turn {yaw:+4d}: " + "  ".join(row), flush=True)
best.sort(key=lambda b: (b[0] > 2, abs(b[2] + 45), b[0], abs(b[1])))
for s, yaw, tilt, pl in best[:4]:
    n, stops = pp.count_stops(pl)
    desc = [[(N[k], round(lo, 1), round(hi, 1)) for lo, hi, k in segs] for segs in pl]
    print(f"plan turn {yaw} tilt {tilt}: {n} stops {[(round(a, 2), round(b, 2)) for a, b, _ in stops]}")
    for i, dd in enumerate(desc):
        print(f"   head {i + 1}: {dd}")
    res["plans"].append({"turn": yaw, "tilt": tilt, "stops": n, "windows": [(round(a, 2), round(b, 2)) for a, b, _ in stops], "heads": desc})
json.dump(res, open(job.H / "plan_check.json", "w"), indent=1)
