"""A7 boot buckle (owner circle e, PROVEN_METHODS C6: by SHAPE, never texture colour): camera along the buckle normal,
height map 120 px/mm, relief = h - grey_opening(h, R 0.5 mm) (the strap is taller than 1 mm, so it stays in the base;
the buckle frame, bar and prong are narrower and come out), white = relief > THR, holes < 0.05 mm2 filled, gaussian
0.03 mm SDF, refine + conforming cut; within the buckle box white <-> black only.
usage (cwd work/): IN=figure_a7b.npz OUT=figure_a7c.npz a7_buckle.py [STAGE=design]"""
import sys, json, os, time
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap, ffcam, decal_refine
from pipeline import conforming_cut as CC
from PIL import Image
E = lambda k, d: float(os.environ.get(k, d))
BK, WH = 1, 2; INFO = {}
z = np.load(os.environ.get("IN", "figure_a7b.npz"))
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
c = V[F].mean(1); w = (lb == WH) & (c[:, 2] < 30) & (c[:, 0] > 0)
n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
o = c[w].mean(0); en = n[w].sum(0); en[2] = 0; en /= np.linalg.norm(en)
ev = np.array([0, 0, 1.0]); eu = np.cross(ev, en); eu /= np.linalg.norm(eu)
HALF, PPM = 2.4, 120
rel = c - o; keep = (np.abs(rel @ eu) < HALF + 1) & (np.abs(rel @ ev) < HALF + 1) & (rel @ en > -3)
G = hmap.grid(V, F, keep, o, eu, ev, en, ab=(0.0, 0.0), half=HALF, ppm=PPM)
fid = G["fid"]; hit = fid >= 0; W = G["W"]
hf = np.where(hit, G["h"], np.nanmin(np.where(hit, G["h"], np.nan)))
r = int(E("R", "0.5") * PPM); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
th = hf - ndi.grey_opening(hf, footprint=xx ** 2 + yy ** 2 <= r * r)
LB = np.where(hit, lb[np.clip(fid, 0, None)], -1)
disk = lambda q: (lambda k: (np.mgrid[-k:k + 1, -k:k + 1] ** 2).sum(0) <= k * k)(max(int(round(q * PPM)), 1))
sdf = lambda m: (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / PPM
M = (th > E("THR", "0.06")) & hit
M = ndi.binary_opening(M, disk(0.03))
lab, nl = ndi.label(M)
# keep components overlapping the current white buckle (the frame + bar + prong), drop strap edges etc.
keepc = [ci for ci in range(1, nl + 1) if ((lab == ci) & (LB == WH)).sum() > 0.3 * (lab == ci).sum() and (lab == ci).sum() / PPM ** 2 > 0.02]
M = np.isin(lab, keepc)
hl, hn = ndi.label(ndi.binary_fill_holes(M) & ~M)
if hn:
    hs = ndi.sum(hl > 0, hl, range(1, hn + 1)) / PPM ** 2; M |= np.isin(hl, 1 + np.flatnonzero(hs < 0.05))
box = ndi.binary_dilation(ndi.binary_fill_holes(M), disk(E("BOX", "1.0"))) & hit
S = ndi.gaussian_filter(sdf(M), 0.03 * PPM)
INFO.update(buckle_white_px_mm2=round(float(M.sum() / PPM ** 2), 3), white_now_px_mm2=round(float((box & (LB == WH)).sum() / PPM ** 2), 3),
            white_to_black_px_mm2=round(float((box & (LB == WH) & (S >= 0)).sum() / PPM ** 2), 3), black_to_white_px_mm2=round(float((box & (LB == BK) & (S < 0)).sum() / PPM ** 2), 3), comps=len(keepc))
gy, gx = np.gradient(hf * PPM / 40); sh = np.clip(0.6 + (gx - gy), 0, 1)
img = np.stack([sh * 255] * 3, -1).astype(np.uint8); img[LB == WH] = (img[LB == WH] * 0.6 + np.array([0, 0, 100])).astype(np.uint8)
for m_, col in ((M, (255, 0, 0)), (box, (0, 200, 0))):
    img[m_ ^ ndi.binary_erosion(m_)] = col
Image.fromarray(img).save("renders/a7_dbg_buckle.png"); print(INFO, flush=True)
if os.environ.get("STAGE", "apply") == "design":
    sys.exit(0)
gg = dict(cam=ffcam.cam(o, eu, ev, en, (0.0, 0.0), HALF, W, fov_deg=1.0))
hfi = np.where(hit, G["h"], -99.0); allow = ndi.gaussian_filter(box.astype(np.float32), 1.0)
def vis(Pp):
    return ((Pp - o) @ en > hmap.sample(hfi, gg, Pp, -99.0) - 0.5) & (hmap.sample(allow, gg, Pp, 0.0) > 0.5)
for lev in range(2):
    cF0 = V[F].mean(1); ed = np.linalg.norm(V[F] - V[np.roll(F, 1, 1)], axis=2).max(1)
    sel = vis(cF0) & (np.abs(hmap.sample(S, gg, cF0, 9.0)) < np.maximum(0.1, ed)) & (ed > 0.03)
    if not sel.any():
        break
    V, F, idx, _ = decal_refine.refine(V, F, np.arange(len(F)), np.zeros(len(F), np.int64), sel)
    lb, RGB, PAR, KIND, PROT = lb[idx], RGB[idx], PAR[idx], KIND[idx], PROT[idx]
vm = vis(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S, gg, V[vm], 9.0)
V, F, arrs, _ = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
vm = vis(V); s_ = np.full(len(V), 9.0); s_[vm] = hmap.sample(S, gg, V[vm], 9.0); fS = s_[F].mean(1); fz = vm[F].all(1)
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
wb = fz & (fS >= 0) & (lb == WH); bw = fz & (fS < 0) & (lb == BK)
lb[wb] = BK; lb[bw] = WH; PROT[wb | bw] = True
INFO.update(mesh_white_to_black_mm2=round(float(ar[wb].sum()), 3), mesh_black_to_white_mm2=round(float(ar[bw].sum()), 3))
np.savez(os.environ.get("OUT", "figure_a7c.npz"), v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB,
         parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
Ed = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, cnt = np.unique(Ed, axis=0, return_counts=True)
INFO["edges_not2"] = int((cnt != 2).sum()); INFO["faces"] = int(len(F)); json.dump(INFO, open("a7_buckle.json", "w"), indent=1); print(INFO)
