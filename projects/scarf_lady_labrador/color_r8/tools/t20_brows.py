"""t20_brows.py IN.npz OUT.npz DEBUG.jpg [EXT=1.3 FRAC=0.25] : r8f, owner circles (1) (2) (4) on r8e: BROWS = THE WHOLE SCULPTED PAD
(FACE_LESSONS B1), both brows, both ends, top and bottom edges.
Face frame (frame_r8.json), 50 px/mm height map over the brow band.  Per brow (the two big black pieces in the band):
  base = thin-plate (biharmonic) fill of the clay over the brow dilated EXT mm (hmap.biharm, as s_brows2 / r5_brows);
  relief = clay - base; pad = relief > FRAC x the median relief of the brow core (>= 0.012 mm), the piece touching the brow core, holes
  filled, opened 0.12 mm, outline smoothed (SDF blur 0.06 mm);
  conforming cut along the pad outline (face_trace.cut_split via f3), then inside the pad -> black, the old brow black outside the pad -> skin
  (only black that belonged to this brow; lashes, hair and eyes untouched).
Debug picture: clay | relief, red = old brow outline, green = new pad outline."""
import sys, os, json
import numpy as np, cv2
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
sys.path.insert(0, "C:/Users/tejas/Documents/figurines/projects/couple_gown_sherwani/color_r8"); import hmap
os.environ.setdefault("IRIS_DA", "0.46")
import importlib.util
sp_ = importlib.util.spec_from_file_location("f3", os.path.join(HERE, "f3_eyes.py")); f3 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(f3)
EXT = float(sys.argv[4]) if len(sys.argv) > 4 else 1.3; FRAC = float(sys.argv[5]) if len(sys.argv) > 5 else 0.25; PPM = 50
A0, A1_, B0, B1 = -11.5, 13.5, -0.8, 6.0
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); extra = {k: z[k] for k in z.files if k not in ("v", "f", "l")}
o, eu, ev, en = fgrid.frame(); C = V[F].mean(1); q = C - o
keep = (q @ eu > A0 - 3) & (q @ eu < A1_ + 3) & (q @ ev > B0 - 3) & (q @ ev < B1 + 3) & (np.linalg.norm(q, axis=1) < 20)
g = fgrid.grid(V, F, keep, o, eu, ev, en, A0, A1_, B0, B1, PPM); fid = g["fid"]; ok = fid >= 0; H = np.where(ok, g["h"], np.nan)
lab = np.where(ok, L[np.clip(fid, 0, None)], -1); Ag = g["a"]; Bg = g["b"]
blk = lab == 1; cl, n = ndi.label(blk); sizes = ndi.sum(blk, cl, range(1, n + 1)); rep = {}
cand = []
for i in np.argsort(-sizes)[:8]:
    m = cl == i + 1; bb = Bg[m].mean(); aa = Ag[m].mean(); touches_top = m[0].any() or m[:, 0].any() or m[:, -1].any()
    if 1.3 < bb < 4.5 and sizes[i] > 0.8 * PPM * PPM and not touches_top: cand.append((aa, i + 1))
cand = sorted(cand)[:1] + sorted(cand)[-1:] if len(cand) >= 2 else cand
print("brows found:", [(round(a_, 2)) for a_, _ in cand])
PAD = np.zeros(H.shape, bool); OLD = np.zeros(H.shape, bool); REG = np.zeros(H.shape, bool); REL = np.full(H.shape, np.nan)
for aa, k in cand:
    brow = cl == k; nm = "her right" if aa < 0 else "her left"
    M = ndi.binary_dilation(brow, iterations=int(EXT * PPM)) & np.isfinite(H)
    other = (lab >= 0) & (lab != 0) & ~brow                                  # lash / hair / eye: never part of the pad
    core = ndi.binary_erosion(brow, iterations=int(0.15 * PPM))
    if os.environ.get("MODE", "ws") == "ws":
        # watershed on the clay's concave crease between the brow core and a ring EXT mm out: the outline lands on the pad's FOOT crease
        from skimage.segmentation import watershed
        cr = hmap.crease(H, PPM, float(os.environ.get("CSCALE", 0.04))); cr = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 10).astype(np.float32), (0, 0), 1.2)
        mk = np.zeros(H.shape, np.int32); mk[~M | ~np.isfinite(H) | ndi.binary_dilation(other, iterations=2)] = 1; mk[core] = 2
        pad = ndi.binary_fill_holes(watershed(cr, mk) == 2); rel = cr; plat = float(np.nanmedian(cr[brow])); thr = 0.0
    else:
        base = hmap.biharm(H, M); rel = H - base
        plat = float(np.nanmedian(rel[core])) if core.any() else float(np.nanmedian(rel[brow])); thr = max(FRAC * plat, 0.012)
        pad = (rel > thr) & M & ~ndi.binary_dilation(other, iterations=2)
    lb, kk = ndi.label(pad); keepi = np.unique(lb[core & pad]); keepi = keepi[keepi > 0]; pad = np.isin(lb, keepi)
    pad = ndi.binary_fill_holes(pad); r = int(0.12 * PPM); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; pad = ndi.binary_opening(pad, structure=xx * xx + yy * yy <= r * r)
    lb, kk = ndi.label(pad); pad = lb == 1 + int(np.argmax(ndi.sum(pad, lb, range(1, kk + 1)))) if kk else pad
    if os.environ.get("CLOSE"):                      # r8j: close notches in the pad outline (a V notch on her right brow top)
        rc = int(float(os.environ["CLOSE"]) * PPM); yy, xx = np.mgrid[-rc:rc + 1, -rc:rc + 1]; pad = ndi.binary_closing(np.pad(pad, rc + 1), structure=xx * xx + yy * yy <= rc * rc)[rc + 1:-rc - 1, rc + 1:-rc - 1] & np.isfinite(H) & ~other
    pad = ndi.gaussian_filter(pad.astype(np.float32), 0.06 * PPM) > 0.5
    PAD |= pad; OLD |= brow; REG |= M; REL = np.where(M, rel, REL)
    rep[nm] = dict(plateau_mm=round(plat, 3), threshold_mm=round(thr, 3), old_mm2=round(float(brow.sum()) / PPM / PPM, 3), pad_mm2=round(float(pad.sum()) / PPM / PPM, 3),
                   gained_mm2=round(float((pad & ~brow).sum()) / PPM / PPM, 3), lost_mm2=round(float((brow & ~pad).sum()) / PPM / PPM, 3))
    print(nm, rep[nm])
# debug picture
vis = cv2.cvtColor(hmap.vis(H), cv2.COLOR_GRAY2BGR) if hmap.vis(H).ndim == 2 else hmap.vis(H)
rv = hmap.vis(np.where(REG, REL, np.nan), 0, 4) if os.environ.get('MODE','ws')=='ws' else hmap.vis(np.where(REG, REL, np.nan), -0.02, 0.25); rv = cv2.cvtColor(rv, cv2.COLOR_GRAY2BGR) if rv.ndim == 2 else rv
for im in (vis, rv):
    for msk, col in ((OLD, (0, 0, 255)), (PAD, (0, 255, 0))):
        cs, _ = cv2.findContours(msk.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(im, cs, -1, col, 1)
cv2.imwrite(sys.argv[3], cv2.resize(np.vstack([vis, rv]), None, fx=1.0, fy=1.0))
# conforming cut along the pad outline
SD = hmap.sdf_of(PAD, PPM, 0.06 * PPM)                                       # > 0 outside the pad (mm)
hfill = np.where(np.isfinite(g["h"]), g["h"], -99.0)
qv = V - o; aV, bV, hV = qv @ eu, qv @ ev, qv @ en; hm = fgrid.sample(hfill, g, V, -99)
inreg = fgrid.sample(REG.astype(np.float32), g, V, 0.0) > 0.5
vm = np.flatnonzero(inreg & (hV > hm - 1.0)); sv = np.full(len(V), np.nan); sv[vm] = fgrid.sample(SD.astype(np.float64), g, V[vm], 9.0)
fk = [k for k in extra if len(extra[k]) == len(F)]; arrs = [L] + [extra[k] for k in fk]
V, F, arrs, ncut = f3.cut_split(V, F, sv, arrs, tmin=0.06); L = arrs[0]; print("cuts", ncut)
C = V[F].mean(1); qc = C - o; hmc = fgrid.sample(hfill, g, C, -99); hc = qc @ en; A1 = f3.areas(V, F)
sdc = fgrid.sample(SD.astype(np.float64), g, C, 9.0); reg_c = fgrid.sample(REG.astype(np.float32), g, C, 0.0) > 0.5
old_c = fgrid.sample(ndi.binary_dilation(OLD, iterations=3).astype(np.float32), g, C, 0.0) > 0.5
front = hc > hmc - float(os.environ.get("DEPTH", 0.45))
to_b = reg_c & front & (sdc < 0) & (L == 0); to_s = reg_c & front & (sdc > 0) & (L == 1) & old_c
if os.environ.get("CLEAN"):                       # r8f: clean-up pass on a finished pad: only black outside the pad (spikes) -> skin, no growth
    to_b[:] = False; to_s = reg_c & (sdc > float(os.environ.get("CLEAN", 0.03))) & (L == 1) & old_c
L[to_b] = 1; L[to_s] = 0; rep["skin->black_mm2"] = round(float(A1[to_b].sum()), 3); rep["black->skin_mm2"] = round(float(A1[to_s].sum()), 3); rep["cuts"] = int(ncut)
print(json.dumps({k: v for k, v in rep.items() if not isinstance(v, dict)}))
out = {"v": V, "f": F.astype(np.int32), "l": L.astype(np.int16)}
for k, arr in zip(fk, arrs[1:]): out[k] = arr
for k in extra:
    if k not in out: out[k] = extra[k]
np.savez(sys.argv[2], **out); json.dump(rep, open(sys.argv[2] + ".json", "w"), indent=1)
