"""krishna color_r1 (PROVEN P1): pause plan BEFORE colouring, every designed feature in the count.
Copied from seated_sweatshirt_mala/color_r1/plan_check.py (A), 6 colours.  Coarse labels = s2 labels + DESIGNED:
  eye whites (intake outline_uv) WHITE, irises (r 0.8 x opening; 0.58 x under 1.8 mm) BLACK, tilak GOLD (flat, forehead).
Variants: back panel green|yellow|skin; feather eye A (black centre) | B (+ blue centre, 7th colour).
Turn (Z) x tilt (X) scan with pause_plan.assign_heads_min_pauses + count_stops (4 heads, margin 0.3).
usage: plan_check.py [panel] [A|B] [tilts,..] [turns,..]   out: work/plan_<panel>_<feather>.json"""
import sys, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, job
import pause_plan as pp
from matplotlib.path import Path as MPath

panel = sys.argv[1] if len(sys.argv) > 1 else "green"
fv = sys.argv[2] if len(sys.argv) > 2 else "A"
BLUE = 6
z = job.load("base.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64)
L = np.load(job.W / f"labels_s2_{panel}.npy").astype(np.int64)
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
    op = mi[e]["opening_mm"] * sc
    iu, iv = np.array(mi[e]["iris_uv"]) * sc; r = (0.8 if op >= 1.8 else 0.58) * op
    iris = inside & (np.hypot(u - iu, v - iv) < r)
    L[iris] = job.BLACK
    design[e] = {"white_faces": int(inside.sum()), "iris_faces": int(iris.sum()), "white_z": [round(float(c[inside, 2].min()), 2), round(float(c[inside, 2].max()), 2)]}
eyemid = 0.5 * (np.array(mi["eye_l"]["iris_uv"]) + np.array(mi["eye_r"]["iris_uv"])) * sc
tc = eyemid + np.array([0.0, 0.75 * D])          # tilak: forehead centre (refined from the art in s4)
ti = front & (np.abs(u - tc[0]) < 2.5) & (np.abs(v - tc[1]) < 3.5)
L[ti] = job.GOLD; design["tilak_faces"] = int(ti.sum())
if fv == "B":
    fe = np.load(job.W / "feather_centre.npy") if (job.W / "feather_centre.npy").exists() and panel == "final" else (np.hypot(c[:, 0] - 6.5, (c[:, 2] - 117.0) / 1.25) < 3.0) & (c[:, 1] < 0) & (L == job.GREEN)
    L[fe] = BLUE; design["feather_blue_faces"] = int(fe.sum())
NK = 7
A = pp.face_area(V, F)
a = np.bincount(L, A, NK)
names = job.NAMES + ["blue"]
print("designed:", design)
res = {"panel": panel, "feather": fv, "design": design, "areas_mm2": {names[k]: round(float(a[k]), 1) for k in range(NK) if a[k] > 0},
       "grid": {}, "plans": []}
best = []
TILTS = [int(t) for t in sys.argv[3].split(",")] if len(sys.argv) > 3 else [0, -15, -30, -45]
TURNS = [int(t) for t in sys.argv[4].split(",")] if len(sys.argv) > 4 else list(range(-90, 91, 15))
for yaw in TURNS:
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
            best.append((s, abs(tilt + 45), abs(yaw), yaw, tilt, pl))
    print(f"turn {yaw:+4d}: " + "  ".join(row), flush=True)
best.sort(key=lambda b: (b[0], b[1], b[2]))
for want in ([b for b in best if b[3] == 0 and b[4] == -45][:1] + [b for b in best if b[3] == 0 and b[4] == 0][:1] + best[:1]):
    s, _, _, yaw, tilt, pl = want
    n, stops = pp.count_stops(pl)
    desc = [[(names[k], round(lo, 1), round(hi, 1)) for lo, hi, k in segs] for segs in pl]
    print(f"plan turn {yaw} tilt {tilt}: {n} stops at {[(round(a_, 2), round(b_, 2)) for a_, b_, _ in stops]}; heads {desc}")
    res["plans"].append({"turn": yaw, "tilt": tilt, "stops": n, "windows": [(round(a_, 2), round(b_, 2)) for a_, b_, _ in stops],
                         "heads": desc})
for tilt in (0, -45):
    Vt = pp.tilt(V, tilt); zf = Vt[F][:, :, 2]; lo, hi = zf.min(1), zf.max(1)
    crowd = []
    for b in np.arange(0, hi.max(), 1.0):
        k = (lo < b + 1.3) & (hi > b - 0.3); aa = np.bincount(L[k], A[k], NK)
        if (aa > 0.05).sum() > 4:
            crowd.append([float(b), [names[j] for j in range(NK) if aa[j] > 0.05]])
    res[f"turn0_tilt{tilt}_bands_over_4_colours"] = crowd
    r, _, _ = pp.slot_ranges(Vt, F, L)
    res[f"turn0_tilt{tilt}_ranges"] = {names[k]: {"z": r[k]["z"], "gaps": r[k]["gaps"]} for k in r}
    res[f"height_tilt{tilt}_mm"] = round(float(Vt[:, 2].max()), 2)
    print(f"tilt {tilt}: bands with > 4 colours: {len(crowd)}", crowd[:3], " ranges", {names[k]: (r[k]["z"], r[k]["gaps"][:4]) for k in r})
tag = "" if len(sys.argv) <= 3 else "_fine"
json.dump(res, open(job.W / f"plan_{panel}_{fv}{tag}.json", "w"), indent=1, default=float)
np.save(job.W / f"plan_labels_{panel}_{fv}.npy", L.astype(np.int8))
