"""A9 (owner circles on a8_face_front: "please follow clay ... see how we traced and fixed previously"): the family
70th method (color_r14 eyemap.fit_sphere / eye_trace / brow_trace) on the elf.
EYES: eyeball = sphere fit (iterated, tol 0.3 -> 0.08 mm); opening = surface within 0.2 mm of the sphere (component at
the iris, opened, holes filled).  ONLY opening faces may be white/iris/catchlight.  Off the sphere = lid clay: raised
(3D relief over the smooth base > THR) and connected to the liner -> black (the LASH object, white or skin now);
off-sphere white that is not raised -> skin.  Iris disc + catchlight untouched.  Cuts at the 0.2 mm sphere contour and
at the relief foot.  BROWS: brow_trace.trace (membrane base from the skin round the brow, plateau, watershed snap to
the crease at the foot); every plateau face (walls too) white, skin from the foot; whole brow, both sides.
Writes figure_a9.npz, a9_clay.json, renders/a9_clay_check.png (grey clay + red = raised clay face with a wrong colour).
usage (cwd work/): IN=figure_a8.npz OUT=figure_a9.npz a9_clay.py"""
import sys, json, os, time
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import spsolve
from skimage.segmentation import watershed
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap, ffcam
from pipeline import conforming_cut as CC
E = lambda k, d: float(os.environ.get(k, d))  # noqa: E731
t0 = time.time(); SK, BK, WH = 0, 1, 2; INFO = {}
THR, TOL, PPM = E("THR", "0.05"), E("TOL", "0.8"), 40
z = np.load(os.environ.get("IN", "figure_a8.npz"))
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]
log = lambda *a: print(f"[{time.time() - t0:4.0f}s]", *a, flush=True)  # noqa: E731


def fit_sphere(P):                     # family eyemap.fit_sphere
    A = np.c_[2 * P, np.ones(len(P))]; b = (P ** 2).sum(1)
    x = np.linalg.lstsq(A, b, rcond=None)[0]; c = x[:3]; return c, float(np.sqrt(x[3] + c @ c))


def membrane(Hm, M):                   # family brow_trace.membrane (harmonic fill inside M)
    ds = 2; h = Hm[::ds, ::ds]; m = M[::ds, ::ds].copy(); m[0] = m[-1] = False; m[:, 0] = m[:, -1] = False
    idx = -np.ones(h.shape, int); n = int(m.sum()); idx[m] = np.arange(n)
    ys, xs = np.nonzero(m); rows = []; cols = []; vals = []; rhs = np.zeros(n)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        j = idx[ys + dy, xs + dx]; inside = j >= 0
        rows.append(np.arange(n)[inside]); cols.append(j[inside]); vals.append(-np.ones(inside.sum()))
        rhs[~inside] += h[ys + dy, xs + dx][~inside]
    rows.append(np.arange(n)); cols.append(np.arange(n)); vals.append(4 * np.ones(n))
    A = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n)).tocsr()
    out = h.copy(); out[m] = spsolve(A, rhs)
    return cv2.resize(out.astype(np.float32), Hm.shape[::-1], interpolation=cv2.INTER_LINEAR)


def crease(Hm):
    sm = cv2.GaussianBlur(Hm.astype(np.float64), (0, 0), 0.05 * PPM); lap = cv2.Laplacian(sm, cv2.CV_64F, ksize=3) * PPM * PPM / 4
    return cv2.GaussianBlur(np.clip(lap, 0, 8), (0, 0), 2.0)


def trace(Hm, seed):                   # family brow_trace.trace
    M = ndi.binary_dilation(seed, iterations=int(1.0 * PPM)); pl = 0
    for it in range(6):
        base = membrane(Hm, M); rel = Hm - base
        core = ndi.binary_erosion(seed, iterations=6)
        pl = np.percentile(rel[core], 70) if core.sum() > 50 else 0.3
        cand = ndi.binary_closing((rel > max(0.07, 0.3 * pl)) & M, iterations=3)
        lab_, k = ndi.label(cand); ov = ndi.sum(seed, lab_, range(1, k + 1))
        B = ndi.binary_fill_holes(lab_ == (1 + np.argmax(ov)))
        M = ndi.binary_dilation(B, iterations=int(0.8 * PPM))
    th = ndi.distance_transform_edt(B).max() / PPM; Bp0 = B.copy()
    mk = np.zeros(B.shape, np.int32)
    mk[~ndi.binary_dilation(B, iterations=int(0.8 * PPM))] = 1
    mk[ndi.binary_erosion(B, iterations=int(min(0.55, 0.6 * th) * PPM))] = 2
    B = watershed(crease(Hm), mk) == 2
    B = ndi.binary_opening(B, iterations=int(0.12 * PPM))
    # elf brows carry sculpted hair grooves: the watershed also snaps to them, so the plateau core (the relief
    # component eroded 0.25 mm) stays inside and holes are filled
    Bp = ndi.binary_erosion(Bp0, iterations=int(0.25 * PPM))
    B = ndi.binary_fill_holes(ndi.binary_closing(B | Bp, iterations=int(0.15 * PPM)))
    lab_, k = ndi.label(B); B = lab_ == (1 + np.argmax(ndi.sum(B, lab_, range(1, k + 1))))
    return ndi.gaussian_filter(B.astype(np.float32), 0.10 * PPM) > 0.5, float(pl), rel


def comps(F, m, nV):
    Ed = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; fi = np.tile(np.arange(len(F)), 3); Ed.sort(1)
    key = Ed[:, 0] * nV + Ed[:, 1]; oo = np.argsort(key, kind="stable"); k_ = key[oo]; f_ = fi[oo]; sm = k_[1:] == k_[:-1]
    a_, b_ = f_[:-1][sm], f_[1:][sm]; ok = m[a_] & m[b_]
    return connected_components(coo_matrix((np.ones(ok.sum()), (a_[ok], b_[ok])), shape=(len(F), len(F))), directed=False)[1]


def area(V, F):
    return np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2


def grid_of(ctr, half):
    rl = V[F].mean(1) - o; A_, B_, H_ = rl @ eu, rl @ ev, rl @ en
    keep = (np.abs(A_ - ctr[0]) < half + 1.5) & (np.abs(B_ - ctr[1]) < half + 1.5) & (H_ > -8)
    g = hmap.grid(V, F, keep, o, eu, ev, en, ab=tuple(ctr), half=half, ppm=PPM)
    hit = g["fid"] >= 0; Hm = np.where(hit, g["h"], np.nanmin(np.where(hit, g["h"], np.nan))).astype(np.float32)
    W = g["W"]; jj, ii = np.meshgrid(np.arange(W), np.arange(W))
    AA = ctr[0] - half + (jj + 0.5) / PPM; BB = ctr[1] + half - (ii + 0.5) / PPM
    LB = np.where(hit, lb[np.clip(g["fid"], 0, None)], -1)
    return g, hit, Hm, AA, BB, LB


def opening_base(Hm, R, s=2):
    W = Hm.shape[0]; rs = max(int(R * PPM / s), 1); yy, xx = np.mgrid[-rs:rs + 1, -rs:rs + 1]
    return ndi.zoom(ndi.grey_opening(Hm[::s, ::s], footprint=xx ** 2 + yy ** 2 <= rs * rs), s, order=1)[:W, :W]


DATA = {}
# ---------------- EYES ----------------
for nm, e in EJ.items():
    out = -1.0 if nm == "eye_L" else 1.0; ic = np.array(e["iris_c_ab"], float); Ri = float(e["iris_r"])
    ctr = (ic[0] + out * 0.8, ic[1] + 0.5); half = 8.0
    g, hit, Hm, AA, BB, LB = grid_of(ctr, half); P = g["P"]
    rr = np.hypot(AA - ic[0], BB - ic[1])
    sel = hit & (LB == WH) & (rr < 6.5) & (rr > Ri - 0.3)
    if DATA:   # second eye: start from the first eye's sphere mirrored about the face midline (a free fit drifted to r 5.2)
        d0 = DATA[next(iter(DATA))]; q = d0["cs"] - o; qa, qb, qh = q @ eu - d0["ic"][0], q @ ev - d0["ic"][1], q @ en
        c_init = o + (ic[0] - qa) * eu + (ic[1] + qb) * ev + qh * en
        res0 = np.where(hit, np.linalg.norm(np.nan_to_num(P) - c_init, axis=2) - d0["rs"], 9.0)
        sel = hit & (np.abs(res0) < 0.4) & (rr < 6.5) & (LB == WH)
    for tol in (0.3, 0.2, 0.12, 0.08, 0.08):
        cs, rs = fit_sphere(P[sel]); res = np.where(hit, np.linalg.norm(np.nan_to_num(P) - cs, axis=2) - rs, 9.0)
        sel = hit & (np.abs(res) < tol) & (rr < 6.5) & (LB == WH)     # sclera only (the free fit on eye_R drifted onto the skin)
    on = ndi.binary_opening(hit & (np.abs(res) < 0.2), iterations=3)
    lab_, _ = ndi.label(on); W = on.shape[0]; ci = int(round((ctr[1] + half - ic[1]) * PPM)); cj = int(round((ic[0] - ctr[0] + half) * PPM))
    cen = lab_[rr < Ri + 1.0]; cen = cen[cen > 0]
    O = ndi.binary_fill_holes(lab_ == np.bincount(cen).argmax()) | (rr < Ri + 0.05)
    O = ndi.binary_opening(O, iterations=int(0.12 * PPM)); lab_, k = ndi.label(O); O = lab_ == (1 + np.argmax(ndi.sum(O, lab_, range(1, k + 1))))
    O = ndi.gaussian_filter(O.astype(np.float32), 0.12 * PPM) > 0.5
    # base: opening of the height map with the eyeball hole filled by a membrane (the sunk eyeball must not pull the
    # base down at the lid edge)
    Hf = membrane(Hm, ndi.binary_dilation(O, iterations=2)); base = opening_base(Hf, E("R", "0.7"))
    log(nm, f"sphere r {rs:.2f} mm, inliers {int(sel.sum())}, opening {O.sum() / PPM ** 2:.1f} mm2, |res| median on white {np.median(np.abs(res[hit & (LB == WH) & (rr < 6.5)])):.3f}")
    DATA[nm] = dict(g=g, hit=hit, Hm=Hm, base=base, O=O, cs=cs, rs=rs, ic=ic, Ri=Ri, out=out, ctr=ctr, half=half)


def eye_masks(nm, V, F, lb):
    d = DATA[nm]; g = d["g"]; ic, Ri = d["ic"], d["Ri"]
    hfi = np.where(d["hit"], d["Hm"], -99.0)
    rvv = (V - o) @ en; hv = hmap.sample(hfi, g, V, -99.0); bv = hmap.sample(d["base"], g, V, 99.0)
    rel3 = rvv - bv; vres = np.linalg.norm(V - d["cs"], axis=1) - d["rs"]
    cF = V[F].mean(1); fa, fb = (cF - o) @ eu, (cF - o) @ ev; rrF = np.hypot(fa - ic[0], fb - ic[1])
    vwin = (rvv > hv - 1.5) & (hv > -50)
    fin = vwin[F].all(1) & (rrF < 8.3)
    Of = hmap.sample(ndi.binary_dilation(d["O"], iterations=4).astype(np.float32), g, cF, 0.0) > 0.5
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    rad = cF - d["cs"]; rad /= np.linalg.norm(rad, axis=1, keepdims=True)
    onS = Of & (np.abs(vres[F]).max(1) < 0.2) & ((fn * rad).sum(1) > E("NCOS", "-2"))   # NCOS 0.9 (family normal test) tried: sawtooth sclera edges on this mesh, off by default
    iris = rrF < Ri + 0.1
    raised = fin & ~onS & (rel3[F].mean(1) > THR) & ~iris
    near = hmap.sample(ndi.binary_dilation(d["O"], iterations=int(1.2 * PPM)).astype(np.float32), g, cF, 0.0) > 0.5
    return dict(fin=fin, onS=onS, iris=iris, raised=raised, near=near, vres=vres, rel3=rel3, side=(fa - ic[0]) * d["out"])


for nm in EJ:
    d = DATA[nm]
    m = eye_masks(nm, V, F, lb); vw = np.zeros(len(V), bool); vw[F[m["fin"] | m["near"]].ravel()] = True
    # one cut at the sphere contour (0.2 mm) and one at the relief foot
    sv = np.where(vw, np.abs(m["vres"]) - 0.2, np.nan)
    V, F, arrs, _ = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
    m = eye_masks(nm, V, F, lb); vw = np.zeros(len(V), bool); vw[F[m["fin"]].ravel()] = True
    sv = np.where(vw, m["rel3"] - THR, np.nan)
    V, F, arrs, _ = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
    m = eye_masks(nm, V, F, lb); ar = area(V, F)
    liner = m["fin"] & ~m["onS"] & ~m["iris"] & (lb == BK)
    cand = m["raised"] & np.isin(lb, [SK, WH])
    cl = comps(F, cand | liner, len(V)); seed = np.zeros(cl.max() + 1, bool); seed[cl[liner]] = True
    tob = cand & seed[cl]
    tos = m["fin"] & m["near"] & ~m["onS"] & ~m["iris"] & (lb == WH) & ~tob
    INFO[nm] = {}
    for tag, msk in (("skin_to_black", tob & (lb == SK)), ("white_to_black", tob & (lb == WH)), ("white_offsphere_to_skin", tos)):
        INFO[nm][tag] = dict(outer=round(float(ar[msk & (m["side"] > 1.5)].sum()), 3), inner=round(float(ar[msk & (m["side"] < -1.5)].sum()), 3),
                             mid=round(float(ar[msk & (np.abs(m["side"]) <= 1.5)].sum()), 3))
    lb[tob] = BK; lb[tos] = SK; PROT[tob | tos] = True
    # white bits among the spikes: white islands < 0.5 mm2 in the eye window that are not the sclera -> black when
    # raised (part of the lash), else skin
    wm = m["fin"] & ~m["iris"] & (lb == WH); cw = comps(F, wm, len(V)); car = np.bincount(cw[wm], ar[wm], minlength=cw.max() + 1)
    sm_ = wm & (car[cw] < 0.5); rz = m["rel3"][F].max(1) > THR
    INFO[nm]["white_bits_to_black_mm2"] = round(float(ar[sm_ & rz].sum()), 3); INFO[nm]["white_bits_to_skin_mm2"] = round(float(ar[sm_ & ~rz].sum()), 3)
    lb[sm_ & rz] = BK; lb[sm_ & ~rz] = SK
    INFO[nm]["sphere_r_mm"] = round(DATA[nm]["rs"], 3)
    log(nm, INFO[nm])

# ---------------- BROWS ----------------
BR = {"brow_L": (-4.5, 7.3), "brow_R": (6.5, 7.0)}
for nm, c0 in BR.items():
    half = 6.0
    g, hit, Hm, AA, BB, LB = grid_of(c0, half); W = Hm.shape[0]
    Hm = cv2.GaussianBlur(Hm, (0, 0), 1.0)
    wh = (LB == WH) & hit
    lab_, k = ndi.label(ndi.binary_opening(wh, iterations=3))
    border = np.unique(np.r_[lab_[0], lab_[-1], lab_[:, 0], lab_[:, -1]])
    near = np.hypot(AA - c0[0], BB - c0[1]) < 2.5
    sc = ndi.sum(near, lab_, range(1, k + 1)); best = 1 + int(np.argmax(sc))
    seed = (lab_ == best) if best not in border else (wh & (np.hypot(AA - c0[0], BB - c0[1]) < 3.0))
    B, pl, rel = trace(Hm, seed)
    # the plateau part of the old white that the watershed cut off at a hair groove stays brow (brow_L upper-left)
    Bu = ndi.binary_fill_holes(B | (seed & (rel > max(0.07, 0.3 * pl))))
    lab2, k2 = ndi.label(Bu); B = lab2 == (1 + np.argmax(ndi.sum(Bu, lab2, range(1, k2 + 1))))
    B = ndi.gaussian_filter(B.astype(np.float32), 0.10 * PPM) > 0.5
    hairpx = wh & ~ndi.binary_dilation(B, iterations=int(0.3 * PPM))
    hl, hk = ndi.label(hairpx); hb = np.unique(np.r_[hl[0], hl[-1], hl[:, 0], hl[:, -1]]); hair = np.isin(hl, hb[hb > 0])
    zone = ndi.binary_dilation(B, iterations=int(1.2 * PPM)) & ~ndi.binary_dilation(hair, iterations=int(0.4 * PPM)) & hit   # keep 0.4 mm off the hair: no skin sliver between the brow and a hair lock
    S = ndi.gaussian_filter((ndi.distance_transform_edt(~B) - ndi.distance_transform_edt(B)) / PPM, 0.04 * PPM)
    DATA[nm] = dict(g=g, hit=hit, Hm=Hm, B=B, zone=zone, S=S)
    cam = g["cam"]; hfi = np.where(hit, g["h"], -99.0); zf = zone.astype(np.float32)

    def vis(Pp, g=g, hfi=hfi, zf=zf):
        return ((Pp - o) @ en > hmap.sample(hfi, g, Pp, -99.0) - TOL) & (hmap.sample(zf, g, Pp, 0.0) > 0.5)
    vm = vis(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S, g, V[vm], 9.0)
    V, F, arrs, _ = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
    vm = vis(V); s_ = np.full(len(V), 9.0); s_[vm] = hmap.sample(S, g, V[vm], 9.0); fS = s_[F].mean(1); fz = vm[F].all(1)
    ar = area(V, F)
    tw = fz & (fS < 0) & (lb != WH); ts = fz & (fS >= 0) & (lb == WH)
    lowr = hmap.sample((rel < max(0.07, 0.3 * pl)).astype(np.float32), g, V[F].mean(1), 1.0) > 0.5
    ts &= lowr                                  # never turn raised brow clay to skin (brow_L runs under the hair lock)
    INFO[nm] = dict(to_white_mm2=round(float(ar[tw].sum()), 3), white_to_skin_mm2=round(float(ar[ts].sum()), 3),
                    plateau_mm=round(pl, 3), brow_area_mm2=round(float(B.sum() / PPM ** 2), 2))
    lb[tw] = WH; lb[ts] = SK; PROT[tw | ts] = True
    # skin slivers < 0.3 mm2 enclosed by white in the brow zone -> white
    zm = fz; sk = zm & (lb == SK); cs_ = comps(F, sk, len(V)); car = np.bincount(cs_[sk], ar[sk], minlength=cs_.max() + 1)
    Ed = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; fi = np.tile(np.arange(len(F)), 3); Ed.sort(1)
    key = Ed[:, 0] * len(V) + Ed[:, 1]; oo = np.argsort(key, kind="stable"); k_ = key[oo]; f_ = fi[oo]; smk = k_[1:] == k_[:-1]
    a_, b_ = f_[:-1][smk], f_[1:][smk]
    nb_other = np.zeros(cs_.max() + 1, bool)
    for x, y in ((a_, b_), (b_, a_)):
        q = sk[x] & ~sk[y] & (lb[y] != WH); nb_other[cs_[x[q]]] = True
    isl = sk & (car[cs_] < 0.3) & ~nb_other[cs_]
    INFO.setdefault(nm, {}); INFO[nm + "_skin_slivers_to_white_mm2"] = round(float(ar[isl].sum()), 3); lb[isl] = WH
    log(nm, INFO[nm])
    im = cv2.cvtColor(np.clip(128 + rel * 250, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
    cn, _ = cv2.findContours(B.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(im, cn, -1, (0, 0, 255), 1)
    cn, _ = cv2.findContours(seed.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(im, cn, -1, (255, 120, 0), 1)
    cv2.imwrite(f"a6/a9_dbg_{nm}.png", im)

OUT = os.environ.get("OUT", "figure_a9.npz")
np.savez(OUT, v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB,
         parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
Ed = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, cnt = np.unique(Ed, axis=0, return_counts=True)
INFO["edges_not2"] = int((cnt != 2).sum()); INFO["faces"] = int(len(F)); log("saved", OUT, INFO["edges_not2"], INFO["faces"])

# ---------------- CLAY CHECK (independent recompute on the final mesh) ----------------
ar = area(V, F); bad = np.zeros(len(F), bool)
for nm in EJ:
    m = eye_masks(nm, V, F, lb)
    liner = m["fin"] & ~m["onS"] & ~m["iris"] & (lb == BK)
    cl = comps(F, m["raised"] | liner, len(V)); seed = np.zeros(cl.max() + 1, bool); seed[cl[liner]] = True
    wrong = (m["raised"] & seed[cl] & (lb != BK)) | (m["fin"] & m["near"] & ~m["onS"] & ~m["iris"] & (lb == WH))
    bad |= wrong; INFO[nm]["check_wrong_mm2"] = round(float(ar[wrong].sum()), 3)
for nm in BR:
    d = DATA[nm]; g = d["g"]; hfi = np.where(d["hit"], g["h"], -99.0)
    vm = ((V - o) @ en > hmap.sample(hfi, g, V, -99.0) - TOL) & (hmap.sample(d["zone"].astype(np.float32), g, V, 0.0) > 0.5)
    s_ = np.full(len(V), 9.0); s_[vm] = hmap.sample(d["S"], g, V[vm], 9.0); fS = s_[F].mean(1); fz = vm[F].all(1)
    wrong = fz & (((fS < -0.03) & (lb != WH)) | ((fS > 0.03) & (lb == WH)))
    bad |= wrong; INFO[nm]["check_wrong_mm2"] = round(float(ar[wrong].sum()), 3)
json.dump(INFO, open("a9_clay.json", "w"), indent=1); log("check", {k: v.get("check_wrong_mm2") for k, v in INFO.items() if isinstance(v, dict)})
np.save("a6/a9_bad.npy", bad)
sys.path.insert(0, str(Path(__file__).parent)); import rv
lk = rv.Look(V, F, np.where(bad, 5, 6).astype(np.int16))
im, _ = lk.shot(o - 3.0 * ev, 17, yaw=0, elev=0, W=1100, Hh=900, mode="lit"); im.save("renders/a9_clay_check.png"); log("check render done")
