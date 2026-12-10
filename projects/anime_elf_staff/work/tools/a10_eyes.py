"""A10 (owner on a9: "lashes should be black not skin or white; eye inside should be white not skin"). Owner rule,
overrides the A9 sphere rule.  Per eye in the face-frame 2D view:
  LASH = every black pixel outside the iris disc (liner, lid ridge, spikes, wings, lower bumps), closed 0.30 mm so the
         skin/white pockets between spikes and between liner and spike are inside, holes < 0.6 mm2 filled; LEFT eye:
         + the sclera above the iris centre line on the outer side (the white triangle, owner).
  OPEN = fill-holes(eyeball sphere opening (A9 fit) + sclera white + iris disc + lash) minus LASH.
  Faces: inside LASH -> black, inside OPEN (not iris disc) -> white, white/black within 1 mm outside both -> skin.
  One smooth cut per boundary (SDF, gaussian 0.04 mm).  Iris + catchlight unchanged.
usage (cwd work/): IN=figure_a9.npz OUT=figure_a10.npz a10_eyes.py"""
import sys, json, os, time
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap
from pipeline import conforming_cut as CC
from PIL import Image
E = lambda k, d: float(os.environ.get(k, d))  # noqa: E731
t0 = time.time(); SK, BK, WH = 0, 1, 2; INFO = {}; PPM = 60; TOL = E("TOL", "0.8"); CLO = E("CLO", "0.30")
z = np.load(os.environ.get("IN", "figure_a9.npz"))
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]
SPH = json.load(open("a9_spheres.json")) if os.path.exists("a9_spheres.json") else None
log = lambda *a: print(f"[{time.time() - t0:4.0f}s]", *a, flush=True)  # noqa: E731
disk = lambda r: (lambda q: (np.mgrid[-q:q + 1, -q:q + 1] ** 2).sum(0) <= q * q)(max(int(round(r * PPM)), 1))  # noqa: E731


def area(V, F):
    return np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2


dbg = []
for nm, e in EJ.items():
    out = -1.0 if nm == "eye_L" else 1.0; ic = np.array(e["iris_c_ab"], float); Ri = float(e["iris_r"])
    ctr = (ic[0] + out * 0.8, ic[1] + 0.3); half = 8.0
    rl = V[F].mean(1) - o; A_, B_, H_ = rl @ eu, rl @ ev, rl @ en
    keep = (np.abs(A_ - ctr[0]) < half + 1.5) & (np.abs(B_ - ctr[1]) < half + 1.5) & (H_ > -8)
    g = hmap.grid(V, F, keep, o, eu, ev, en, ab=ctr, half=half, ppm=PPM); fid = g["fid"]; hit = fid >= 0; W = g["W"]
    LB = np.where(hit, lb[np.clip(fid, 0, None)], -1)
    jj, ii = np.meshgrid(np.arange(W), np.arange(W)); AA = ctr[0] - half + (jj + .5) / PPM; BB = ctr[1] + half - (ii + .5) / PPM
    rr = np.hypot(AA - ic[0], BB - ic[1]); side = (AA - ic[0]) * out
    iris = rr < Ri + 0.1
    # eyeball sphere opening (A9 fit, recomputed: within 0.2 mm, component at the iris)
    cs, rs = np.array(SPH[nm]["c"]), SPH[nm]["r"]
    res = np.where(hit, np.linalg.norm(np.nan_to_num(g["P"]) - cs, axis=2) - rs, 9.0)
    on = ndi.binary_opening(hit & (np.abs(res) < 0.2) & (rr < 7.0), iterations=3); lab, _ = ndi.label(on)
    cen = lab[(rr < Ri + 1.0) & (rr > Ri - 0.5)]; cen = cen[cen > 0]
    Osph = ndi.binary_fill_holes(lab == np.bincount(cen).argmax()) if len(cen) else np.zeros_like(hit)
    # LASH
    BLK = hit & (LB == BK) & ~iris & (rr < 8.0)
    LASH = BLK | ndi.binary_closing(BLK, structure=disk(CLO))
    hol = ndi.binary_fill_holes(LASH) & ~LASH; hl, hk = ndi.label(hol); hs = ndi.sum(hol, hl, range(1, hk + 1)) / PPM ** 2
    LASH |= np.isin(hl, 1 + np.flatnonzero(hs < 0.6))
    # sclera white component(s) touching the iris disc
    scl = hit & (LB == WH) & (rr < 7.0) & ~iris; sl_, sk_ = ndi.label(scl)
    tch = np.unique(sl_[ndi.binary_dilation(iris, iterations=3) & scl]); scl = np.isin(sl_, tch[tch > 0])
    OPEN = ndi.binary_fill_holes(Osph | scl | iris | LASH) & ~LASH & ~iris
    OPEN &= ~ndi.binary_opening(OPEN & (rr > 7.0), iterations=2)          # nothing far out
    if nm == "eye_L":   # owner: the white triangle at the upper-outer corner is lash -> black
        oy, ox = np.nonzero(OPEN & (side > 0)); kk = np.argmax(side[oy, ox]); st, bt = side[oy[kk], ox[kk]], BB[oy[kk], ox[kk]]
        lineb = ic[1] + (bt - ic[1]) * np.clip((side - Ri) / max(st - Ri, 1e-3), 0, 1)   # iris edge at the centre line -> outer corner tip
        TRI = OPEN & (side > 0) & (BB > lineb) & ~iris
        INFO.setdefault(nm, {})["triangle_line"] = dict(tip_side=round(float(st), 2), tip_db=round(float(bt - ic[1]), 2))
        LASH |= TRI; OPEN &= ~TRI; INFO.setdefault(nm, {})["triangle_px_mm2"] = round(float(TRI.sum() / PPM ** 2), 3)
    OPEN = ndi.binary_opening(OPEN, structure=disk(0.05))
    # skin pockets between the lash and the eye opening (outer corner between the upper wing and the lower spikes):
    # closing of lash + opening (0.6 mm), only within 1.0 mm of the opening -> lash (black)
    ALL = LASH | OPEN | iris
    POC = ndi.binary_closing(ALL, structure=disk(E("POC", "0.6"))) & ~ALL & hit & (ndi.distance_transform_edt(~OPEN) / PPM < 1.0)
    LASH |= POC; INFO.setdefault(nm, {})["pockets_px_mm2"] = round(float(POC.sum() / PPM ** 2), 3)
    sd = lambda m: ndi.gaussian_filter((ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / PPM, 0.04 * PPM)  # noqa: E731
    SL, SO = sd(LASH), sd(OPEN | iris)
    near = ndi.binary_dilation(LASH | OPEN | iris, structure=disk(1.0))
    hair = hit & (LB == WH) & ~scl; hlb, _ = ndi.label(hair); hb = np.unique(np.r_[hlb[0], hlb[-1], hlb[:, 0], hlb[:, -1]])
    hairm = ndi.binary_dilation(np.isin(hlb, hb[hb > 0]), iterations=3)
    hfi = np.where(hit, g["h"], -99.0); nearf = (near & ~hairm).astype(np.float32)

    def vis(P):
        return ((P - o) @ en > hmap.sample(hfi, g, P, -99.0) - TOL) & (hmap.sample(nearf, g, P, 0.0) > 0.5)
    for S in (SL, SO):
        vm = vis(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S, g, V[vm], 9.0)
        V, F, arrs, _ = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
    vm = vis(V); fz = vm[F].all(1); cF = V[F].mean(1)
    sL = np.full(len(V), 9.0); sL[vm] = hmap.sample(SL, g, V[vm], 9.0); fL = sL[F].mean(1)
    sO = np.full(len(V), 9.0); sO[vm] = hmap.sample(SO, g, V[vm], 9.0); fO = sO[F].mean(1)
    rrF = np.hypot((cF - o) @ eu - ic[0], (cF - o) @ ev - ic[1]); irF = rrF < Ri + 0.1
    ar = area(V, F); old = lb.copy()
    inL = fz & (fL < 0) & ~irF; inO = fz & (fO < 0) & ~inL & ~irF; outs = fz & (fL >= 0) & (fO >= 0) & ~irF & np.isin(lb, [WH, BK])
    lb[inL] = BK; lb[inO] = WH; lb[outs] = SK; PROT[inL | inO | outs] = True
    sidF = ((cF - o) @ eu - ic[0]) * out
    INFO.setdefault(nm, {}).update(
        to_black_from_skin=round(float(ar[inL & (old == SK)].sum()), 3), to_black_from_white=round(float(ar[inL & (old == WH)].sum()), 3),
        to_white_from_skin=round(float(ar[inO & (old == SK)].sum()), 3), to_white_from_black=round(float(ar[inO & (old == BK)].sum()), 3),
        to_white_from_skin_lower=round(float(ar[inO & (old == SK) & (((cF - o) @ ev) < ic[1])].sum()), 3),
        to_skin_outside=round(float(ar[outs & (old != SK)].sum()), 3),
        CHECK_skin_in_opening_mm2=round(float(ar[fz & (fO < 0) & (fL >= 0) & ~irF & (lb == SK)].sum()), 4),
        CHECK_skin_or_white_in_lash_mm2=round(float(ar[fz & (fL < 0) & ~irF & np.isin(lb, [SK, WH])].sum()), 4),
        open_mm2=round(float(OPEN.sum() / PPM ** 2), 2), lash_mm2=round(float(LASH.sum() / PPM ** 2), 2))
    log(nm, INFO[nm])
    im = np.full((W, W, 3), 200, np.uint8); im[LB == SK] = (210, 180, 140); im[LB == WH] = 245; im[LB == BK] = 20
    im[OPEN & ~iris] = (im[OPEN & ~iris] * 0.5 + np.array([0, 0, 255]) * 0.5).astype(np.uint8)
    im[LASH] = (im[LASH] * 0.5 + np.array([255, 0, 0]) * 0.5).astype(np.uint8)
    dbg.append(Image.fromarray(im).resize((W // 2, W // 2)))
Image.fromarray(np.hstack([np.asarray(d) for d in dbg])).save("a6/a10_dbg_masks.png")
OUT = os.environ.get("OUT", "figure_a10.npz")
np.savez(OUT, v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB, parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
Ed = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, cnt = np.unique(Ed, axis=0, return_counts=True)
INFO["edges_not2"] = int((cnt != 2).sum()); INFO["faces"] = int(len(F)); json.dump(INFO, open("a10_eyes.json", "w"), indent=1)
log("saved", OUT, INFO["edges_not2"], INFO["faces"])
