"""A4 eyes (A4_BRIEF.md 1): liner like the art on figure_a3e.npz -> figure_a4e.npz.
Re-runs the a3d_lash.py design (same face frame, openings P/N/s, tprof, flick) on figure_a3c (same surface), then:
 - liner INNER edge lowered onto the iris top (art: the iris touches the upper liner, no white crescent above it):
   per arc sample, distance along -N to the iris circle + OVL, max-filtered + gaussian -> one smooth arc;
 - liner OUTER edge = a3d tprof (thin at the inner corner, thick to the outer corner), smoothed; winged flick kept;
 - spikes: black ONLY on the sculpted spike ridges (top-hat TOP > THR2 components touching the band), no designed
   triangles (no flecks beside the ridges); ridges not touching the band stay skin.
Refine (1->4, 3 levels) at the new edge, one conforming cut, mean-vertex labels. Iris black kept; catchlight white
kept (never relabelled).  usage (cwd work/): a4_eyes.py [STAGE=design|apply]"""
import os, sys, json
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
STG = os.environ.get("STAGE", "apply")
src = (HERE / "a3d_lash.py").read_text(encoding="utf-8")
src = src.split("# ---------------------------------------------------------------- apply")[0]
src = src.replace('open("a3d_lash.json", "w")', 'open("a4_design_tmp.json", "w")').replace("renders/a3d_dbg_design.png", "renders/a4_dbg_a3d_design.png")
os.environ["STAGE"] = "apply"
g_ = {"__file__": str(HERE / "a3d_lash.py"), "__name__": "a3d_design"}
exec(compile(src, "a3d_lash_design", "exec"), g_)
eyes, G, hmap, CC, decal_refine, ndi = (g_[k] for k in ("eyes", "G", "hmap", "CC", "decal_refine", "ndi"))
AA, BB, PPM, disk, sdf, o, eu, ev, en, Ri = (g_[k] for k in ("AA", "BB", "PPM", "disk", "sdf", "o", "eu", "ev", "en", "Ri"))
ab2px, tprof, NS, TOP, THR2, hit, Wp, REL = (g_[k] for k in ("ab2px", "tprof", "NS", "TOP", "THR2", "hit", "Wp", "REL"))
log = g_["log"]; SK, BK, WH = 0, 1, 2
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from PIL import Image, ImageDraw
E = lambda k, d: float(os.environ.get(k, d))  # noqa: E731
OVL = E("OVL", "0.06"); INFO = {}
for nm, e in eyes.items():
    P_, N_, s, ic = e["P"], e["N"], e["s"], e["ic"]
    # ray P - t N  vs circle |x - ic| = Ri : smallest t > 0 where the ray enters the circle
    w = P_ - ic; b_ = -(w * N_).sum(1); cc = (w * w).sum(1) - Ri ** 2; disc = b_ ** 2 - cc
    t_in = np.where(disc > 0, -b_ - np.sqrt(np.maximum(disc, 0)), np.nan)
    hitc = np.isfinite(t_in) & (t_in > 0) & (N_[:, 1] > 0.3)
    ktop = int(np.argmin(np.where(P_[:, 1] > ic[1], np.abs(P_[:, 0] - ic[0]), 99.0)))
    t_top = float(t_in[ktop]) if hitc[ktop] else 0.35
    log(nm, "ktop", ktop, P_[ktop].round(2), ic.round(2), "t_in", t_in[ktop], "N", N_[ktop].round(2), "Ri", Ri)
    over = hitc & (np.abs(P_[:, 0] - ic[0]) < E("WSPAN", "0.6") * Ri)   # arc samples over the iris TOP only
    ext = np.where(over, np.minimum(t_in + OVL, 0.35 + E("DMAX", "0.9")), 0.35)
    ext = gaussian_filter1d(ext, 6, mode="nearest")
    ext = np.where(hitc, np.minimum(ext, t_in + OVL + 0.03), ext); ext = np.maximum(gaussian_filter1d(ext, 2, mode="nearest"), 0.35)
    Pin = P_ - ext[:, None] * N_
    Q_ = gaussian_filter1d(P_ + tprof(s)[:, None] * N_, 20, axis=0, mode="nearest"); Q_[-1] = P_[-1] + tprof(s[-1:])[0] * N_[-1]
    im = Image.new("L", (Wp, Wp), 0); dr = ImageDraw.Draw(im)
    def poly(pts):
        c_, r_ = ab2px(pts[:, 0], pts[:, 1]); dr.polygon(list(zip(c_, r_)), fill=255)
    poly(np.vstack([Pin, Q_[::-1]]))
    m_ = int(round(0.32 / (e["sl"][-1] / NS))); k0 = NS - 1 - 2 * m_
    poly(np.vstack([Pin[k0], Q_[k0], e["tipF"], P_[-1], Pin[-1]]))
    band = np.asarray(im) > 127
    # sculpted spike ridges touching the band
    dball = e["dball"]
    rid = hit & (TOP > THR2) & (dball > 0.0) & (dball < 3.8) & ~band
    Lr, nr = ndi.label(rid); touch = np.unique(Lr[ndi.binary_dilation(band, disk(E("TOUCH", "0.35"))) & rid]); touch = touch[touch > 0]
    spk = np.isin(Lr, touch) & ~band
    spk = ndi.binary_opening(spk, disk(0.04))
    M = band | spk
    M = ndi.binary_closing(M, disk(E("BRIDGE", "0.3"))) | band
    e["S4"] = ndi.gaussian_filter(sdf(M), 0.06 * PPM)
    e["ext"] = ext; e["Pin4"] = Pin; e["Q4"] = Q_
    INFO.setdefault("liner_drop_over_iris_mm", {})[nm] = round(float(ext.max() - 0.35), 3)
    INFO.setdefault("spike_ridge_mm2", {})[nm] = round(float(spk.sum() / PPM ** 2), 3)
    INFO.setdefault("liner_mm2", {})[nm] = round(float((e["S4"] < 0).sum() / PPM ** 2), 3)
log("design", INFO)
S4 = np.minimum(eyes["eye_L"]["S4"], eyes["eye_R"]["S4"])
S_open = np.minimum(eyes["eye_L"]["S"], eyes["eye_R"]["S"])
S_iris = np.minimum(eyes["eye_L"]["S_iris"], eyes["eye_R"]["S_iris"]); S_catch = np.minimum(eyes["eye_L"]["S_catch"], eyes["eye_R"]["S_catch"])
# white slivers < ~0.5 mm between the liner and the iris (unprintable, not in the art) -> liner
GAP = E("GAP", "0.25"); sliv = (S4 > 0) & (S4 < GAP) & (S_iris > 0) & (S_iris < GAP) & (S_open < 0)
Mx = ndi.binary_closing((S4 < 0) | sliv | ((S_iris < 0) & ndi.binary_dilation(sliv, disk(0.3))), disk(0.15)) & ~(S_iris < -0.05) | (S4 < 0)
INFO["sliver_to_liner_mm2"] = round(float((Mx & ~(S4 < 0)).sum() / PPM ** 2), 3)
S4 = ndi.gaussian_filter(sdf(Mx), 0.05 * PPM)
D_ball = np.minimum(eyes["eye_L"]["dball"], eyes["eye_R"]["dball"])
gimg = np.stack([(np.clip((REL + 0.15) / 0.4, 0, 1) * 255).astype(np.uint8)] * 3, -1)
mm = S4 < 0; gimg[mm] = (gimg[mm] * 0.45).astype(np.uint8) + np.array([0, 0, 110], np.uint8)
for S_, colr in ((S_open, (0, 255, 0)), (S_iris, (255, 255, 0)), (S4, (255, 0, 0))):
    m_ = S_ < 0; gimg[m_ ^ ndi.binary_erosion(m_)] = colr
cs, rs = ab2px(np.array([-17.5, 15.5]), np.array([8.5, -5.0]))
Image.fromarray(gimg).crop((int(min(cs)), int(min(rs)), int(max(cs)), int(max(rs)))).save("renders/a4_dbg_design.png")
if STG == "design":
    sys.exit(0)
# ---------------------------------------------------------------- apply on figure_a3e
z = np.load(os.environ.get("IN", "figure_a3e.npz"))
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
hm = np.where(np.isfinite(G["h"]), G["h"], -99.0); S_win = D_ball - 4.5


def zone_v(Pp, tol=1.5):
    hmv = hmap.sample(hm, G, Pp, -99.0); hP = (Pp - o) @ en
    return (hP > hmv - tol) & (hmap.sample(S_win, G, Pp, 9.0) < 0.0)


n0 = len(F)
for lev in range(3):
    cF0 = V[F].mean(1); ed = np.linalg.norm(V[F] - V[np.roll(F, 1, 1)], axis=2).max(1)
    sl_ = hmap.sample(S4, G, cF0, 9.0); inz = zone_v(cF0)
    sel = inz & (np.abs(sl_) < np.maximum(0.3, ed)) & (ed > 0.06)
    if not sel.any():
        break
    V, F, idx, _ = decal_refine.refine(V, F, np.arange(len(F)), np.zeros(len(F), np.int64), sel)
    lb, RGB, PAR, KIND, PROT = lb[idx], RGB[idx], PAR[idx], KIND[idx], PROT[idx]
    log(f"refine {lev}: {int(sel.sum())} -> {len(F)}")
vm = zone_v(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S4, G, V[vm], 9.0)
V, F, arrs, ncut = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
log("cut", ncut, "->", len(F))
vm = zone_v(V)


def vfield(img, fill=9.0):
    s_ = np.full(len(V), fill); s_[vm] = hmap.sample(img, G, V[vm], fill); return s_[F].mean(1)


f4, fO, fI, fC, fD = (vfield(x) for x in (S4, S_open, S_iris, S_catch, D_ball))
fz = vm[F].all(1); L0 = lb.copy()
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
catch = fz & (fC < 0) & (fI < 0)
lin = fz & (f4 < 0) & ~catch
lb[lin] = BK
off_skin = fz & (f4 >= 0) & (fO >= 0) & (fD < 4.2) & (L0 == BK) & (fI >= 0)
pass   # A3e spikes kept (they follow the sculpted spikes); old black outside the new liner stays
off_white = fz & (f4 >= 0) & (fO < 0) & (L0 == BK) & (fI >= 0)
lb[off_white] = WH
PROT[lin] = True
INFO.update(white_to_liner_mm2=round(float(ar[lin & (L0 == WH)].sum()), 3), skin_to_liner_mm2=round(float(ar[lin & (L0 == SK)].sum()), 3),
            black_to_skin_mm2=round(float(ar[off_skin].sum()), 3), black_to_white_mm2=round(float(ar[off_white].sum()), 3),
            catch_unchanged=bool((lb[catch] == L0[catch]).all()), faces=int(len(F)), faces_a3e=n0)
np.savez("figure_a4e.npz", v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB,
         parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
Ed = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, cnt = np.unique(Ed, axis=0, return_counts=True)
INFO["edges_not2"] = int((cnt != 2).sum())
json.dump(INFO, open("a4_eyes.json", "w"), indent=1, default=float); log(json.dumps(INFO, default=float)); log("done")
