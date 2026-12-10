"""color_r1f f1: SAME iris size in both eyes (owner 2026-12-10 on r1e: "pupil size are different on 2 eyes").
Input ../color_r1e/final_r1e.npz.  Everything else unchanged.
1 the r1c eye design (color_r1c/c1_trace.py eyes stage, copied verbatim: eyefit sphere opening -> white_all, lash,
  sculpted iris-dish circle fit) is rebuilt on the r1e mesh (same surface: refine / cuts do not move it) and checked
  against the r1e labels (agreement of white and iris pixels).
2 radius: one shared r (mean of the two dish fits) first; visible (lid-clipped) iris = circle & opening, projected in
  the head frame (80 px/mm).  If the visible areas differ > 5 % with one r, the centres may move on the dish by
  <= 0.1 mm and the radii split as little as possible until the visible areas match (target <= 2.5 %).
3 apply: S_W = SDF(white_all - new iris) (gauss 0.03 mm, as r1c), decal_refine where edges > 0.08 mm, conforming cut
  only in the iris band (old XOR new circle + 0.15 mm), labels from the mean vertex field: faces inside the opening
  -> white outside the new circle, black inside it.  Lash, eye outline, brows, moustache untouched.
out: final_r1f.npz (+ orig_r1e), work/f1.json, work/f1_design.png
usage: f1_iris.py [plan]"""
import sys, json, time
from pathlib import Path
HF = Path(__file__).resolve().parent
sys.path.insert(0, str(HF.parent / "color_r1"))
import numpy as np, job  # noqa: E402
sys.path.insert(0, str(job.H / "tools"))
import hmap, eyefit  # noqa: E402
import decal_refine, meshops  # noqa: E402
from pipeline import conforming_cut as CC  # noqa: E402
from scipy import ndimage as ndi  # noqa: E402
from PIL import Image  # noqa: E402

W = HF / "work"; W.mkdir(exist_ok=True)
SK, BK, WH, RD = range(4)
PLAN = len(sys.argv) > 1 and sys.argv[1] == "plan"
t00 = time.time(); info = {}
z = np.load(HF.parent / "color_r1e/final_r1e.npz")
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
PAR = z["parent"].astype(np.int64); PROT = z["protect"].astype(bool); KIND = z["kind"].astype(np.int64)
O1C = z["orig"].astype(np.int64); O1D = z["orig_r1d"].astype(np.int64); O1E = np.arange(len(F))
L0 = L.copy()
rgb0 = job.load("base.npz")["rgb"]
h = job.head(); o, eu, ev, en = h["origin"], h["right"], h["up"], h["normal"]
c1 = json.load(open(HF.parent / "color_r1c/work/c1.json"))["eyes"]


def sdf(m, ppm):
    return (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / ppm


def disk(r_px):
    r = int(np.ceil(r_px)); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    return xx ** 2 + yy ** 2 <= r_px ** 2


def abh(P):
    q = P - o
    return q @ eu, q @ ev, q @ en


def in_zone(P, g, zone, depth):
    hm = hmap.sample(np.where(np.isfinite(g["h"]), g["h"], -99), g, P, -99)
    _, _, hP = abh(P)
    return (hmap.sample(zone.astype(float), g, P, 0.0) > 0.5) & (hP > hm - depth) & ((P - o) @ en > -8)


# ---------------------------------------------------------------- 1 the r1c design (verbatim), on the r1e mesh
_src = Path(eyefit.__file__).read_text(encoding="utf-8").replace("np.abs(A2 - ia) < 4.2", "np.abs(A2 - ia) < 4.9")
_ns = dict(eyefit.__dict__); exec(compile(_src.split('if __name__ == "__main__":')[0], "eyefit_c1", "exec"), _ns)
ef = _ns["fit"](V, F, rgb0[PAR])
D = {}
for e in ("eye_l", "eye_r"):
    r = ef[e]; g = r["g"]; A2, B2 = g["a"], g["b"]; P = g["P"]; m = r["mask"]; fid = g["fid"]; ok = fid >= 0
    EPPM = g["ppm"]; c, rad = r["centre"], r["radius"]
    m0 = ndi.binary_fill_holes(ndi.binary_closing(m, structure=disk(0.25 * EPPM)))
    lb, n = ndi.label(m0); m0 = lb == 1 + int(np.argmax(ndi.sum(m0, lb, range(1, n + 1))))
    cols = np.flatnonzero(m0.any(0)); acol = A2[0, cols]
    top = np.array([B2[np.flatnonzero(m0[:, j]), j].max() for j in cols])
    bot = np.array([B2[np.flatnonzero(m0[:, j]), j].min() for j in cols])
    kw = int(0.6 * EPPM) | 1
    topS = ndi.gaussian_filter1d(ndi.grey_closing(top, size=kw, mode="nearest"), 0.15 * EPPM, mode="nearest")
    botS = ndi.gaussian_filter1d(ndi.grey_opening(bot, size=kw, mode="nearest"), 0.15 * EPPM, mode="nearest")
    mid = 0.5 * (top + bot)
    topS = np.maximum(topS, mid); botS = np.minimum(botS, mid)
    midS = ndi.gaussian_filter1d(mid, 0.15 * EPPM, mode="nearest")
    dend = np.minimum(acol - acol.min(), acol.max() - acol) if acol[0] < acol[-1] else np.minimum(acol.max() - acol, acol - acol.min())
    fc_ = np.sqrt(np.clip(dend / 0.35, 0, 1))
    topS = midS + (topS - midS) * fc_; botS = midS + (botS - midS) * fc_
    white_all = np.zeros_like(m0)
    for k, j in enumerate(cols):
        white_all[:, j] = (B2[:, j] <= topS[k]) & (B2[:, j] >= botS[k])
    S0 = ndi.gaussian_filter(sdf(white_all, EPPM), 0.05 * EPPM)
    white_all = (S0 < 0) & ok
    lb, n = ndi.label(white_all); white_all = lb == 1 + int(np.argmax(ndi.sum(white_all, lb, range(1, n + 1))))
    ica, icb = c1[e]["iris_centre_ab"]; R0 = float(c1[e]["iris_check"]["edge_fit_r"])
    iris0 = (np.hypot(A2 - ica, B2 - icb) < R0) & white_all
    # agreement with the r1e labels (pixels 0.05 mm inside each region)
    fc = np.maximum(fid, 0); lab = np.where(ok, L[fc], -1); kd = np.where(ok, KIND[fc], -1)
    wi = ndi.binary_erosion(white_all & ~iris0, iterations=4); ii = ndi.binary_erosion(iris0, iterations=4)
    agree = {"white_px_white_pct": round(float((lab[wi] == WH).mean() * 100), 2),
             "iris_px_black_pct": round(float((lab[ii] == BK).mean() * 100), 2),
             "r1e_white_mm2_in_eye": round(float(((lab == WH) & (kd == 1)).sum()) / EPPM ** 2, 3),
             "design_white_mm2": round(float((white_all & ~iris0).sum()) / EPPM ** 2, 3)}
    # gaze: direction from the eyeball-sphere centre to the 3D iris centre, in the head frame
    D[e] = dict(g=g, A2=A2, B2=B2, P=P, ok=ok, EPPM=EPPM, c=c, rad=rad, white_all=white_all, cols=cols, acol=acol,
                topS=topS, botS=botS, ica=ica, icb=icb, R0=R0, agree=agree)
    print(e, "agreement", agree, flush=True)


def gaze(e, ca, cb):
    d = D[e]; i = int(np.argmin(np.abs(d["B2"][:, 0] - cb))); j = int(np.argmin(np.abs(d["A2"][0] - ca)))
    v = d["P"][i, j] - d["c"]; v /= np.linalg.norm(v)
    return float(np.degrees(np.arctan2(v @ eu, v @ en))), float(np.degrees(np.arctan2(v @ ev, v @ en)))


def vis(e, R, ca, cb):
    d = D[e]
    return float(((np.hypot(d["A2"] - ca, d["B2"] - cb) < R) & d["white_all"]).sum()) / d["EPPM"] ** 2


def whites(e, R, ca):
    d = D[e]
    return round(ca - R - float(d["acol"].min()), 3), round(float(d["acol"].max()) - ca - R, 3)


# ---------------------------------------------------------------- 2 radius
RL0, RR0 = D["eye_l"]["R0"], D["eye_r"]["R0"]
RS = round(0.5 * (RL0 + RR0), 3)
plan = {"r1e": {e: {"r": D[e]["R0"], "visible_mm2": round(vis(e, D[e]["R0"], D[e]["ica"], D[e]["icb"]), 3),
                    "gaze_yaw_pitch_deg": [round(x, 2) for x in gaze(e, D[e]["ica"], D[e]["icb"])],
                    "white_a_lo_hi_mm": whites(e, D[e]["R0"], D[e]["ica"])} for e in D}}
aL, aR = vis("eye_l", RS, D["eye_l"]["ica"], D["eye_l"]["icb"]), vis("eye_r", RS, D["eye_r"]["ica"], D["eye_r"]["icb"])
plan["shared_r_at_dish"] = {"r": RS, "visible_mm2": [round(aL, 3), round(aR, 3)], "diff_pct": round(abs(aL - aR) / min(aL, aR) * 100, 2)}
# vertical centre shift on the dish (<= 0.1 mm) with the shared r
sh = np.round(np.arange(-0.10, 0.1001, 0.02), 2); best = None
for sl in sh:
    for sr in sh:
        a1 = vis("eye_l", RS, D["eye_l"]["ica"], D["eye_l"]["icb"] + sl); a2 = vis("eye_r", RS, D["eye_r"]["ica"], D["eye_r"]["icb"] + sr)
        dp = abs(a1 - a2) / min(a1, a2) * 100
        if best is None or dp < best[0] - 1e-9 or (abs(dp - best[0]) < 1e-9 and abs(sl) + abs(sr) < abs(best[1]) + abs(best[2])):
            best = (dp, float(sl), float(sr), a1, a2)
plan["shared_r_best_vertical_shift"] = {"diff_pct": round(best[0], 2), "shift_b_mm": [best[1], best[2]],
                                        "visible_mm2": [round(best[3], 3), round(best[4], 3)]}
print(json.dumps(plan), flush=True)


def frac(e, ca):
    d = D[e]
    return (ca - float(d["acol"].min())) / float(d["acol"].max() - d["acol"].min())


# same gaze = the iris centre at the same fraction across the opening (a), each centre moved <= 0.1 mm on the dish
fr0 = {e: frac(e, D[e]["ica"]) for e in D}
shs = np.round(np.arange(-0.10, 0.1001, 0.01), 2); gb = None
for sl in shs:
    for sr in shs:
        cst = abs(frac("eye_l", D["eye_l"]["ica"] + sl) - frac("eye_r", D["eye_r"]["ica"] + sr)) + 0.01 * (abs(sl) + abs(sr))
        if gb is None or cst < gb[0]:
            gb = (cst, float(sl), float(sr))
dal, dar = gb[1], gb[2]
plan["gaze_fraction_across_opening_r1e"] = {e: round(fr0[e], 4) for e in D}
CA = {"eye_l": D["eye_l"]["ica"] + dal, "eye_r": D["eye_r"]["ica"] + dar}
TARGET = float(__import__("os").environ.get("IRIS_TARGET_PCT", "2.5"))
a1 = vis("eye_l", RS, CA["eye_l"], D["eye_l"]["icb"]); a2 = vis("eye_r", RS, CA["eye_r"], D["eye_r"]["icb"])
dbl = dbr = 0.0
if abs(a1 - a2) / min(a1, a2) * 100 <= 5.0:
    RL = RR = RS; how = "one shared r"
else:
    # split the radii symmetrically round RS as little as possible until the visible areas match <= TARGET %
    how = f"one shared r gives {abs(a1 - a2) / min(a1, a2) * 100:.2f} % (lids clip differently): radii split symmetrically round {RS} until visible areas match <= {TARGET} %"
    sgn = 1.0 if a1 < a2 else -1.0
    for dr in np.arange(0.0, 0.25, 0.0025):
        RL, RR = RS + sgn * dr, RS - sgn * dr
        a1 = vis("eye_l", RL, CA["eye_l"], D["eye_l"]["icb"]); a2 = vis("eye_r", RR, CA["eye_r"], D["eye_r"]["icb"])
        if abs(a1 - a2) / min(a1, a2) * 100 <= TARGET:
            break
    RL, RR = round(float(RL), 4), round(float(RR), 4)
NEW = {"eye_l": (RL, CA["eye_l"], D["eye_l"]["icb"] + dbl), "eye_r": (RR, CA["eye_r"], D["eye_r"]["icb"] + dbr)}
plan["centre_shift_a_mm"] = [dal, dar]
plan["gaze_fraction_across_opening_r1f"] = {e: round(frac(e, NEW[e][1]), 4) for e in D}
a1, a2 = vis("eye_l", *NEW["eye_l"]), vis("eye_r", *NEW["eye_r"])
plan["chosen"] = {"how": how, "r_L_R": [RL, RR], "centre_shift_b_mm": [dbl, dbr],
                  "visible_mm2": [round(a1, 3), round(a2, 3)], "diff_pct": round(abs(a1 - a2) / min(a1, a2) * 100, 2),
                  "gaze_yaw_pitch_deg": {e: [round(x, 2) for x in gaze(e, NEW[e][1], NEW[e][2])] for e in NEW},
                  "white_a_lo_hi_mm": {e: whites(e, NEW[e][0], NEW[e][1]) for e in NEW}}
info["plan"] = plan
print("chosen", json.dumps(plan["chosen"]), flush=True)
np.savez(W / "f1_masks.npz", **{f"{e}_{k}": D[e][k] for e in D for k in ("white_all", "A2", "B2")}, **{f"{e}_new": np.array(NEW[e]) for e in D}, **{f"{e}_old": np.array([D[e]["R0"], D[e]["ica"], D[e]["icb"]]) for e in D})
if PLAN:
    json.dump(info, open(W / "f1_plan.json", "w"), indent=1, default=float); sys.exit(0)

# ---------------------------------------------------------------- 3 apply
designs = {}; sheet = []
pal = np.array([[193, 160, 132], [20, 20, 22], [241, 236, 225], [187, 30, 16]], np.uint8)
for e in D:
    d = D[e]; A2, B2, ok, EPPM, white_all = d["A2"], d["B2"], d["ok"], d["EPPM"], d["white_all"]
    R, ca, cb = NEW[e]
    iris0 = (np.hypot(A2 - d["ica"], B2 - d["icb"]) < d["R0"]) & white_all
    iris1 = (np.hypot(A2 - ca, B2 - cb) < R) & white_all
    white = white_all & ~iris1
    S_W = ndi.gaussian_filter(sdf(white, EPPM), 0.03 * EPPM)
    S_A = ndi.gaussian_filter(sdf(white_all, EPPM), 0.03 * EPPM)
    band = ndi.binary_dilation(iris0 ^ iris1, structure=disk(0.15 * EPPM)) | \
        (np.abs(np.hypot(A2 - ca, B2 - cb) - R) < 0.15)
    band &= ndi.binary_dilation(white_all, structure=disk(0.15 * EPPM)) & ok
    designs[e] = (d["g"], band, S_W, S_A, iris0, iris1)
    fid = d["g"]["fid"]; old = np.full(fid.shape + (3,), 245, np.uint8); old[ok] = pal[L[fid[ok]]]
    new = old.copy(); inn = ok & white_all
    new[inn] = np.where((S_W[inn] < 0)[:, None], pal[WH], pal[BK])
    bd = old.copy(); bd[band] = (0.5 * bd[band] + [0, 120, 0]).astype(np.uint8)
    sheet.append(np.concatenate([old, new, bd], 1))
Image.fromarray(np.concatenate(sheet, 0)).save(W / "f1_design.png")

nf0 = len(F)
for lev in range(2):
    c = V[F].mean(1); sel = np.zeros(len(F), bool)
    for g, band, *_ in designs.values():
        sel |= in_zone(c, g, band, 0.65)
    el = np.linalg.norm(V[F] - V[np.roll(F, 1, 1)], axis=2).max(1)
    sel &= el > 0.08
    if not sel.any():
        break
    idx = np.arange(len(F))
    V, F, _, idx = decal_refine.refine(V, F, idx, idx, sel)
    L, PAR, PROT, KIND, O1C, O1D, O1E = L[idx], PAR[idx], PROT[idx], KIND[idx], O1C[idx], O1D[idx], O1E[idx]
info["refine_faces"] = [nf0, int(len(F))]
ncut = 0
for e, (g, band, S_W, S_A, *_r) in designs.items():
    vm = in_zone(V, g, band, 0.35)
    sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S_W, g, V[vm], 9.0)
    V, F, arrs, n = CC.split(V, F, sv, [L, PAR, PROT, KIND, O1C, O1D, O1E])
    L, PAR, PROT, KIND, O1C, O1D, O1E = arrs; ncut += int(n)
info["cut_faces"] = ncut
A_ = job.areas(V, F); ch = {}
for e, (g, band, S_W, S_A, iris0, iris1) in designs.items():
    c = V[F].mean(1); zf = in_zone(c, g, band, 0.35)
    fw = hmap.sample(S_W, g, V, 9.0)[F].mean(1); fa_ = hmap.sample(S_A, g, V, 9.0)[F].mean(1)
    m = zf & (KIND == 1) & (fa_ < 0) & np.isin(L, (WH, BK))
    Lb = L.copy()
    L[m] = np.where(fw[m] < 0, WH, BK)
    ch[e] = {"black_to_white_mm2": round(float(A_[m & (L == WH) & (Lb == BK)].sum()), 4),
             "white_to_black_mm2": round(float(A_[m & (L == BK) & (Lb == WH)].sum()), 4)}
info["changes"] = ch
_, _, cnt = meshops.unique_edges(F, len(V))
info["mesh"] = {"faces": int(len(F)), "open": int((cnt == 1).sum()), "nonmanifold": int((cnt > 2).sum())}
# measured on the result: visible iris (projected, head frame 80 px/mm) and 3D areas per eye
res = {}
for e in D:
    d = D[e]; q_ = h[e]["iris"] - o
    g = hmap.grid(V, F, np.ones(len(F), bool), o, eu, ev, en, ab=(float(q_ @ eu), float(q_ @ ev)), half=eyefit.HALF, ppm=eyefit.PPM)
    fid = g["fid"]; ok = fid >= 0; fc = np.maximum(fid, 0)
    wa = d["white_all"]
    blk = ok & (L[fc] == BK) & (KIND[fc] == 1) & wa; wht = ok & (L[fc] == WH) & (KIND[fc] == 1)
    blk0 = ok & (L0[O1E[fc]] == BK) & wa
    res[e] = {"visible_iris_mm2_r1f": round(float(blk.sum()) / d["EPPM"] ** 2, 3),
              "visible_iris_mm2_r1e": round(float(blk0.sum()) / d["EPPM"] ** 2, 3),
              "white_mm2_r1f": round(float(wht.sum()) / d["EPPM"] ** 2, 3)}
v1, v2 = res["eye_l"]["visible_iris_mm2_r1f"], res["eye_r"]["visible_iris_mm2_r1f"]
info["measured"] = dict(res, diff_pct_r1f=round(abs(v1 - v2) / min(v1, v2) * 100, 2),
                        diff_pct_r1e=round(abs(res["eye_l"]["visible_iris_mm2_r1e"] - res["eye_r"]["visible_iris_mm2_r1e"]) /
                                           min(res["eye_l"]["visible_iris_mm2_r1e"], res["eye_r"]["visible_iris_mm2_r1e"]) * 100, 2))
A = job.areas(V, F); chg = L != L0[O1E]
info["changed_mm2_total"] = round(float(A[chg].sum()), 4)
info["changed_kind"] = {int(k): round(float(A[chg & (KIND == k)].sum()), 4) for k in range(4)}
info["label_pct"] = {job.NAMES[i]: round(float(A[L == i].sum() / A.sum() * 100), 2) for i in range(4)}
info["seconds"] = round(time.time() - t00, 1)
np.savez(HF / "final_r1f.npz", v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), parent=PAR.astype(np.int32),
         protect=PROT, kind=KIND.astype(np.uint8), orig=O1C.astype(np.int32), orig_r1d=O1D.astype(np.int32),
         orig_r1e=O1E.astype(np.int32))
json.dump(info, open(W / "f1.json", "w"), indent=1, default=float)
print("final", json.dumps({k: info[k] for k in ("refine_faces", "cut_faces", "changes", "mesh", "measured", "changed_mm2_total", "changed_kind", "label_pct")}), flush=True)
