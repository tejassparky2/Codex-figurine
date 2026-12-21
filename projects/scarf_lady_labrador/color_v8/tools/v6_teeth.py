"""v6_teeth.py IN.npz OUT.npz [--dbg DIR] : teeth = whole crowns by clay pieces + the valleys between / under them (FACE_LESSONS,
RULES 4.3: lips skin, nothing black in the mouth).  Ortho view along the mouth normal, 200 px/mm, relief = depth minus 0.25 mm blur.
crowns   = raised pieces (rel > CROWN_T) of 0.03-3 mm2 that do not touch the window border (lips are big and touch it)
band     = per column: from the crowns' fitted bottom curve - 0.12 mm up to the top curve + 0.05 mm (quadratics fitted to the crowns'
           top / bottom edges, extended to where the deep mouth slit (rel < DEEP_T) ends at the corners)
teeth    = (crowns | band & (rel < 0.04)) closed 0.15 mm, holes filled; faces by pixel majority (skin <-> white only)."""
import sys, argparse, json
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--dbg")
ap.add_argument("--centre", default="-30.0,113.3"); ap.add_argument("--hw", type=float, default=5.0); ap.add_argument("--hh", type=float, default=1.5)
ap.add_argument("--crown_t", type=float, default=0.02); ap.add_argument("--deep_t", type=float, default=-0.06)
a = ap.parse_args()
z = np.load(a.inp); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16).copy()
E = RD.EmbreeIds(V, F); C = V[F].mean(1)
nF = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); nF /= np.maximum(np.linalg.norm(nF, axis=1, keepdims=True), 1e-12)
PPM = 200
def px(mm): return max(1, int(round(mm * PPM)))
def disk(r): k = 2 * r + 1; return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
cx_, cz_ = map(float, a.centre.split(","))
c = np.array([cx_, -45.0, cz_])      # the owner's front view (yaw 0), as t0_relief mouth=-31,-45,112.5,0,0
ids, fr = RD.ortho(E, None, RD.view_dir(0, 0), c, a.hw, a.hh, PPM)
ok = ids >= 0; f = np.clip(ids, 0, None); H, W = ids.shape
xs = (np.arange(W) + 0.5) / PPM - a.hw; ys = a.hh - (np.arange(H) + 0.5) / PPM; gx, gy = np.meshgrid(xs, ys)
P = c + gx[..., None] * fr["s"] + gy[..., None] * fr["u"]
T0 = V[F[f, 0]]; nf = np.cross(V[F[f, 1]] - T0, V[F[f, 2]] - T0); den = nf @ fr["d"]; den = np.where(np.abs(den) < 1e-12, 1e-12, den)
dd = np.where(ok, ((T0 - P) * nf).sum(-1) / den, np.nan); dd = np.nan_to_num(dd, nan=np.nanmax(dd))
rel = -(dd - ndi.gaussian_filter(dd, 0.25 * PPM))
lab, nl = ndi.label((rel > a.crown_t) & ok)
crowns = np.zeros_like(ok)
sizes = np.bincount(lab.ravel()) / PPM / PPM
border = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
for k in range(1, nl + 1):
    if k in border or not (0.03 <= sizes[k] <= 1.3): continue
    m = lab == k; ring = cv2.dilate(m.astype(np.uint8), disk(px(0.22))).astype(bool) & ~cv2.dilate(m.astype(np.uint8), disk(px(0.12))).astype(bool)
    if (rel[ring] < -0.02).mean() < 0.5: continue          # a crown sits in the mouth slit; lip / cheek bumps do not
    crowns |= m
# the slit round the crowns (deep fold between crowns, lips and each other) within 0.25 mm of a crown -> white too
D = (rel < 0.0) & ok
dist = ndi.distance_transform_edt(~crowns) / PPM
yy_ = np.arange(H)[:, None]; cb = np.array([np.nonzero(crowns[:, x])[0].max() if crowns[:, x].any() else -1 for x in range(W)])
below = (cb[None] >= 0) & (yy_ > cb[None])
teeth = crowns | (D & (dist <= 0.25) & ~below) | (D & (dist <= 0.10) & below)
teeth = cv2.morphologyEx(teeth.astype(np.uint8), cv2.MORPH_CLOSE, disk(px(0.12))).astype(bool)
teeth = ndi.binary_fill_holes(teeth)
lab2, _ = ndi.label(teeth); keep = np.unique(lab2[crowns]); teeth = np.isin(lab2, keep[keep > 0])
colmask = teeth.any(0)
lab_px = np.full(ids.shape, -1, np.int16); zone = cv2.dilate(teeth.astype(np.uint8), disk(px(0.2))).astype(bool)
lab_px[zone] = 0; lab_px[teeth] = 1
sel = ok & (lab_px >= 0); cnt = np.zeros((len(F), 2), np.int32); np.add.at(cnt, (ids[sel], lab_px[sel]), 1)
hit = cnt.sum(1) > 0; new = cnt.argmax(1)
chg = hit & np.isin(L, [0, 2])
L[chg] = np.where(new[chg] == 1, 2, 0)
print(json.dumps(dict(crowns_mm2=round(crowns.sum() / PPM / PPM, 2), teeth_mm2=round(teeth.sum() / PPM / PPM, 2), faces=int(chg.sum()),
                      width_mm=round(colmask.sum() / PPM, 2))))
if a.dbg:
    im = cv2.applyColorMap(np.clip((rel + 0.12) / 0.24 * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_JET)[..., ::-1].astype(float)
    ov = im.copy(); ov[teeth] = 0.3 * ov[teeth] + 0.7 * 255; ov[crowns & ~teeth] = [255, 0, 255]
    cv2.imwrite(str(Path(a.dbg) / "v6_teeth.jpg"), np.concatenate([im, ov], 0)[..., ::-1].astype(np.uint8))
np.savez(a.out, **{k: z[k] for k in z.files if k != "l"}, l=L)
