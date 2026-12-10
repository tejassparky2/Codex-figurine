"""A5 eyes (owner 2026-12-10: "Please match anime eyes lashes 1:1 with art"): lash STROKES traced from the art.
Re-runs the a3d_lash.py design (same face frame, hmap 50 px/mm, openings P/N/s, iris) like a4_eyes.py, then:
 - per eye an affine art px -> face frame (a, b) from 4 anchors (inner corner, outer corner, iris centre, opening
   bottom at the iris column), art (approved/elf_staff_art.png) vs model opening;
 - every art lash stroke (upper strokes, wing, lower strokes; traced by hand from 7x art crops, art px) -> a curved,
   tapered stroke in mm: width >= 0.45 mm at the tip (printable >= 0.4), 0.65 mm at the base, base pushed 0.35 mm
   into the liner / lid edge so it is attached; never inside the eye opening or the iris;
 - refine (1->4) at the stroke edges, one conforming cut on the stroke SDF, skin -> black only (whites, iris,
   catchlight, hair untouched). A4 liner and the sculpted spikes stay (spikes are tall clay: not flat enough to
   read as skin) and are reported.
usage (cwd work/): IN=figure_a5c.npz OUT=figure_a5.npz a5_eyes.py [STAGE=design|apply]"""
import os, sys, json
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
STG = os.environ.get("STAGE", "apply")
src = (HERE / "a3d_lash.py").read_text(encoding="utf-8")
src = src.split("# ---------------------------------------------------------------- apply")[0]
src = src.replace('open("a3d_lash.json", "w")', 'open("a5_design_tmp.json", "w")').replace("renders/a3d_dbg_design.png", "renders/a5_dbg_a3d_design.png")
os.environ["STAGE"] = "apply"
g_ = {"__file__": str(HERE / "a3d_lash.py"), "__name__": "a3d_design"}
exec(compile(src, "a3d_lash_design", "exec"), g_)
eyes, G, hmap, CC, decal_refine, ndi = (g_[k] for k in ("eyes", "G", "hmap", "CC", "decal_refine", "ndi"))
AA, BB, PPM, disk, sdf, o, eu, ev, en = (g_[k] for k in ("AA", "BB", "PPM", "disk", "sdf", "o", "eu", "ev", "en"))
ab2px, TOP, THR2, hit, Wp, REL, LBpx = (g_[k] for k in ("ab2px", "TOP", "THR2", "hit", "Wp", "REL", "LBpx"))
log = g_["log"]; SK, BK, WH = 0, 1, 2
from PIL import Image, ImageDraw
E = lambda k, d: float(os.environ.get(k, d))  # noqa: E731
W_TIP, W_BASE, PUSH = E("W_TIP", "0.45"), E("W_BASE", "0.65"), E("PUSH", "0.35")
# ---- art (px in approved/elf_staff_art.png, 852 x 1846), traced from 7x crops (renders in scratch); outer corner of
# eye_L is image-LEFT, of eye_R image-RIGHT.  anchors: inner corner, outer corner, opening top (liner inner edge) and
# opening bottom at the iris column. Then every stroke BASE is snapped along the ray from the iris centre: upper
# strokes onto the outer edge of the liner (A4 black band), lower strokes onto the lower lid edge (opening boundary);
# the stroke vector (tip - base) keeps the art's length and direction.
ART = {
    "eye_L": dict(anch=[(395, 878), (317, 856), (366, 825), (366, 896)],
                  up=[((341, 815), (336.5, 805.3), "U1"), ((325, 818), (315.5, 810.8), "U2"), ((313, 825), (305.8, 820), "U3"),
                      ((306, 838), (296.7, 834.7), "W wing"), ((308, 848), (302.5, 851), "U5")],
                  lo=[((319, 867), (310.8, 871), "D1"), ((323, 877), (316, 881.3), "D2"), ((329, 884), (324, 888.8), "D3"), ((337, 889), (332.5, 894), "D4")]),
    "eye_R": dict(anch=[(467, 887), (560, 866), (514, 829), (514, 900)],
                  up=[((535, 827), (543.8, 816.8), "U1"), ((553, 831), (563.2, 824.3), "U2"), ((563, 840), (572, 837.9), "U3"),
                      ((567, 852), (577, 851), "W wing")],
                  lo=[((559, 876), (567, 878.5), "D1"), ((551, 886), (556, 890.5), "D2"), ((542, 892), (546.2, 898.5), "D3"), ((531, 897), (534.5, 902.5), "D4")]),
}
INFO = {}
Mst = {}
# current labels (IN npz, e.g. figure_a5c = A4 liner) on the hmap grid: nearest face centroid of the 3D hit point
from scipy.spatial import cKDTree
_zc = np.load(os.environ.get("IN", "figure_a5c.npz")); _Vc = _zc["v"].astype(float); _Fc = _zc["f"]; _cc = _Vc[_Fc].mean(1)
_near = np.linalg.norm(_cc - o, axis=1) < 26
_kd = cKDTree(_cc[_near]); _Lc = _zc["l"][_near]
LBcur = np.full(AA.shape, -1, np.int64); _pp = G["P"][hit]; _, _kk = _kd.query(_pp, workers=-1); LBcur[hit] = _Lc[_kk]
LINER = hit & (LBcur == BK)
for nm, e in eyes.items():
    P_, ic = e["P"], e["ic"]
    col = np.flatnonzero(np.abs(AA[0] - ic[0]) < 0.05)
    bcol = BB[:, col][e["ball"][:, col]]
    m_anch = np.array([P_[0], P_[-1], [ic[0], bcol.max()], [ic[0], bcol.min()]])
    a_anch = np.array(ART[nm]["anch"], float)
    X = np.c_[a_anch, np.ones(4)]
    Maff, res, *_ = np.linalg.lstsq(X, m_anch, rcond=None)
    fit = X @ Maff; err = np.linalg.norm(fit - m_anch, axis=1)
    INFO.setdefault("anchor_fit_err_mm", {})[nm] = err.round(3).tolist()
    tr = lambda p: np.c_[np.atleast_2d(p), np.ones(len(np.atleast_2d(p)))] @ Maff  # noqa: E731
    im = Image.new("L", (Wp, Wp), 0); dr = ImageDraw.Draw(im)
    strokes = []
    for kind in ("up", "lo"):
        for base, tip, lab in ART[nm][kind]:
            b_, t_ = tr(base)[0], tr(tip)[0]
            vec = t_ - b_
            ray = (b_ - ic) / np.linalg.norm(b_ - ic); rr_ = np.arange(0.5, 9.0, 0.01)
            pts = ic[None] + np.outer(rr_, ray)
            inside = g_["samp"](e["S"], pts[:, 0], pts[:, 1]) < 0
            i_open = np.flatnonzero(~inside)[0] if (~inside).any() else 0
            if kind == "up":
                blk = g_["samp"](LINER.astype(float), pts[:, 0], pts[:, 1]) > 0.5
                j = i_open
                while j + 1 < len(rr_) and blk[j + 1]:
                    j += 1
                gap = 0
                while j + 1 + gap < len(rr_) and not blk[j + 1 + gap] and gap < 15:   # bridge tiny gaps
                    gap += 1
                if j + 1 + gap < len(rr_) and blk[j + 1 + gap]:
                    j += 1 + gap
                    while j + 1 < len(rr_) and blk[j + 1]:
                        j += 1
                b_ = pts[j]
            else:
                b_ = pts[i_open] + 0.03 * ray
            t_ = b_ + vec
            d = t_ - b_; Ls = np.linalg.norm(d); u = d / Ls; nrm = np.array([-u[1], u[0]])
            # push the base into the liner / lid: toward the iris centre
            toward = (ic - b_) / np.linalg.norm(ic - b_); b0 = b_ + PUSH * toward
            # gentle curve: bend toward the outer corner side (control point offset 12 % of the length)
            outer_dir = np.sign(P_[-1][0] - ic[0]); bend = nrm if (nrm[0] * outer_dir) > 0 else -nrm
            tt = np.linspace(0, 1, 24)
            ctrl = (b0 + t_) / 2 + 0.12 * Ls * bend
            C = np.outer((1 - tt) ** 2, b0) + np.outer(2 * (1 - tt) * tt, ctrl) + np.outer(tt ** 2, t_)
            Tg = np.gradient(C, axis=0); Tg /= np.linalg.norm(Tg, axis=1, keepdims=True); Ng = np.c_[-Tg[:, 1], Tg[:, 0]]
            w = (W_BASE + (W_TIP - W_BASE) * tt) / 2
            poly = np.vstack([C + w[:, None] * Ng, (C - w[:, None] * Ng)[::-1]])
            c_, r_ = ab2px(poly[:, 0], poly[:, 1]); dr.polygon(list(zip(c_, r_)), fill=255)
            ct, rt = ab2px(np.array([t_[0]]), np.array([t_[1]])); rr = W_TIP / 2 * PPM
            dr.ellipse([ct[0] - rr, rt[0] - rr, ct[0] + rr, rt[0] + rr], fill=255)
            strokes.append(dict(label=lab, kind=kind, base_ab=np.round(b_, 2).tolist(), tip_ab=np.round(t_, 2).tolist(), length_mm=round(float(Ls + PUSH), 2)))
    M = (np.asarray(im) > 127) & ~(e["S_iris"] < 0.05)       # only SKIN faces turn black (whites / iris kept)
    Mst[nm] = M
    e["strokes"] = strokes; e["Maff"] = Maff
    INFO.setdefault("strokes", {})[nm] = strokes
    INFO.setdefault("stroke_count", {})[nm] = dict(art_upper=len(ART[nm]["up"]), art_lower=len(ART[nm]["lo"]))
    INFO.setdefault("stroke_mask_mm2", {})[nm] = round(float(M.sum() / PPM ** 2), 2)
    # off-art sculpted spikes: A4 black ridge pixels (outside the opening) > 0.35 mm from every art stroke
    far = ndi.distance_transform_edt(~M) / PPM > 0.35
    spk = hit & (LBcur == BK) & (TOP > THR2) & (e["dball"] > 0.4) & (e["dball"] < 4.0) & far
    lbl, nl = ndi.label(spk); offs = []
    for ci in range(1, nl + 1):
        mm_ = lbl == ci; a_ = mm_.sum() / PPM ** 2
        if a_ < 0.05:
            continue
        offs.append(dict(mm2=round(float(a_), 2), at_ab=[round(float(AA[mm_].mean()), 2), round(float(BB[mm_].mean()), 2)],
                         top_mm=round(float(TOP[mm_].max()), 2)))
    INFO.setdefault("offart_sculpted_spikes_kept_black", {})[nm] = offs
S5 = ndi.gaussian_filter(sdf(Mst["eye_L"] | Mst["eye_R"]), 0.04 * PPM)
log("design", json.dumps({k: INFO[k] for k in ("anchor_fit_err_mm", "stroke_mask_mm2", "offart_sculpted_spikes_kept_black")}))
# debug: relief grey + A4 black (blue) + strokes (red outline) + openings (green)
gimg = np.stack([(np.clip((REL + 0.15) / 0.4, 0, 1) * 255).astype(np.uint8)] * 3, -1)
bk = hit & (LBcur == BK); gimg[bk] = (gimg[bk] * 0.4).astype(np.uint8) + np.array([0, 0, 120], np.uint8)
mm = S5 < 0; gimg[mm] = (gimg[mm] * 0.4).astype(np.uint8) + np.array([150, 0, 0], np.uint8)
for nm, e in eyes.items():
    m_ = e["S"] < 0; gimg[m_ ^ ndi.binary_erosion(m_)] = (0, 255, 0)
cs, rs = ab2px(np.array([-17.5, 15.5]), np.array([8.5, -5.0]))
Image.fromarray(gimg).crop((int(min(cs)), int(min(rs)), int(max(cs)), int(max(rs)))).save("renders/a5_dbg_eye_design.png")
json.dump(INFO, open("a5_eyes.json", "w"), indent=1, default=float)
if STG == "design":
    sys.exit(0)
# ---------------------------------------------------------------- apply
z = np.load(os.environ.get("IN", "figure_a5c.npz"))
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
D_ball = np.minimum(eyes["eye_L"]["dball"], eyes["eye_R"]["dball"])
hm = np.where(np.isfinite(G["h"]), G["h"], -99.0); S_win = D_ball - 4.5
S_iris = np.minimum(eyes["eye_L"]["S_iris"], eyes["eye_R"]["S_iris"]); S_open = np.minimum(eyes["eye_L"]["S"], eyes["eye_R"]["S"])


def zone_v(Pp, tol=1.5):
    hmv = hmap.sample(hm, G, Pp, -99.0); hP = (Pp - o) @ en
    return (hP > hmv - tol) & (hmap.sample(S_win, G, Pp, 9.0) < 0.0)


n0 = len(F)
for lev in range(3):
    cF0 = V[F].mean(1); ed = np.linalg.norm(V[F] - V[np.roll(F, 1, 1)], axis=2).max(1)
    sl_ = hmap.sample(S5, G, cF0, 9.0); inz = zone_v(cF0)
    sel = inz & (np.abs(sl_) < np.maximum(0.3, ed)) & (ed > 0.05)
    if not sel.any():
        break
    V, F, idx, _ = decal_refine.refine(V, F, np.arange(len(F)), np.zeros(len(F), np.int64), sel)
    lb, RGB, PAR, KIND, PROT = lb[idx], RGB[idx], PAR[idx], KIND[idx], PROT[idx]
    log(f"refine {lev}: {int(sel.sum())} -> {len(F)}")
vm = zone_v(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S5, G, V[vm], 9.0)
V, F, arrs, ncut = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
log("cut", ncut, "->", len(F))
vm = zone_v(V)


def vfield(img, fill=9.0):
    s_ = np.full(len(V), fill); s_[vm] = hmap.sample(img, G, V[vm], fill); return s_[F].mean(1)


f5, fI, fO = (vfield(x) for x in (S5, S_iris, S_open))
fz = vm[F].all(1); L0 = lb.copy()
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
st = fz & (f5 < 0) & (fI >= 0) & (L0 == SK)
lb[st] = BK; PROT[st] = True
cF = V[F].mean(1); relF = cF - o
INFO.update(skin_to_stroke_mm2=round(float(ar[st].sum()), 3),
            per_eye_mm2={nm: round(float(ar[st & ((relF @ eu < 0) == (nm == "eye_L"))].sum()), 3) for nm in eyes},
            faces=int(len(F)), faces_in=n0, iris_unchanged=bool((lb[fz & (fI < 0)] == L0[fz & (fI < 0)]).all()))
OUT = os.environ.get("OUT", "figure_a5.npz")
np.savez(OUT, v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB,
         parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
Ed = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, cnt = np.unique(Ed, axis=0, return_counts=True)
INFO["edges_not2"] = int((cnt != 2).sum())
json.dump(INFO, open("a5_eyes.json", "w"), indent=1, default=float); log(json.dumps({k: INFO[k] for k in ("skin_to_stroke_mm2", "per_eye_mm2", "faces", "iris_unchanged", "edges_not2")})); log("done")
