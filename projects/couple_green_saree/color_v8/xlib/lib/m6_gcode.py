"""m6 step 3: the colours AS PRINTED, from the sliced G-code (CHECK ONLY).
Parses every extrusion (tool, feature, layer z, width from E/(L*h)), finds each head object on the plate (connected
clusters of model extrusions), aligns it to its tilted print mesh (XY bbox centre, z from 0), samples the OUTER WALL
every 0.05 mm (the visible skin of the print) and compares the printed tool with the intended paint of the nearest
face.  Per object and zone (eye/lash, brows, hairline band): wrong-colour wall area mm2, lash / brow survival
(fraction of intended-black wall printed black), worst contiguous missing run (mm) per layer, tier C:
dropouts (an intended colour replaced along >= 0.6 mm), micro-dots (tool runs < 1.2 mm on the wall), rogue tools
(a tool printing in a layer whose mesh cross-section has no face of its colour).
usage: m6_gcode.py plate.gcode project.json OUT.json"""
import sys, re, json, math
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

g, pj, outp = sys.argv[1], sys.argv[2], sys.argv[3]
VISIBLE_MODE = "--visible" in sys.argv          # outer + overhang walls, top surface, gap infill, bridge (lash coupon set)
meta = json.load(open(pj))
cur = None; z = 0.0; lh = 0.16; x = y = 0.0; feat = ""; obj = -1
segs = []
fil_area = math.pi * 0.875 ** 2
for line in open(g, errors="ignore"):
    if line.startswith("; FEATURE:") or line.startswith(";TYPE:"):
        feat = line.split(":", 1)[1].strip()
    elif line.startswith("EXCLUDE_OBJECT_START"):
        mo = re.search(r"NAME=\S*?_(\d+)_id_", line)                 # m6_check_<k+1>_id_..
        obj = int(mo.group(1)) - 1 if mo else (0 if "NAME=m6_check_id_" in line else -1)   # color_v8 copy: one-object plate
    elif line.startswith("EXCLUDE_OBJECT_END"):
        obj = -1
    elif line.startswith("; Z_HEIGHT:") or line.startswith(";Z:"):          # Bambu / Orca (Snapmaker Orca writes ;Z:)
        z = float(line.split(":")[1])
    elif line.startswith("; LAYER_HEIGHT:") or line.startswith(";HEIGHT:"):
        lh = float(line.split(":")[1])
    else:
        m = re.match(r"T(\d+)\b", line)
        if m:
            cur = int(m.group(1)); continue
    if line.startswith("G1") or line.startswith("G0"):
        mx = re.search(r"X([-\d.]+)", line); my = re.search(r"Y([-\d.]+)", line); me = re.search(r"E([-\d.]+)", line)
        nx = float(mx.group(1)) if mx else x; ny = float(my.group(1)) if my else y
        if me and line.startswith("G1") and float(me.group(1)) > 0 and (mx or my):
            Lg = math.hypot(nx - x, ny - y)
            if Lg > 1e-4:
                segs.append((x, y, nx, ny, float(me.group(1)), lh, z, cur if cur is not None else -1, feat, obj))
        x, y = nx, ny
S = np.array([s_[:8] for s_ in segs], float)
FT = np.array([s_[8] for s_ in segs])
OB = np.array([s_[9] for s_ in segs])
model = ~np.isin(FT, ["Support", "Support interface", "Support transition", "Prime tower", "Wipe tower", "Skirt",
                      "Brim", "Custom", "Undefined", ""]) & ~np.char.find(FT.astype(str), "upport").__ge__(0)
outer = np.array([("Outer wall" in f) or (VISIBLE_MODE and f in ("Overhang wall", "Top surface", "Gap infill", "Bridge"))
                  for f in FT])
print("segments", len(S), "model", int(model.sum()), "outer", int(outer.sum()), "tools", np.unique(S[:, 7]).tolist(),
      "features", sorted(set(FT.tolist()))[:20])
# objects from the EXCLUDE_OBJECT labels (Orca re-arranges AND rotates objects on the plate, so offsets cannot be used)
seg_cl = np.where(model, OB, -1)
cl_of = {k: k for k in range(len(meta["objects"])) if (seg_cl == k).any()}
res = {"gcode": g, "objects": {}}
step = 0.05
SL = ["skin", "black", "white", "gold"]
for k, ob in enumerate(meta["objects"]):
    if k not in cl_of:
        continue
    z_ = np.load(Path(pj).parent / f"{ob['name']}_print.npz")
    P, Fm, Lm = z_["v"], z_["f"], z_["l"]
    zone = z_["zone"] if "zone" in z_.files else np.zeros(len(Fm), int)
    sel = (seg_cl == cl_of[k])
    Sm = S[sel]; om = outer[sel]
    cen = P[Fm].mean(1)
    tree = cKDTree(cen)
    Wo = Sm[om]
    q0 = np.c_[(Wo[:, :2] + Wo[:, 2:4]) / 2, Wo[:, 6] - Wo[:, 5] / 2]
    q0 = q0[np.random.default_rng(0).choice(len(q0), min(len(q0), 6000), replace=False)]
    gc = (q0[:, :2].min(0) + q0[:, :2].max(0)) / 2; mc = (P[:, :2].min(0) + P[:, :2].max(0)) / 2
    best = None
    for th in range(0, 360, 10):          # color_v8 copy: 36 starts (4 starts left p50 1.0 mm on one-object plates)
        c, s_ = math.cos(math.radians(th)), math.sin(math.radians(th))
        R = np.array([[c, -s_], [s_, c]]); t = mc - gc @ R.T
        for it in range(25):
            pq = np.c_[q0[:, :2] @ R.T + t, q0[:, 2]]
            dd, jj = tree.query(pq)
            k_ = dd < np.percentile(dd, 80)
            A_ = q0[k_, :2]; B_ = cen[jj[k_], :2]
            ma, mb = A_.mean(0), B_.mean(0)
            U, _, Vt = np.linalg.svd((A_ - ma).T @ (B_ - mb))
            Rn = (U @ Vt).T
            if np.linalg.det(Rn) < 0:
                Vt[-1] *= -1; Rn = (U @ Vt).T
            R = Rn; t = mb - ma @ R.T
        dd, _ = tree.query(np.c_[q0[:, :2] @ R.T + t, q0[:, 2]])
        med = float(np.median(dd))
        if best is None or med < best[0]:
            best = (med, th, R, t)
    _, th0, Rbest, tbest = best
    rot_deg = round(math.degrees(math.atan2(Rbest[1, 0], Rbest[0, 0])), 2)
    # sample outer walls
    W = Sm[om]
    pts, tools, zs, seg_id = [], [], [], []
    for i, (x0, y0, x1, y1, e, h, zz, t) in enumerate(W[:, :8]):
        Lg = math.hypot(x1 - x0, y1 - y0); nsm = max(int(Lg / step), 1)
        tt = (np.arange(nsm) + 0.5) / nsm
        pts.append(np.c_[x0 + (x1 - x0) * tt, y0 + (y1 - y0) * tt]); tools.append(np.full(nsm, t))
        zs.append(np.full(nsm, zz - h / 2)); seg_id.append(np.full(nsm, i))
    pts = np.concatenate(pts) @ Rbest.T + tbest; tools = np.concatenate(tools).astype(int); zs = np.concatenate(zs)
    seg_id = np.concatenate(seg_id)
    q = np.c_[pts, zs]
    dq, jf = tree.query(q)
    want = Lm[jf]; zf = zone[jf]
    ok = dq < 0.6
    lh_ = float(np.median(W[:, 5])) if len(W) else 0.16
    a_s = step * lh_
    wrong = ok & (tools != want)
    rep = dict(rot_deg=rot_deg, samples=int(ok.sum()), align_dist_p50=round(float(np.median(dq)), 3), align_dist_p95=round(float(np.percentile(dq, 95)), 3),
               wrong_wall_mm2=round(float(wrong.sum() * a_s), 3), agree_pct=round(100 * float((~wrong & ok).sum() / max(ok.sum(), 1)), 2))
    ZN = {1: "eye", 4: "lash", 2: "brow", 3: "hairline", 0: "other"}
    for zc, zn in ZN.items():
        m = ok & (zf == zc)
        wb = m & (want == 1)
        rep[zn] = dict(wall_mm2=round(float(m.sum() * a_s), 3), wrong_mm2=round(float((m & wrong).sum() * a_s), 3),
                       black_intended_mm2=round(float(wb.sum() * a_s), 3),
                       black_survival=round(float((wb & (tools == 1)).sum() / max(wb.sum(), 1)), 3))
    # contiguous runs along each layer's wall polyline (samples are in print order within a segment chain)
    runs_missing = {"lash": 0.0, "brow": 0.0}
    dropouts = 0; micro = {0: 0, 1: 0, 2: 0, 3: 0}
    for zz in np.unique(zs):
        m = np.flatnonzero(ok & (zs == zz))
        if len(m) < 2:
            continue
        pp = pts[m]
        gap = np.r_[True, np.hypot(*(pp[1:] - pp[:-1]).T) > 0.2]       # polyline breaks
        # dropouts: intended label w replaced along >= 0.6 mm
        bad = wrong[m]
        r = 0; wprev = None
        for i in range(len(m)):
            if gap[i]:
                r = 0
            if bad[i]:
                r += 1
                if r * step >= 0.6 and (r - 1) * step < 0.6:
                    dropouts += 1
            else:
                r = 0
        for zn, zc in (("lash", 4), ("brow", 2)):
            need = (zf[m] == zc) & (want[m] == 1); miss = need & (tools[m] != 1)
            r = 0; best = 0
            for i in range(len(m)):
                if gap[i] or not need[i]:
                    r = 0
                if miss[i]:
                    r += 1; best = max(best, r)
            runs_missing[zn] = max(runs_missing[zn], best * step)
        # micro-dots: tool runs < 1.2 mm bounded by other tools on both sides
        tl = tools[m]
        b = np.r_[0, np.flatnonzero((tl[1:] != tl[:-1]) | gap[1:]) + 1, len(tl)]
        for i0, i1 in zip(b[:-1], b[1:]):
            if (i1 - i0) * step < 1.2 and i0 > 0 and i1 < len(tl) and not gap[i0] and not (gap[i1] if i1 < len(gap) else True):
                if tl[i0 - 1] != tl[i0] and tl[i1] != tl[i0]:
                    micro[int(tl[i0])] = micro.get(int(tl[i0]), 0) + 1
    rep["worst_missing_run_mm"] = {k_: round(v, 3) for k_, v in runs_missing.items()}
    rep["tierC"] = dict(dropouts_ge_0p6mm=dropouts, micro_dots_lt_1p2mm={SL[t]: c for t, c in micro.items() if t < 4})
    # rogue tools per layer: tool extruding model where the mesh section at that z has no face of its colour
    allm = Sm
    zmin_f = P[Fm][:, :, 2].min(1); zmax_f = P[Fm][:, :, 2].max(1)
    rog = 0; rog_l = []
    for zz in np.unique(allm[:, 6]):
        zc = zz - lh_ / 2
        present = set(np.unique(Lm[(zmin_f <= zc + 0.3) & (zmax_f >= zc - 0.3)]).tolist())
        used = set(np.unique(allm[allm[:, 6] == zz, 7]).astype(int).tolist())
        bad_t = used - present
        if bad_t:
            rog += 1; rog_l.append([round(float(zz), 2), sorted(bad_t)])
    rep["tierC"]["rogue_tool_layers"] = rog
    rep["tierC"]["rogue_examples"] = rog_l[:5]
    res["objects"][ob["name"]] = rep
    print(ob["name"], json.dumps({k_: rep[k_] for k_ in ("rot_deg", "align_dist_p50", "align_dist_p95", "agree_pct", "wrong_wall_mm2", "lash", "brow", "hairline", "worst_missing_run_mm", "tierC")})[:900])
json.dump(res, open(outp, "w"), indent=1)
