"""color_r1 step 0: early pause-plan check with the designed head features in the count (BRIEF "Print plan").
Coarse labels = rough texture labels + (his red back sleeve -> white; her crevice black/white below z 160 -> green,
as tools/person_plan.py) + DESIGNED: semi-real eye whites + irises (both), her bindi (red disc between the brows),
her sindoor (red streak in the parting at the hairline), her nath (gold beads on her LEFT nostril wing, as virtual
spheres so their height counts).  Then per person a turn (Z) x tilt (X) scan with assign_heads_min_pauses +
count_stops, and the per-height colour count at a few turns.
usage: plan_check.py [out.json] [--no bindi,sindoor,nath,eyes]"""
import sys, json, itertools
sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, job, rv
import pause_plan as pp
from matplotlib.path import Path as MPath
from scipy.spatial import cKDTree, ConvexHull

args = [a for a in sys.argv[1:] if not a.startswith("--")]
NO = set(sys.argv[sys.argv.index("--no") + 1].split(",")) if "--no" in sys.argv else set()
OUT = args[0] if args else "projects/couple_green_saree/color_r1/plan_check.json"
V, F, L = job.base(); P = job.person(); HD = job.heads()
L = L.copy(); c = V[F].mean(1)
nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
L[(P == 0) & (L == job.RED)] = job.WHITE
L[(P == 1) & np.isin(L, [job.WHITE, job.BLACK]) & (c[:, 2] < 160)] = job.GREEN
LK = rv.Look(V, F, np.zeros(len(F)))


def face_uv(h, sel):
    d = c[sel] - h["origin"]
    return np.stack([d @ h["right"], d @ h["up"], d @ h["normal"]], 1)


def visible(h, half=10.0, elev=0.0, up=-1.5):
    ids, _ = LK.ids(h["origin"] + up * h["up"], half, h["yaw"], elev, 1400)
    vis = np.zeros(len(F), bool); u = np.unique(ids); vis[u[u >= 0]] = True
    return vis


design = {}
for nm, who in (("bride", 1), ("groom", 0)):
    h = HD[nm]; vis = visible(h) & (P == who) & (nrm @ h["normal"] > 0.2)
    idx = np.flatnonzero(vis); uvw = face_uv(h, idx)
    if "eyes" not in NO:
        for e in ("eye_l", "eye_r"):
            if nm == "bride":
                ol = np.array(h[e]["outline_uv"]); cen = ol.mean(0); ol = cen + 0.85 * (ol - cen)
                iris = np.array(h[e]["iris_uv"]); hgt = 0.85 * h[e]["opening_mm"]
            else:     # glasses confuse the intake: coarse ellipses at the irises read off the face-on render
                cen = np.array([-3.4, 0.85]) if e == "eye_l" else np.array([4.1, -0.64])
                t = np.linspace(0, 2 * np.pi, 40); ol = cen + np.stack([2.0 * np.cos(t), 0.9 * np.sin(t)], 1)
                iris = cen; hgt = 1.8
            inside = MPath(ol).contains_points(uvw[:, :2])
            L[idx[inside]] = job.WHITE
            # iris not carved: for the height count the white spans the whole opening (conservative; the black
            # iris sits at heights where black hair/brows already are)
            design[f"{nm}_{e}_faces"] = int(inside.sum())
    if nm == "bride" and "bindi" not in NO:
        bind = np.linalg.norm(uvw[:, :2] - [0.2, 2.0], axis=1) < 0.45
        L[idx[bind]] = job.RED; design["bindi_faces"] = int(bind.sum())

hb = HD["bride"]
if "sindoor" not in NO:
    # sindoor: a 0.7 mm red streak along the parting from the hairline back (seen from above-front)
    ids, cam = LK.ids(hb["origin"] + 7.0 * hb["up"], 6.0, hb["yaw"], 50, 900)
    u = np.unique(ids); u = u[u >= 0]; u = u[(P[u] == 1)]
    uvw = face_uv(hb, u)
    sind = (np.abs(uvw[:, 0] - 0.2) < 0.35) & (uvw[:, 1] > 6.0) & (L[u] == job.BLACK)
    if sind.any():
        v0 = uvw[sind, 1].min(); sind &= uvw[:, 1] < v0 + 3.0
    L[u[sind]] = job.RED; design["sindoor_faces"] = int(sind.sum())
    design["sindoor_z"] = [round(float(c[u[sind], 2].min()), 2), round(float(c[u[sind], 2].max()), 2)] if sind.any() else None

Vx, Fx, Lx, Px = [V], [F], [L], [P]; nv = len(V)
if "nath" not in NO:
    # nath: 5 beads r 0.65 mm round her LEFT nostril wing (+u), centres 0.35 mm out of the skin (sunk ~45 %)
    arc = [(1.7, -2.6), (2.3, -3.15), (2.6, -3.85), (2.5, -4.55), (2.05, -5.1)]
    vis = visible(hb) & (P == 1)
    idx = np.flatnonzero(vis); uvw = face_uv(hb, idx); tr = cKDTree(uvw[:, :2])
    ico_v = np.array(list(itertools.product((-1, 0, 1), repeat=3)), float)
    ico_v = ico_v[np.linalg.norm(ico_v, axis=1) > 0]; ico_v /= np.linalg.norm(ico_v, axis=1, keepdims=True)
    ico_f = ConvexHull(ico_v).simplices
    for (bu, bv) in arc:
        k = tr.query_ball_point([bu, bv], 0.3)
        if not k:
            k = [tr.query([bu, bv])[1]]
        f0 = idx[k]
        p = c[f0].mean(0); n = nrm[f0].mean(0); n /= np.linalg.norm(n)
        ctr = p + 0.35 * n
        Vx.append(ctr + 0.65 * ico_v); Fx.append(ico_f + nv); nv += len(ico_v)
        Lx.append(np.full(len(ico_f), job.GOLD)); Px.append(np.full(len(ico_f), 1))
        L[(np.linalg.norm(c - ctr, axis=1) < 0.65) & (P == 1)] = job.GOLD
    design["nath_beads"] = len(arc)
V2 = np.concatenate(Vx); F2 = np.concatenate(Fx); L2 = np.concatenate(Lx); P2 = np.concatenate(Px)
print("designed:", design, "no:", sorted(NO), flush=True)
if "--labels-only" in sys.argv:
    np.savez_compressed(OUT, v=V2.astype(np.float32), f=F2.astype(np.int32), l=L2.astype(np.int8), p=P2.astype(np.int8))
    sys.exit(0)

N = job.NAMES
res = {"design": design, "no": sorted(NO), "people": {}}
for who, nm in ((0, "him"), (1, "her")):
    m = P2 == who; Fp, Lp = F2[m], L2[m]; A = pp.face_area(V2, Fp)
    a = np.bincount(Lp, A, 6)
    print(f"== {nm}: " + " ".join(f"{N[j]} {a[j]:.0f}" for j in range(6) if a[j] > 0.05) + " mm2", flush=True)
    grid = {}; best = []
    for yaw in range(-90, 91, 15):
        cz, sz = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
        Vy = V2 @ np.array([[cz, sz, 0], [-sz, cz, 0], [0, 0, 1]])
        row = []
        for tilt in (0, -15, -30, -45):
            Vt = pp.tilt(Vy, tilt)
            r, _, _ = pp.slot_ranges(Vt, Fp, Lp)
            pl = pp.assign_heads_min_pauses(r, 4, 0.3, node_cap=20000)
            s = None if pl is None else pp.count_stops(pl)[0]
            row.append(f"{tilt:+d}:{'-' if s is None else s}")
            grid[f"{yaw},{tilt}"] = s
            if s is not None:
                best.append((s, abs(tilt + 45), yaw, tilt, pl))
        print(f"   turn {yaw:+4d}: " + "  ".join(row), flush=True)
    b45 = sorted([b for b in best if b[3] == -45], key=lambda b: (b[0], abs(b[2])))[:1]
    best.sort(key=lambda b: (b[0] > 2, b[1], b[0], abs(b[2])))
    res["people"][nm] = {"grid": grid}
    for s, _, yaw, tilt, pl in best[:3] + b45:
        n, stops = pp.count_stops(pl)
        desc = [[(N[k], round(lo, 1), round(hi, 1)) for lo, hi, k in segs] for segs in pl]
        print(f"   plan turn {yaw} tilt {tilt}: {n} stops at {[(round(a, 2), round(b, 2)) for a, b, _ in stops]}")
        for i, d in enumerate(desc):
            print(f"      head {i + 1}: {d}")
        res["people"][nm].setdefault("plans", []).append({"turn": yaw, "tilt": tilt, "stops": n,
            "windows": [(round(a, 2), round(b, 2)) for a, b, _ in stops], "heads": desc})
    for yaw in (0, 45, 90, -45, -90):
        cz, sz = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
        Vt = pp.tilt(V2 @ np.array([[cz, sz, 0], [-sz, cz, 0], [0, 0, 1]]), -45)
        zf = Vt[Fp][:, :, 2]; lo, hi = zf.min(1), zf.max(1); bad = []
        for b in np.arange(0, hi.max(), 1.0):
            k = (lo < b + 1.3) & (hi > b - 0.3); aa = np.bincount(Lp[k], A[k], 6)
            pres = [j for j in range(6) if aa[j] > 0.0]
            if len(pres) > 4:
                bad.append((round(float(b), 0), {N[j]: round(float(aa[j]), 2) for j in pres}))
        res["people"][nm][f"crowded_turn{yaw}_tilt-45"] = bad
        print(f"   turn {yaw} tilt -45: >4 colours in {len(bad)} x 1 mm bands: {bad[:5]}", flush=True)
if not NO:
    np.savez_compressed("projects/couple_green_saree/color_r1/work/plan_labels.npz", v=V2.astype(np.float32),
                        f=F2.astype(np.int32), l=L2.astype(np.int8), p=P2.astype(np.int8))
json.dump(res, open(OUT, "w"), indent=1)
