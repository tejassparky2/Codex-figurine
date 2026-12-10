"""A5 eyes v2 (owner 2026-12-10: "Even clay geometry not colored properly on eyes" + "match anime eyes lashes 1:1
with art"): every RAISED lash feature of the clay prints BLACK, following the clay outline; designed art strokes only
where the art has a lash the clay lacks.
Runs a5_eyes.py up to its stroke design (face frame hmap 50 px/mm, art-traced strokes snapped to the liner / lid), then
 1. raised = height of the hmap 3D point above its local mean (gaussian sigma RSIG mm over valid pixels), projected on
    the face normal of that pixel, > RTH mm; in the eye windows (outside the opening + iris), on skin/black pixels;
 2. keep raised components touching the current liner black (upper spikes) or within LOWD mm of the lower/outer lid
    (lower lash bumps), area AMIN..AMAX mm2;
 3. art strokes are kept only where no kept clay lash lies within NEAR mm (the art lash the clay lacks);
 4. M = current black U clay lashes U kept strokes; fill skin holes < 0.5 mm2; close + gaussian -> SDF;
 5. refine + conforming cut on the SDF; skin -> black (whites / iris / catchlight / hair untouched).
usage (cwd work/): IN=figure_a5c.npz OUT=figure_a5.npz a5_eyes2.py [STAGE=design|apply]"""
import os, sys, json
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
STG2 = os.environ.get("STAGE", "apply")
src = (HERE / "a5_eyes.py").read_text(encoding="utf-8").split("S5 = ndi.gaussian_filter(sdf(Mst")[0]
os.environ["STAGE"] = "design"
g2 = {"__file__": str(HERE / "a5_eyes.py"), "__name__": "a5_eyes_design"}
exec(compile(src, "a5_eyes_design", "exec"), g2)
globals().update({k: g2[k] for k in ("eyes", "G", "hmap", "CC", "decal_refine", "ndi", "AA", "BB", "PPM", "disk", "sdf", "o", "eu", "ev", "en",
                                      "ab2px", "hit", "Wp", "REL", "LBcur", "Mst", "INFO", "log", "Image", "ImageDraw", "E")})
SK, BK, WH = 0, 1, 2
RSIG, RTH = E("RSIG", "0.5"), E("RTH", "0.08")
AMIN, AMAX, LOWD, NEAR = E("AMIN", "0.03"), E("AMAX", "2.0"), E("LOWD", "2.2"), E("NEAR", "0.5")
LOWH = E("LOWH", "0.14")
P3 = np.where(hit[..., None], np.nan_to_num(G["P"]), 0.0); w = hit.astype(float)
sig = RSIG * PPM
den = ndi.gaussian_filter(w, sig)
Pm = np.stack([ndi.gaussian_filter(P3[..., k], sig) for k in range(3)], -1) / np.maximum(den, 1e-6)[..., None]
# per-pixel normal from the hmap geometry (finite differences of P)
dPx = np.gradient(np.where(hit[..., None], P3, np.nan), axis=1); dPy = np.gradient(np.where(hit[..., None], P3, np.nan), axis=0)
nrm = np.cross(dPx, dPy); nrm /= np.maximum(np.linalg.norm(nrm, axis=-1, keepdims=True), 1e-9)
nrm *= np.sign((nrm @ en))[..., None]                       # outward = toward the viewer (face normal side)
nrm = np.where(np.isfinite(nrm), nrm, en)
HT = np.where(hit, ((P3 - Pm) * nrm).sum(-1), 0.0)
INFO2 = {}
KEEP = {}
for nm, e in eyes.items():
    dball = e["dball"]; ic = e["ic"]
    win = hit & (dball > 0.0) & (dball < 4.0) & (e["S_iris"] > 0.05) & np.isin(LBcur, [SK, BK])
    raised = win & (HT > RTH)
    liner = hit & (LBcur == BK) & (e["S_iris"] > 0.05)
    # spikes on the liner: thin ridges (top-hat r 0.25 mm > THR2) of SKIN touching the liner black count on their own,
    # so the broad raised lid rim (one big component with the liner) does not hide them
    spk_skin = win & (LBcur == SK) & (g2["TOP"] > g2["THR2"]) & (HT > 0.04)
    raised = (raised & (LBcur == SK)) | spk_skin
    lbl, nl = ndi.label(raised)
    touch_l = set(np.unique(lbl[ndi.binary_dilation(liner, disk(0.08)) & raised]).tolist()) - {0}
    outer = np.sign(e["P"][-1][0] - ic[0])
    keep = np.zeros_like(raised); comps = []
    for ci in range(1, nl + 1):
        m = lbl == ci; a_ = m.sum() / PPM ** 2
        if a_ < AMIN or (a_ > AMAX and ci not in touch_l):
            continue
        ca, cb = AA[m].mean(), BB[m].mean()
        low_or_outer = (cb < ic[1] + 0.5) or ((ca - ic[0]) * outer > 0.6 * abs(e["P"][-1][0] - ic[0]))
        near_lid = dball[m].min() < LOWD
        if (ci in touch_l and HT[m].max() > RTH) or (low_or_outer and near_lid):
            if ci not in touch_l and a_ > 0.6:    # merged bumps + lid-rim ridge: drop the low ridge that joins them
                m = m & (HT > LOWH)
                if m.sum() / PPM ** 2 < AMIN:
                    continue
            keep |= m
            comps.append(dict(mm2=round(float(a_), 3), at_ab=[round(float(ca), 2), round(float(cb), 2)], touches_liner=ci in touch_l,
                              black_now_frac=round(float((LBcur[m] == BK).mean()), 2), h_max=round(float(HT[m].max()), 2)))
    KEEP[nm] = keep
    # art strokes: only where the clay lacks a lash within NEAR mm
    clay = keep | (win & (g2["TOP"] > g2["THR2"]) & (HT > 0.04))     # clay lashes incl. spikes already black
    st = Mst[nm]; sl, ns = ndi.label(st); dk = ndi.distance_transform_edt(~clay) / PPM
    add = np.zeros_like(st); used = []
    for si in range(1, ns + 1):
        m = sl == si
        if np.percentile(dk[m], 20) > NEAR:      # no clay lash on/under this stroke
            add |= m; used.append([round(float(AA[m].mean()), 2), round(float(BB[m].mean()), 2)])
    KEEP[nm + "_strokes"] = add
    INFO2[nm] = dict(clay_lash_components=len(comps), clay_lash_mm2=round(float(keep.sum() / PPM ** 2), 2),
                     clay_skin_now_mm2=round(float((keep & (LBcur == SK)).sum() / PPM ** 2), 2),
                     art_strokes_total=int(ns), art_strokes_added_where_clay_lacks=len(used), added_at_ab=used, comps=comps)
M = (hit & (LBcur == BK)) | KEEP["eye_L"] | KEEP["eye_R"] | KEEP["eye_L_strokes"] | KEEP["eye_R_strokes"]
# skin holes < 0.5 mm2 enclosed by black -> black
holes = ndi.binary_fill_holes(M) & ~M; hl, nh = ndi.label(holes)
hs = ndi.sum(holes, hl, range(1, nh + 1)) / PPM ** 2; small = np.isin(hl, 1 + np.flatnonzero(hs < 0.5))
M = M | (small & np.isin(LBcur, [SK]))
INFO2["skin_holes_filled_mm2"] = round(float((small & (LBcur == SK)).sum() / PPM ** 2), 3)
Mc = ndi.binary_closing(M, disk(0.08)) | M
ADD = KEEP["eye_L"] | KEEP["eye_R"] | KEEP["eye_L_strokes"] | KEEP["eye_R_strokes"] | (small & np.isin(LBcur, [SK]))
S_add = sdf(ndi.binary_dilation(ADD | (ndi.binary_closing(M, disk(0.08)) & ~M), disk(0.12)))   # only new black may grow
S6 = ndi.gaussian_filter(sdf(Mc), 0.04 * PPM)
log("eyes2 design", json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk != "comps"}) for k, v in INFO2.items()}))
# debug: relief-ish grey + raised (cyan) + kept clay (yellow) + current black (blue) + added strokes (red) + S6 outline
g = np.stack([(np.clip((HT + 0.15) / 0.4, 0, 1) * 255).astype(np.uint8)] * 3, -1)
bk = hit & (LBcur == BK); g[bk] = (g[bk] * 0.4).astype(np.uint8) + np.array([0, 0, 120], np.uint8)
for nm in ("eye_L", "eye_R"):
    k_ = KEEP[nm]; g[k_] = (g[k_] * 0.3).astype(np.uint8) + np.array([170, 170, 0], np.uint8)
    a_ = KEEP[nm + "_strokes"]; g[a_] = (g[a_] * 0.3).astype(np.uint8) + np.array([180, 0, 0], np.uint8)
mis = hit & (LBcur == SK) & (HT > RTH) & (np.minimum(eyes["eye_L"]["dball"], eyes["eye_R"]["dball"]) < 4) & (np.minimum(eyes["eye_L"]["dball"], eyes["eye_R"]["dball"]) > 0) & ~(S6 < 0)
g[mis] = (g[mis] * 0.3).astype(np.uint8) + np.array([170, 0, 170], np.uint8)
m_ = S6 < 0; g[m_ ^ ndi.binary_erosion(m_)] = (0, 255, 0)
cs, rs = ab2px(np.array([-17.5, 15.5]), np.array([8.5, -5.0]))
Image.fromarray(g).crop((int(min(cs)), int(min(rs)), int(max(cs)), int(max(rs)))).save("renders/a5_dbg_eyes2.png")
INFO["eyes2"] = INFO2
json.dump(INFO, open("a5_eyes2.json", "w"), indent=1, default=float)
if STG2 == "design":
    sys.exit(0)
# ---------------------------------------------------------------- apply (same as a5_eyes.py, on S6)
z = np.load(os.environ.get("IN", "figure_a5c.npz"))
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
D_ball = np.minimum(eyes["eye_L"]["dball"], eyes["eye_R"]["dball"])
hm = np.where(np.isfinite(G["h"]), G["h"], -99.0); S_win = D_ball - 4.5
S_iris = np.minimum(eyes["eye_L"]["S_iris"], eyes["eye_R"]["S_iris"])


def zone_v(Pp, tol=1.5):
    hmv = hmap.sample(hm, G, Pp, -99.0); hP = (Pp - o) @ en
    return (hP > hmv - tol) & (hmap.sample(S_win, G, Pp, 9.0) < 0.0)


n0 = len(F)
for lev in range(3):
    cF0 = V[F].mean(1); ed = np.linalg.norm(V[F] - V[np.roll(F, 1, 1)], axis=2).max(1)
    sl_ = hmap.sample(S6, G, cF0, 9.0); inz = zone_v(cF0)
    sel = inz & (np.abs(sl_) < np.maximum(0.3, ed)) & (ed > 0.05)
    if not sel.any():
        break
    V, F, idx, _ = decal_refine.refine(V, F, np.arange(len(F)), np.zeros(len(F), np.int64), sel)
    lb, RGB, PAR, KIND, PROT = lb[idx], RGB[idx], PAR[idx], KIND[idx], PROT[idx]
    log(f"refine {lev}: {int(sel.sum())} -> {len(F)}")
vm = zone_v(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S6, G, V[vm], 9.0)
V, F, arrs, ncut = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
log("cut", ncut, "->", len(F))
vm = zone_v(V)


def vfield(img, fill=9.0):
    s_ = np.full(len(V), fill); s_[vm] = hmap.sample(img, G, V[vm], fill); return s_[F].mean(1)


f6, fI, fA = vfield(S6), vfield(S_iris), vfield(S_add)
fz = vm[F].all(1); L0 = lb.copy()
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
st = fz & (f6 < 0) & (fI >= 0) & (fA < 0) & (L0 == SK)
lb[st] = BK; PROT[st] = True
cF = V[F].mean(1); relF = cF - o
INFO.update(skin_to_black_mm2=round(float(ar[st].sum()), 3),
            per_eye_mm2={nm: round(float(ar[st & ((relF @ eu < 0) == (nm == "eye_L"))].sum()), 3) for nm in eyes},
            faces=int(len(F)), faces_in=n0, iris_unchanged=bool((lb[fz & (fI < 0)] == L0[fz & (fI < 0)]).all()))
OUT = os.environ.get("OUT", "figure_a5.npz")
np.savez(OUT, v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB,
         parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
Ed = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, cnt = np.unique(Ed, axis=0, return_counts=True)
INFO["edges_not2"] = int((cnt != 2).sum())
json.dump(INFO, open("a5_eyes2.json", "w"), indent=1, default=float)
log(json.dumps({k: INFO[k] for k in ("skin_to_black_mm2", "per_eye_mm2", "faces", "iris_unchanged", "edges_not2")})); log("done")
