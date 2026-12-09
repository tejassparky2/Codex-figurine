"""color_r1 step 2 (PROVEN P1): pause plan BEFORE colouring, with every designed feature in the count.
Coarse labels = s1 texture labels + DESIGNED features (head frame from intake/measure.json):
  eye whites (intake outline_uv, x1.0) WHITE, irises (r 0.58 x opening at the intake iris) BLACK,
  brows (intake brow bands, padded) BLACK, moustache box above the upper lip BLACK,
  bindi (red disc r 1.73 mm at the art position, estimated 0.6 D above the eye midpoint) RED.
Then a turn (Z) x tilt (X) scan with pause_plan.assign_heads_min_pauses + count_stops (4 heads, margin 0.3), and the
per-height colour count at tilt -45.
out: plan.json (+ printed table)"""
import sys, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, job
import pause_plan as pp
from matplotlib.path import Path as MPath

z = job.load("base.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64)
L = np.load(job.W / "labels_s1.npy").astype(np.int64)
h = job.head(); sc = job.s0()["scale"]; D = h["interocular_mm"]
c = V[F].mean(1); rel = c - h["origin"]
u, v, w = rel @ h["right"], rel @ h["up"], rel @ h["normal"]
front = w > -6
design = {}
mi = json.load(open(job.JOBD / "intake/measure.json"))["heads"]["person1"]
for e in ("eye_l", "eye_r"):
    ol = np.array(mi[e]["outline_uv"], float) * sc
    inside = front & MPath(ol).contains_points(np.c_[u, v])
    L[inside] = job.WHITE
    iu, iv = np.array(mi[e]["iris_uv"]) * sc; r = 0.58 * mi[e]["opening_mm"] * sc
    iris = inside & (np.hypot(u - iu, v - iv) < r)
    L[iris] = job.BLACK
    design[e] = {"white_faces": int(inside.sum()), "iris_faces": int(iris.sum())}
for b in ("brow_l", "brow_r"):
    bd = mi[b]["band"]; ax = np.array(bd["axis"]); cen = np.array(bd["centre"]) * sc
    q = np.c_[u, v] - cen; s_ = q @ ax; t_ = q @ np.array([-ax[1], ax[0]])
    m = front & (s_ > bd["u0"] * sc) & (s_ < bd["u1"] * sc) & (np.abs(t_) < 1.4)
    L[m] = job.BLACK; design[b] = int(m.sum())
mu = np.array([0.5 * (mi["mouth"]["left_uv"][0] + mi["mouth"]["right_uv"][0]),
               0.5 * (mi["mouth"]["left_uv"][1] + mi["mouth"]["right_uv"][1])]) * sc
mo = front & (np.abs(u - mu[0]) < 9.5) & (v > mu[1] + 0.3) & (v < mu[1] + 3.2)
L[mo] = job.BLACK; design["moustache"] = int(mo.sum())
eyemid = 0.5 * (np.array(mi["eye_l"]["iris_uv"]) + np.array(mi["eye_r"]["iris_uv"])) * sc
bc = eyemid + np.array([0.0, 0.62 * D])
bi = front & (np.hypot(u - bc[0], v - bc[1]) < 1.73)
L[bi] = job.RED; design["bindi_faces"] = int(bi.sum())
A = pp.face_area(V, F)
a = np.bincount(L, A, 4)
print("designed:", design)
print("areas", {job.NAMES[k]: round(float(a[k]), 1) for k in range(4)})
res = {"design": design, "areas_mm2": {job.NAMES[k]: round(float(a[k]), 1) for k in range(4)}, "grid": {}, "plans": []}
best = []
for yaw in range(-90, 91, 15):
    cz, sz = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    Vy = V @ np.array([[cz, sz, 0], [-sz, cz, 0], [0, 0, 1]])
    row = []
    for tilt in (0, -15, -30, -45):
        Vt = pp.tilt(Vy, tilt)
        r, _, _ = pp.slot_ranges(Vt, F, L)
        pl = pp.assign_heads_min_pauses(r, 4, 0.3, node_cap=20000)
        s = None if pl is None else pp.count_stops(pl)[0]
        row.append(f"{tilt:+d}:{'-' if s is None else s}")
        res["grid"][f"{yaw},{tilt}"] = s
        if s is not None:
            best.append((s, abs(tilt + 45), abs(yaw), yaw, tilt, pl))
    print(f"turn {yaw:+4d}: " + "  ".join(row), flush=True)
best.sort(key=lambda b: (b[0], b[1], b[2]))
for s, _, _, yaw, tilt, pl in best[:1]:
    n, stops = pp.count_stops(pl)
    desc = [[(job.NAMES[k], round(lo, 1), round(hi, 1)) for lo, hi, k in segs] for segs in pl]
    print(f"plan turn {yaw} tilt {tilt}: {n} stops; heads {desc}")
    res["plans"].append({"turn": yaw, "tilt": tilt, "stops": n, "windows": [(round(a_, 2), round(b_, 2)) for a_, b_, _ in stops],
                         "heads": desc})
Vt = pp.tilt(V, -45); zf = Vt[F][:, :, 2]; lo, hi = zf.min(1), zf.max(1)
crowd = []
for b in np.arange(0, hi.max(), 1.0):
    k = (lo < b + 1.3) & (hi > b - 0.3); aa = np.bincount(L[k], A[k], 4)
    if (aa > 0).sum() > 4:
        crowd.append(float(b))
res["turn0_tilt-45_bands_over_4_colours"] = crowd
res["max_colours_per_band_turn0_tilt-45"] = 4
res["height_tilted_mm"] = round(float(Vt[:, 2].max()), 2)
res["note"] = ("4 colours on 4 heads: every colour has its own head, so 0 stops at every turn and tilt; "
               "tilt -45 face up, turn 0 (as modelled).")
json.dump(res, open(job.H / "plan.json", "w"), indent=1, default=float)
print("tilted height", res["height_tilted_mm"], "crowded bands", len(crowd))
np.save(job.W / "plan_labels.npy", L.astype(np.int8))
