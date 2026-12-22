"""A11 (owner circles on a10 + art a3_art_eyes: big white sclera on the OUTER side reaching the lash line).
Per eye, face-frame 2D, final rule: inside the lash ring = iris disc (black) + catchlight (white) + everything else
WHITE; the lash object BLACK; outside SKIN.
  LASH = A9 black outside the iris disc that is NOT on the eyeball sphere (|res| > 0.2 mm, A9 fit), closed 0.30 mm,
         holes < 0.6 mm2 filled  (drops A10's triangle and pocket fills; the black dome left of the L iris is eyeball).
  RING interior = fill-holes(closing(LASH + A9 sclera + iris disc, 0.8 mm)) minus LASH.
One smooth cut per boundary; iris disc unchanged.  usage (cwd work/): IN=figure_a10.npz REF=figure_a9.npz OUT=figure_a11.npz"""
import sys, json, os, time
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap
from pipeline import conforming_cut as CC
E = lambda k, d: float(os.environ.get(k, d))  # noqa: E731
t0 = time.time(); SK, BK, WH = 0, 1, 2; INFO = {}; PPM = 60; TOL = E("TOL", "0.8")
z = np.load(os.environ.get("IN", "figure_a10.npz")); r9 = np.load(os.environ.get("REF", "figure_a9.npz"))
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
V9 = r9["v"].astype(np.float64); F9 = r9["f"].astype(np.int64); L9 = r9["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]; SPH = json.load(open("a9_spheres.json"))
log = lambda *a: print(f"[{time.time() - t0:4.0f}s]", *a, flush=True)  # noqa: E731
disk = lambda r: (lambda q: (np.mgrid[-q:q + 1, -q:q + 1] ** 2).sum(0) <= q * q)(max(int(round(r * PPM)), 1))  # noqa: E731
area = lambda V, F: np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2  # noqa: E731


def grid(V, F, ctr, half):
    rl = V[F].mean(1) - o; A_, B_, H_ = rl @ eu, rl @ ev, rl @ en
    keep = (np.abs(A_ - ctr[0]) < half + 1.5) & (np.abs(B_ - ctr[1]) < half + 1.5) & (H_ > -8)
    return hmap.grid(V, F, keep, o, eu, ev, en, ab=ctr, half=half, ppm=PPM)


for nm, e in EJ.items():
    out = -1.0 if nm == "eye_L" else 1.0; ic = np.array(e["iris_c_ab"], float); Ri = float(e["iris_r"])
    ctr = (ic[0] + out * 0.8, ic[1] + 0.3); half = 8.0
    g9 = grid(V9, F9, ctr, half); hit9 = g9["fid"] >= 0; LB9 = np.where(hit9, L9[np.clip(g9["fid"], 0, None)], -1)
    g = grid(V, F, ctr, half); hit = g["fid"] >= 0; LB = np.where(hit, lb[np.clip(g["fid"], 0, None)], -1); W = g["W"]
    jj, ii = np.meshgrid(np.arange(W), np.arange(W)); AA = ctr[0] - half + (jj + .5) / PPM; BB = ctr[1] + half - (ii + .5) / PPM
    rr = np.hypot(AA - ic[0], BB - ic[1]); iris = rr < Ri + 0.1
    cs, rs = np.array(SPH[nm]["c"]), SPH[nm]["r"]
    res = np.where(hit9, np.linalg.norm(np.nan_to_num(g9["P"]) - cs, axis=2) - rs, 9.0)
    onS = hit9 & (np.abs(res) < 0.2)
    BLK = hit9 & (LB9 == BK) & ~iris & (rr < 8.0) & ~onS
    LASH = BLK | ndi.binary_closing(BLK, structure=disk(0.30))
    hol = ndi.binary_fill_holes(LASH) & ~LASH; hl, hk = ndi.label(hol); hs = ndi.sum(hol, hl, range(1, hk + 1)) / PPM ** 2
    LASH |= np.isin(hl, 1 + np.flatnonzero(hs < 0.6)); LASH = ndi.binary_opening(LASH, structure=disk(0.03))
    scl = hit9 & (LB9 == WH) & (rr < 7.0) & ~iris; sl_, _ = ndi.label(scl)
    tch = np.unique(sl_[ndi.binary_dilation(iris, iterations=3) & scl]); scl = np.isin(sl_, tch[tch > 0])
    INT = ndi.binary_fill_holes(ndi.binary_closing(LASH | scl | iris, structure=disk(E("RING", "0.8")))) & ~LASH & ~iris
    # what the ring closing adds beyond the A9 sclera must be eyeball-deep (on or below the sphere, res < 0.2 mm): the lid
    # skin between spike tips sits above the eyeball and stays skin
    INT &= scl | (res < E("DEEP_" + nm, E("DEEP", "0.2")))
    lab_i, _ = ndi.label(INT); keep_i = np.unique(lab_i[ndi.binary_dilation(scl | iris, iterations=2) & INT]); INT = np.isin(lab_i, keep_i[keep_i > 0])
    INT = ndi.binary_opening(INT, structure=disk(0.05))
    sd = lambda m: ndi.gaussian_filter((ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / PPM, 0.04 * PPM)  # noqa: E731
    SL, SI = sd(LASH), sd(INT | iris)
    near = ndi.binary_dilation(LASH | INT | iris, structure=disk(1.0))
    hair = hit & (LB == WH) & ~ndi.binary_dilation(INT | iris, iterations=2); hlb, _ = ndi.label(hair)
    hb = np.unique(np.r_[hlb[0], hlb[-1], hlb[:, 0], hlb[:, -1]]); hairm = ndi.binary_dilation(np.isin(hlb, hb[hb > 0]), iterations=3)
    hfi = np.where(hit, g["h"], -99.0); nearf = (near & ~hairm).astype(np.float32)

    def vis(P):
        return ((P - o) @ en > hmap.sample(hfi, g, P, -99.0) - TOL) & (hmap.sample(nearf, g, P, 0.0) > 0.5)
    for S in (SL, SI):
        vm = vis(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S, g, V[vm], 9.0)
        V, F, arrs, _ = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
    vm = vis(V); fz = vm[F].all(1); cF = V[F].mean(1)
    sL = np.full(len(V), 9.0); sL[vm] = hmap.sample(SL, g, V[vm], 9.0); fL = sL[F].mean(1)
    sI = np.full(len(V), 9.0); sI[vm] = hmap.sample(SI, g, V[vm], 9.0); fI = sI[F].mean(1)
    irF = np.hypot((cF - o) @ eu - ic[0], (cF - o) @ ev - ic[1]) < Ri + 0.1
    ar = area(V, F); old = lb.copy()
    inL = fz & (fL < 0) & ~irF; inI = fz & (fI < 0) & ~inL & ~irF; outs = fz & (fL >= 0) & (fI >= 0) & ~irF & np.isin(lb, [WH, BK])
    if os.environ.get("ONLY_SKIN_TO_WHITE"):   # A14: only eyeball skin -> white inside the ring, nothing else touched
        inI = inI & (old == SK); inL = np.zeros_like(inL); outs = np.zeros_like(outs)
    lb[inL] = BK; lb[inI] = WH; lb[outs] = SK; PROT[inL | inI | outs] = True
    INFO[nm] = dict(black_to_white=round(float(ar[inI & (old == BK)].sum()), 3), skin_to_white=round(float(ar[inI & (old == SK)].sum()), 3),
                    to_black=round(float(ar[inL & (old != BK)].sum()), 3), to_skin=round(float(ar[outs & (old != SK)].sum()), 3),
                    CHECK1_skin_inside_ring_mm2=round(float(ar[inI & (lb == SK)].sum()), 4),
                    CHECK2_skin_white_in_lash_mm2=round(float(ar[inL & np.isin(lb, [SK, WH])].sum()), 4),
                    CHECK3_black_inside_ring_not_iris_not_lash_mm2=round(float(ar[inI & (lb == BK)].sum()), 4),
                    lash_mm2=round(float(LASH.sum() / PPM ** 2), 2), ring_white_mm2=round(float(INT.sum() / PPM ** 2), 2))
    log(nm, INFO[nm])
OUT = os.environ.get("OUT", "figure_a11.npz")
np.savez(OUT, v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB, parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
Ed = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, cnt = np.unique(Ed, axis=0, return_counts=True)
INFO["edges_not2"] = int((cnt != 2).sum()); INFO["faces"] = int(len(F)); json.dump(INFO, open(os.environ.get("JSON", "a11_eyes.json"), "w"), indent=1)
log("saved", OUT, INFO["edges_not2"], INFO["faces"])
