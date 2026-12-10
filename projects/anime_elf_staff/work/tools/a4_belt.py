"""A4 belt (owner circle): belt band black between smooth fitted edges, buckle frame WHITE (art silver) from the sculpted
relief, tongue black.  Front frame at the buckle (normal -y), hmap 40 px/mm.  usage: a4_belt.py in.npz out.npz [dbg]"""
import sys, os, json
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap, decal_refine  # noqa
from pipeline import conforming_cut as CC  # noqa
from PIL import Image
IN, OUT = sys.argv[1], sys.argv[2]; DBG = "dbg" in sys.argv
E = lambda k, d: float(os.environ.get(k, d))  # noqa
z = np.load(IN); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
o = np.array([E("BX", "-1.0"), -10.0, 59.5]); eu = np.array([1.0, 0, 0]); ev = np.array([0, 0, 1.0]); en = np.array([0, -1.0, 0])
PPM = 40; HALF = 11.0
c = V[F].mean(1); rel = c - o
keep = (np.abs(rel @ eu) < HALF + 1) & (np.abs(rel @ ev) < HALF + 1) & (rel @ en > -6)
G = hmap.grid(V, F, keep, o, eu, ev, en, ab=(0.0, 0.0), half=HALF, ppm=PPM)
FID = G["fid"]; hit = FID >= 0; A_, B_ = G["a"], G["b"]; Wp = G["W"]
H = np.where(np.isfinite(G["h"]), G["h"], np.nan); Hf = np.where(np.isfinite(H), H, np.nanmin(H))
LB = np.where(hit, lb[np.clip(FID, 0, len(F) - 1)], -1)
REL = np.where(hit, Hf - ndi.gaussian_filter(Hf, 0.5 * PPM), 0)
if DBG:
    g = (np.clip((REL + 0.2) / 0.4, 0, 1) * 255).astype(np.uint8); rgb = np.stack([g] * 3, -1)
    lc = np.array([[210, 180, 140], [20, 20, 20], [245, 245, 245], [255, 204, 51], [180, 180, 180], [190, 30, 20]], np.uint8)
    li = np.zeros_like(rgb); li[LB >= 0] = lc[np.clip(LB[LB >= 0], 0, 5)]
    hh = np.nan_to_num((Hf - np.nanpercentile(Hf, 2)) / (np.nanpercentile(Hf, 98) - np.nanpercentile(Hf, 2)))
    hi_ = (np.clip(hh, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(np.hstack([rgb, li, np.stack([hi_] * 3, -1)])).save("renders/a4_dbg_belt.png")
    print("a range", np.nanmin(A_), np.nanmax(A_), "b", np.nanmin(B_), np.nanmax(B_)); sys.exit(0)
# ------------------------------------------------------------------ design in pixel space
blk = LB == 1; Wp = blk.shape[0]
rs = blk.sum(1); rows = np.flatnonzero(rs > 0.3 * rs.max()); R0, R1 = rows.min(), rows.max()
win = np.zeros_like(blk); win[max(R0 - 25, 0):R1 + 25] = True
cnt = (blk & win).sum(0); valid = cnt > 0.6 * (R1 - R0)
cols = np.flatnonzero(valid)
top = np.array([np.flatnonzero(blk[:, j] & win[:, j]).min() for j in cols]); bot = np.array([np.flatnonzero(blk[:, j] & win[:, j]).max() for j in cols])
def rfit(x, y, deg=2):
    m = np.ones(len(x), bool)
    for _ in range(4):
        p = np.polyfit(x[m], y[m], deg); r = np.abs(np.polyval(p, x) - y); m = r < max(3.0, 2.5 * np.median(r[m]))
    return p
pt, pb = rfit(cols, top), rfit(cols, bot)
# buckle columns: the widest run of invalid columns between valid ones
inv = ~valid; inv[:cols.min()] = False; inv[cols.max():] = False
lab_, nl = ndi.label(inv); sizes = ndi.sum(inv, lab_, np.arange(1, nl + 1)); kb = int(np.argmax(sizes)) + 1
bc = np.flatnonzero(lab_ == kb); BC0, BC1 = bc.min(), bc.max()
jj, ii = np.meshgrid(np.arange(Wp), np.arange(Wp))
band = (ii >= np.polyval(pt, jj)) & (ii <= np.polyval(pb, jj)) & (jj >= cols.min()) & (jj <= cols.max())
fr = hit & (REL > E("FTHR", "0.06")) & (ii > np.polyval(pt, jj) - 1.2 * PPM) & (ii < np.polyval(pb, jj) + 1.2 * PPM) & (jj > cols.min() + 0.5 * PPM) & (jj < cols.max() - 1.5 * PPM)
L_, n_ = ndi.label(fr); fr = L_ == (np.argmax(ndi.sum(fr & ~band & (jj >= cols.min()), L_, np.arange(1, n_ + 1))) + 1)
d = lambda r: np.ones((2 * int(r * PPM) + 1,) * 2, bool)  # noqa
fr = ndi.binary_opening(ndi.binary_closing(fr, d(0.08)), d(0.04))
# designed frame: rounded rectangle ring on the detected bbox, bar thickness = median detected side-bar width; prong kept
rr_, cc_ = np.flatnonzero(fr.any(1)), np.flatnonzero(fr.any(0)); r0, r1, c0, c1 = rr_.min(), rr_.max(), cc_.min(), cc_.max()
mid = (r0 + r1) // 2; tl = [np.argmax(~fr[r, c0:]) for r in range(mid - 20, mid + 20)]; tr_ = [np.argmax(~fr[r, c1::-1]) for r in range(mid - 20, mid + 20)]
T = int(np.median([x for x in tl + tr_ if x > 3])); RC = int(0.35 * PPM)
def rrect(a0, a1, b0, b1, rad):
    m = (ii >= a0) & (ii <= a1) & (jj >= b0) & (jj <= b1)
    for (ca, cb) in ((a0 + rad, b0 + rad), (a0 + rad, b1 - rad), (a1 - rad, b0 + rad), (a1 - rad, b1 - rad)):
        q = (np.abs(ii - ca) <= rad) & (np.abs(jj - cb) <= rad) & ((ii - ca) * np.sign(ca - (a0 + a1) / 2) >= 0) & ((jj - cb) * np.sign(cb - (b0 + b1) / 2) >= 0)
        m &= ~(q & ((ii - ca) ** 2 + (jj - cb) ** 2 > rad ** 2))
    return m
outer = rrect(r0, r1, c0, c1, RC); inner = rrect(r0 + T, r1 - T, c0 + T, c1 - T, max(RC - T, 2))
prong = fr & inner; Lp, npn = ndi.label(prong)
if npn:
    prong = Lp == (np.argmax(ndi.sum(prong, Lp, np.arange(1, npn + 1))) + 1)
fr = (outer & ~inner) | prong
sdf = lambda m: (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / PPM  # noqa
S_band = ndi.gaussian_filter(sdf(band | fr), 0.05 * PPM); S_fr = ndi.gaussian_filter(sdf(fr), 0.04 * PPM)
INFO = dict(frame_bbox_px=[int(r0), int(r1), int(c0), int(c1)], bar_px=T, rows=[int(R0), int(R1)], band_cols=[int(cols.min()), int(cols.max())], buckle_cols=[int(BC0), int(BC1)],
            frame_mm2=round(float(fr.sum() / PPM ** 2), 2), band_mm2=round(float(band.sum() / PPM ** 2), 2))
print(INFO)
g = (np.clip((REL + 0.2) / 0.4, 0, 1) * 255).astype(np.uint8); rgb = np.stack([g] * 3, -1)
rgb[band & ~fr] = (rgb[band & ~fr] * 0.4).astype(np.uint8); rgb[fr] = (rgb[fr] * 0.5 + np.array([0, 120, 0]) * 0.5).astype(np.uint8)
Image.fromarray(rgb).save("renders/a4_dbg_belt_design.png")
if "design" in sys.argv:
    sys.exit(0)
# ------------------------------------------------------------------ apply: refine, two conforming cuts, relabel
hm = np.where(np.isfinite(G["h"]), G["h"], -99.0)
zwin = np.zeros((Wp, Wp)); zwin[max(R0 - int(1.6 * PPM), 0):R1 + int(1.6 * PPM), max(cols.min() - 4, 0):cols.max() + 4] = 1.0


def zone_v(P, tol=0.8):
    return ((P - o) @ en > hmap.sample(hm, G, P, -99.0) - tol) & (hmap.sample(zwin, G, P, 0.0) > 0.5)


for lev in range(2):
    cF0 = V[F].mean(1); ed = np.linalg.norm(V[F] - V[np.roll(F, 1, 1)], axis=2).max(1)
    s1 = hmap.sample(S_band, G, cF0, 9.0); s2 = hmap.sample(S_fr, G, cF0, 9.0)
    sel = zone_v(cF0) & ((np.abs(s1) < np.maximum(0.2, ed)) | (np.abs(s2) < np.maximum(0.2, ed))) & (ed > 0.08)
    if not sel.any():
        break
    V, F, idx, _ = decal_refine.refine(V, F, np.arange(len(F)), np.zeros(len(F), np.int64), sel)
    lb, RGB, PAR, KIND, PROT = lb[idx], RGB[idx], PAR[idx], KIND[idx], PROT[idx]
    print("refine", lev, int(sel.sum()), "->", len(F), flush=True)
for S_ in (S_band, S_fr):
    vm = zone_v(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S_, G, V[vm], 9.0)
    V, F, arrs, ncut = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
    print("cut", ncut, "->", len(F), flush=True)
vm = zone_v(V)
def vf(img):
    s_ = np.full(len(V), 9.0); s_[vm] = hmap.sample(img, G, V[vm], 9.0); return s_[F].mean(1)
fB, fF = vf(S_band), vf(S_fr); fz = vm[F].all(1)
nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ar = np.linalg.norm(nrm, axis=1) / 2
front = (nrm @ en) / np.maximum(2 * ar, 1e-12) > 0.2
ed_ = fz & front & np.isin(lb, [1, 2]); L0 = lb.copy()
lb[ed_ & (fF < 0)] = 2
lb[ed_ & (fB < 0) & (fF >= 0)] = 1
lb[ed_ & (fB >= 0) & (fB < 1.5) & (L0 == 1)] = 2
INFO.update(to_white_mm2=round(float(ar[(lb == 2) & (L0 == 1)].sum()), 2), to_black_mm2=round(float(ar[(lb == 1) & (L0 == 2)].sum()), 2), faces=int(len(F)))
np.savez(OUT, v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB, parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
json.dump(INFO, open("a4_belt.json", "w"), indent=1); print(INFO, "done")
