"""A8 (owner circles on a7_face_front: "where the clay are still skin ... see how we traced and coloured frames in
family"): raised clay as ONE connected 3D object, painted whole (top, walls, undersides), like family frames.py.
3D relief of a vertex = its height along the face normal minus the base surface (grey opening of the front height
map, R) at its projection: every face of a raised piece (also hidden walls/undersides) sits above the base, the skin
around it does not.  One conforming cut at relief = THR (the foot).  Eyes: skin faces above the foot, connected to the
current black liner (iris disk excluded), -> black; below the sclera (lower lid rim) only components reaching > LOWH2
(the bumps).  Brow_L inner tip: skin above the foot connected to the white pad -> white.  Sclera/iris/catchlight kept.
usage (cwd work/): IN=figure_a7.npz OUT=figure_a8.npz a8_objects.py"""
import sys, json, os, time
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap
from pipeline import conforming_cut as CC
E = lambda k, d: float(os.environ.get(k, d))  # noqa: E731
t0 = time.time(); SK, BK, WH = 0, 1, 2; INFO = {}
THR, LOWH2 = E("THR", "0.05"), E("LOWH2", "0.18")
z = np.load(os.environ.get("IN", "figure_a7.npz"))
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]


def comps(F, m, nV):
    Ed = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; fi = np.tile(np.arange(len(F)), 3); Ed.sort(1)
    key = Ed[:, 0] * nV + Ed[:, 1]; oo = np.argsort(key, kind="stable"); k_ = key[oo]; f_ = fi[oo]; sm = k_[1:] == k_[:-1]
    a_, b_ = f_[:-1][sm], f_[1:][sm]; ok = m[a_] & m[b_]
    return connected_components(coo_matrix((np.ones(ok.sum()), (a_[ok], b_[ok])), shape=(len(F), len(F))), directed=False)[1]


REG = []
for nm, e in EJ.items():
    out = -1.0 if nm == "eye_L" else 1.0; ic = np.array(e["iris_c_ab"], float)
    REG.append(dict(nm=nm, ctr=(ic[0] + out * 0.8, ic[1] + 0.5), half=8.0, ppm=60, R=0.7, tgt=BK, ic=ic, Ri=float(e["iris_r"]), out=out))
if not os.environ.get("SKIPBROW"): REG.append(dict(nm="brow_L", ctr=(-3.0, 5.6), half=2.6, ppm=60, R=1.5, tgt=WH, box=(-5.6, -0.4, 3.0, 8.0)))
for R_ in REG:
    nm = R_["nm"]; ctr = R_["ctr"]; half = R_["half"]; PPM = R_["ppm"]
    rl = V[F].mean(1) - o; A_, B_, H_ = rl @ eu, rl @ ev, rl @ en
    keep = (np.abs(A_ - ctr[0]) < half + 1.5) & (np.abs(B_ - ctr[1]) < half + 1.5) & (H_ > -8)
    g = hmap.grid(V, F, keep, o, eu, ev, en, ab=tuple(ctr), half=half, ppm=PPM)
    fid = g["fid"]; hit = fid >= 0; Wg = g["W"]
    hf = np.where(hit, g["h"], np.nanmin(np.where(hit, g["h"], np.nan)))
    s = 2; rs = max(int(R_["R"] * PPM / s), 1); yy, xx = np.mgrid[-rs:rs + 1, -rs:rs + 1]
    base = ndi.zoom(ndi.grey_opening(hf[::s, ::s], footprint=xx ** 2 + yy ** 2 <= rs * rs), s, order=1)[:Wg, :Wg]
    base = np.where(hit, base, 99.0)
    LB = np.where(hit, lb[np.clip(fid, 0, None)], -1)
    jj, ii = np.meshgrid(np.arange(Wg), np.arange(Wg))
    AA = ctr[0] - half + (jj + 0.5) / PPM; BB = ctr[1] + half - (ii + 0.5) / PPM
    if R_["tgt"] == BK:
        ic, Ri = R_["ic"], R_["Ri"]
        rr = np.hypot(AA - ic[0], BB - ic[1])
        EB = ((LB == WH) | (rr < Ri + 0.02)) & (rr < 6.5); EB = ndi.binary_fill_holes(ndi.binary_closing(EB, iterations=2) | EB)
        # below the sclera (lower lid rim + bumps): pixels with eyeball within 1.2 mm above them, under the iris centre
        k = int(1.2 * PPM); st = np.zeros((2 * k + 1, 1), bool); st[:k + 1] = True
        low = ndi.binary_dilation(EB, structure=st) & ~EB & (BB < ic[1])
        win = (rr < 8.3).astype(np.float32); lowf = low.astype(np.float32)
    else:
        x0, x1, y0, y1 = R_["box"]; win = ((AA > x0) & (AA < x1) & (BB > y0) & (BB < y1)).astype(np.float32); lowf = np.zeros_like(win)
    # 3D relief per vertex (all vertices whose projection lands in the window and that lie in front of the base - 0.3)
    rv_ = (V - o) @ en
    wv = hmap.sample(win, g, V, 0.0) > 0.5
    bv = hmap.sample(base, g, V, 99.0)
    hv = hmap.sample(np.where(hit, hf, -99.0), g, V, -99.0)
    rel3 = rv_ - bv
    wv &= (bv < 50) & (rv_ > hv - 1.5)          # inside the window and within 1.5 mm of the front surface
    sv = np.full(len(V), np.nan); sv[wv] = rel3[wv] - THR
    nf0 = len(F)
    V, F, arrs, ncut = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
    rv_ = (V - o) @ en; bv = hmap.sample(base, g, V, 99.0); hv = hmap.sample(np.where(hit, hf, -99.0), g, V, -99.0)
    wv = (hmap.sample(win, g, V, 0.0) > 0.5) & (bv < 50) & (rv_ > hv - 1.5)
    rel3 = np.where(wv, rv_ - bv, -9.0)
    fin = wv[F].all(1); fR = rel3[F].mean(1); cF = V[F].mean(1)
    ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    above = fin & (fR > THR)
    cand = above & (lb == SK)
    tg = fin & (lb == R_["tgt"])
    if R_["tgt"] == BK:
        fa, fb = (cF - o) @ eu, (cF - o) @ ev; rrF = np.hypot(fa - ic[0], fb - ic[1])
        tg &= rrF > Ri + 0.1                       # liner, not the iris disk
        cand &= rrF > Ri + 0.1
        lowF = hmap.sample(lowf, g, cF, 0.0) > 0.5
        # lower rim / bumps: own components, kept only where the clay reaches the bump core height
        cl_lo = comps(F, (cand | tg) & lowF, len(V)); mx = np.zeros(cl_lo.max() + 1); np.maximum.at(mx, cl_lo[cand & lowF], fR[cand & lowF])
        keep_lo = cand & lowF & (mx[cl_lo] > LOWH2)
        cl = comps(F, (cand | tg) & ~lowF, len(V)); seed = np.zeros(cl.max() + 1, bool); seed[cl[tg & ~lowF]] = True
        paint = (cand & ~lowF & seed[cl]) | keep_lo
        side = (fa - ic[0]) * R_["out"]
        INFO[nm] = dict(outer_mm2=round(float(ar[paint & (side > 1.5)].sum()), 3), inner_mm2=round(float(ar[paint & (side < -1.5)].sum()), 3),
                        middle_mm2=round(float(ar[paint & (np.abs(side) <= 1.5)].sum()), 3), lower_bumps_mm2=round(float(ar[keep_lo].sum()), 3))
        left = cand & ~paint
        INFO[nm]["raised_skin_left_mm2"] = round(float(ar[left].sum()), 3)
        INFO[nm]["raised_skin_left_lower_rim_mm2"] = round(float(ar[left & lowF].sum()), 3)
        INFO[nm]["raised_skin_left_gt0.1mm_not_lowrim_mm2"] = round(float(ar[left & ~lowF & (fR > 0.1)].sum()), 3)
    else:
        cl = comps(F, cand | tg, len(V)); seed = np.zeros(cl.max() + 1, bool); seed[cl[tg]] = True
        paint = cand & seed[cl]
        INFO[nm] = dict(underside_tip_mm2=round(float(ar[paint].sum()), 3), raised_skin_left_mm2=round(float(ar[cand & ~paint].sum()), 3))
    lb[paint] = R_["tgt"]; PROT[paint] = True
    INFO[nm]["cut_faces_added"] = int(len(F) - nf0)
    print(nm, INFO[nm], f"{time.time()-t0:.0f}s", flush=True)
np.savez(os.environ.get("OUT", "figure_a8.npz"), v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB,
         parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
Ed = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, cnt = np.unique(Ed, axis=0, return_counts=True)
INFO["edges_not2"] = int((cnt != 2).sum()); INFO["faces"] = int(len(F))
json.dump(INFO, open(os.environ.get("JSON", "a8_objects.json"), "w"), indent=1); print(INFO["edges_not2"], INFO["faces"], f"{time.time()-t0:.0f}s")
