"""A3e: three eye spot fixes on figure_a3d.npz -> figure_a3e.npz (nothing else changes).
Re-runs the a3d_lash.py design part (same face frame, openings, S_lash) on figure_a3c (same surface), then:
 1 R tab: black inside the R opening outline (the raised-rim 'patch' a3d made lash) -> WHITE, after a conforming cut
   on the opening outline S (smooth upper arc) inside the old patch (+0.3 mm).
 2 L flecks: black faces outside the designed lash outline, the opening and the iris circle, within 6 mm of the L
   opening, in small components (< BROW_MIN mm2, brows are kept) -> SKIN.
 3 slivers: skin faces inside the opening outline (both eyes) -> WHITE (incl. hidden crease faces inside the iris
   circle; iris black + catchlight white faces are never relabelled).
Labels from mean-vertex fields (as a3d). Protect mask kept (new split faces inherit). usage (cwd work/): a3e_fix.py"""
import os, sys, json
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
src = (HERE / "a3d_lash.py").read_text(encoding="utf-8")
src = src.split("# ---------------------------------------------------------------- apply")[0]
src = src.replace('open("a3d_lash.json", "w")', 'open("a3e_design_tmp.json", "w")').replace("renders/a3d_dbg_design.png", "renders/a3e_dbg_design.png")
os.environ["STAGE"] = "apply"
g_ = {"__file__": str(HERE / "a3d_lash.py"), "__name__": "a3d_design"}
exec(compile(src, "a3d_lash_design", "exec"), g_)
eyes, G, hmap, CC, decal_refine, ndi = (g_[k] for k in ("eyes", "G", "hmap", "CC", "decal_refine", "ndi"))
S_lash, AA, BB, PPM, disk, sdf, o, eu, ev, en, Ri, EJ = (g_[k] for k in ("S_lash", "AA", "BB", "PPM", "disk", "sdf", "o", "eu", "ev", "en", "Ri", "EJ"))
log = g_["log"]; SK, BK, WH = 0, 1, 2
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

z = np.load("figure_a3d.npz")
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
n0 = len(F); INFO = {}


def areas(V_, F_):
    return np.linalg.norm(np.cross(V_[F_[:, 1]] - V_[F_[:, 0]], V_[F_[:, 2]] - V_[F_[:, 0]]), axis=1) / 2


hm = np.where(np.isfinite(G["h"]), G["h"], -99.0)


def near_front(Pp, tol):
    return (Pp - o) @ en > hmap.sample(hm, G, Pp, -99.0) - tol


def ffield(img, fill=9.0):          # mean-vertex field (all vertices, projected)
    return hmap.sample(img, G, V, fill)[F].mean(1)


eL, eR = eyes["eye_L"], eyes["eye_R"]
S_iris = np.minimum(eL["S_iris"], eR["S_iris"]); S_catch = np.minimum(eL["S_catch"], eR["S_catch"])
L_in = None
# ---------------------------------------------------------------- 1 R tab: cut on the R opening outline in the old patch
patch = eR["ball"] & ~eR["ballmod"]
tabz = ndi.binary_dilation(patch, disk(0.3)).astype(float)
INFO["R_patch_px_mm2"] = round(float(patch.sum() / PPM ** 2), 3)
vin = (hmap.sample(tabz, G, V, 0.0) > 0.5) & near_front(V, 1.5)
# refine coarse faces at the arc inside the tab zone first
for lev in range(2):
    cF0 = V[F].mean(1); ed = np.linalg.norm(V[F] - V[np.roll(F, 1, 1)], axis=2).max(1)
    sR = hmap.sample(eR["S"], G, cF0, 9.0)
    sel = vin[F].all(1) & (np.abs(sR) < np.maximum(0.3, ed)) & (ed > 0.06)
    if not sel.any():
        break
    V, F, idx, _ = decal_refine.refine(V, F, np.arange(len(F)), np.zeros(len(F), np.int64), sel)
    lb, RGB, PAR, KIND, PROT = lb[idx], RGB[idx], PAR[idx], KIND[idx], PROT[idx]
    vin = (hmap.sample(tabz, G, V, 0.0) > 0.5) & near_front(V, 1.5)
    log(f"tab refine {lev}: {int(sel.sum())} -> {len(F)}")
sv = np.full(len(V), np.nan); sv[vin] = hmap.sample(eR["S"], G, V[vin], 9.0)
V, F, arrs, ncut = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
INFO["tab_cut_faces"] = int(ncut); log("tab cut", ncut, "->", len(F))
L0 = lb.copy(); ar = areas(V, F); cF = V[F].mean(1)
fSR, fSL, fI, fC, fLash = ffield(eR["S"]), ffield(eL["S"]), ffield(S_iris), ffield(S_catch), ffield(S_lash)
front3 = near_front(cF, 3.0)
iris_lock = (fI < 0) & front3
tabF = (hmap.sample(tabz, G, cF, 0.0) > 0.5) & (fSR < 0) & (lb == BK) & ~iris_lock & front3
lb[tabF] = WH
INFO["fix1_R_tab_black_to_white_mm2"] = round(float(ar[tabF].sum()), 3); INFO["fix1_faces"] = int(tabF.sum())
# ---------------------------------------------------------------- 2 L flecks
dL = ffield(eL["dball"]); dR = ffield(eR["dball"])
cand = (lb == BK) & (fLash >= 0) & (fSL >= 0) & (fSR >= 0) & (fI >= 0) & front3
Ed = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; fid3 = np.tile(np.arange(len(F)), 3)
BROW_MIN = float(os.environ.get("BROW_MIN", "1.5"))


def comps(mask):
    ids = np.flatnonzero(mask); m = np.full(len(F), -1); m[ids] = np.arange(len(ids))
    # face adjacency via shared vertex
    vf = coo_matrix((np.ones(3 * len(ids)), (F[ids].ravel(), np.repeat(np.arange(len(ids)), 3))), shape=(len(V), len(ids))).tocsr()
    A = (vf.T @ vf); _, lab = connected_components(A, directed=False); return ids, lab


fixes2 = {}
for nm, dd in (("eye_L", dL), ("eye_R", dR)):
    side = ((cF - o) @ eu < 0) == (nm == "eye_L")
    m = cand & (dd < 6.0) & side
    ids, lab = comps(m); flk = np.zeros(len(F), bool); kept = []
    for c in range(lab.max() + 1 if len(lab) else 0):
        f_ = ids[lab == c]; a_ = float(ar[f_].sum())
        if a_ < BROW_MIN:
            flk[f_] = True
        else:
            kept.append(round(a_, 2))
    fixes2[nm] = (flk, kept, int(lab.max() + 1) if len(lab) else 0)
flkL, keptL, ncL = fixes2["eye_L"]
lb[flkL] = SK
INFO["fix2_L_flecks_black_to_skin_mm2"] = round(float(ar[flkL].sum()), 3); INFO["fix2_faces"] = int(flkL.sum())
INFO["fix2_L_components_fixed"] = int(ncL - len(keptL)); INFO["fix2_L_big_components_kept_mm2"] = keptL
INFO["fix2_R_would_be_mm2_NOT_applied"] = round(float(ar[fixes2["eye_R"][0]].sum()), 3)
# ---------------------------------------------------------------- 3 skin slivers inside the openings
slv = (lb == SK) & ((fSL < 0) | (fSR < 0)) & front3          # skin only: iris black + catchlight white never touched
slvI = slv & iris_lock & (fC >= 0)     # hidden crease faces INSIDE the iris circle render as a white streak across the iris
lb[slv] = WH; lb[slvI] = BK            # -> iris black there; white everywhere else in the opening (and in the catchlight)
INFO["fix3_in_iris_circle_to_black_mm2"] = round(float(ar[slvI].sum()), 3)
INFO["fix3_skin_to_white_mm2"] = {nm: round(float(ar[slv & (((cF - o) @ eu < 0) == (nm == "eye_L"))].sum()), 3) for nm in ("eye_L", "eye_R")}
INFO["fix3_faces"] = int(slv.sum())
INFO["skin_left_in_iris_circle_mm2"] = round(float(ar[(lb == SK) & iris_lock & ((fSL < 0) | (fSR < 0))].sum()), 3)
ic_ = iris_lock & (L0 != SK); INFO["iris_catch_unchanged"] = bool((lb[ic_] == L0[ic_]).all())
INFO["fix3_of_which_in_iris_circle_mm2"] = round(float(ar[slv & iris_lock].sum()), 3)
INFO["changed_faces_vs_cut_a3d"] = int((lb != L0).sum())
np.savez("figure_a3e.npz", v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB,
         parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
np.save("a3e_protect.npy", np.flatnonzero(PROT))
E2 = np.sort(Ed if len(Ed) == 3 * len(F) else np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1)
E2 = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1)
_, cnt = np.unique(E2, axis=0, return_counts=True)
INFO["figure"] = dict(faces_a3d=n0, faces=int(len(F)), edges_not2=int((cnt != 2).sum()), protect=int(PROT.sum()),
                      area_mm2={nm: round(float(ar[lb == k].sum()), 1) for k, nm in ((0, "skin"), (1, "black"), (2, "white"), (3, "gold"), (5, "gem"))})
json.dump(INFO, open("a3e_fix.json", "w"), indent=1, default=float)
log(json.dumps(INFO, default=float)); log("done")
