"""t1_band.py IN.npz SPEC.json [UP=0.35] : owner r7b "Even theeth has skin color in it" -> rule "every sculpted tooth white".
The smooth band under her upper teeth (lower teeth / inner lower lip) is white on her right half and skin on her left half.  Traced on the CLAY
in the front mouth view m (centre -29.75,-35.25,113.0, yaw 0, elev -10; retouch.py grid mm): per column, the run of surface directly under the
upper teeth whose normal faces UP (n . view-up > UP); it ends where the lower lip's outer surface starts (normal turns forward).  Smoothed
(open/close 0.06 mm), contour -> one retouch.py polygon per piece, skin -> white, deep DEEP mm."""
import sys, json
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
DEEP = 0.12   # r8 d: deep 0.6 painted lip faces hidden behind the crowns in this view -> white spikes in the picture (work/tz_t1.jpg)
UP = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0; SKIP = 2; HMAX = float(sys.argv[4]) if len(sys.argv) > 4 else 0.14   # r8 b: at most HMAX mm under the crowns in the picture view (the band is 0.15-0.25 mm there, so it never reaches the lip crease)
z = np.load(sys.argv[1]); V = z["v"]; F = z["f"].astype(np.int64); L = z["l"]
c = np.array([-29.3, -35.2, 113.0]); hw = 3.2; ppm = 100; EL = 7.0; view = [*c.tolist(), 0, EL]     # the picture view (quick_render elev 7)
ids, fr = RD.ortho(RD.EmbreeIds(V, F), None, RD.view_dir(0, EL), c, hw, hw, ppm); ok = ids >= 0; f = np.clip(ids, 0, None)
nf = np.cross(V[F[f, 1]] - V[F[f, 0]], V[F[f, 2]] - V[F[f, 0]]); nf /= np.maximum(np.linalg.norm(nf, axis=-1, keepdims=True), 1e-12); up = nf @ fr["u"]
lab = np.where(ok, L[f], -1); H, W = lab.shape; band = np.zeros((H, W), bool)
vrow = hw - (np.arange(H) + 0.5) / ppm; top = np.full(W, -1); hgt = np.zeros(W)
for j in range(W):
    col = lab[:, j]; wi = np.flatnonzero((col == 2) & (vrow > -2.2) & (vrow < 0.6))
    if not len(wi): continue
    i = wi.max() + 1; i0 = i; top[j] = i0                 # first row under the lowest tooth pixel of this column
    while i < H and col[i] == 0 and (up[i, j] > UP or i - i0 < SKIP) and vrow[i] > -2.4 and i - i0 < HMAX * ppm: i += 1
    hgt[j] = (i - i0) if i - i0 > SKIP else 0
# r8 (first try = raw runs + closing: square white blocks on the lip in the m0 / mR35 pictures): the band's lower edge is smoothed along the
# mouth (Gaussian 0.12 mm) so every piece tapers to nothing where the lip touches the teeth
okc = top >= 0; hs = ndi.gaussian_filter1d(hgt * okc, 0.08 * ppm) / np.maximum(ndi.gaussian_filter1d(okc.astype(float), 0.08 * ppm), 1e-6)
hs = np.minimum(hs, ndi.maximum_filter1d(hgt, 7))
# r8 e (kept): the band ends at the smooth LOWER ENVELOPE of the crowns (a curve through the crown tips, RULES 4.9 "teeth = one crescent"),
# so it fills the skin valleys between and under the crowns and never paints the lip below the crown tips.  r8 b/c (band = run under each
# column, HMAX deep) left white points hanging on the lip at the crown junctions (work/tz_t1.jpg, work/tz_diff.jpg).
bot = np.where(okc, top, -1).astype(float)                         # first row under the lowest crown pixel, per column
env = ndi.maximum_filter1d(np.where(okc, bot, -1e9), int(0.7 * ppm) | 1)
envs = ndi.gaussian_filter1d(np.where(okc, env, 0), 0.10 * ppm) / np.maximum(ndi.gaussian_filter1d(okc.astype(float), 0.10 * ppm), 1e-6)
ylf = np.minimum(envs, env); good = okc & np.isfinite(ylf)
band[:] = False
for j in np.flatnonzero(good):
    band[top[j]:int(round(min(ylf[j], top[j] + HMAX * ppm))), j] = True   # r8b: capped at HMAX under the crowns (the envelope from inner crowns hung a ~0.3 mm white flap at her far-left corner, m0 / mR35)
np.save(sys.argv[2].replace(".json", "_edge.npy"), np.c_[(np.arange(W) + 0.5) / ppm - hw, np.where(np.isfinite(ylf) & good, hw - (ylf + 0.5) / ppm, np.nan)])
# pieces -> retouch.py polygons (view mm).  r8 e: closing 0.03 mm only (an opening would delete the thin valleys), pieces < 0.004 mm2 dropped
import cv2
k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)); b8 = cv2.morphologyEx(band.astype(np.uint8), cv2.MORPH_CLOSE, k3)
b8 = cv2.resize(b8, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST)          # contours at 1/4 pixel so 1-px rows keep their area
cs, _ = cv2.findContours(b8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); spec = []; tot = 0.0
for q, cnt in enumerate(cs):
    pts = cnt[:, 0, :].astype(float) / 4.0; a = cv2.contourArea(cnt.astype(np.float32)) / 16 / ppm / ppm
    if a < 0.004 or len(pts) < 3: continue
    poly = np.c_[pts[:, 0] / ppm - hw, hw - pts[:, 1] / ppm]; tot += a
    print(f"piece {q}: {a:.3f} mm2, u {poly[:, 0].min():.2f}..{poly[:, 0].max():.2f}, v {poly[:, 1].min():.2f}..{poly[:, 1].max():.2f}")
    spec.append({"name": f"teeth valleys under her upper crowns down to the crown-tip envelope, piece {q}, {a:.3f} mm2 in view", "view": view,
                 "poly": poly.round(4).tolist(), "to": 2, "from": [0], "deep": DEEP})
json.dump(spec, open(sys.argv[2], "w"), indent=0); print(f"pieces {len(spec)} view mm2 {tot:.3f}")
img = np.dstack([np.where(lab == 2, 240, np.where(lab == 1, 30, 190))] * 3).astype(np.uint8); img[band] = (60, 60, 230)
cv2.imwrite(sys.argv[2].replace(".json", ".jpg"), img)
