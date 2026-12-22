"""v18_grid.py MESH OUT yaw cx,cy,cz halfw,halfh [ppm=100] [--clay] : ortho picture with a labelled mm grid (every 0.5 mm, labels every 1 mm in the
view's own u (right) / v (up) coordinates, origin = centre) for designing shapes by hand (Pixar f_face method); clay = grey shading."""
import sys
from pathlib import Path
import numpy as np, cv2
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
PAL = ["#E6BAA8", "#1C1C20", "#F4F4F2", "#01387B", "#FFCC33", "#8C979D", "#D7CAAB", "#F1B3C0"]
HIDE = [int(x) for x in sys.argv[sys.argv.index("--hide") + 1].split(",")] if "--hide" in sys.argv else []
if HIDE: del sys.argv[sys.argv.index("--hide") + 1]
a = [x for x in sys.argv[1:] if not x.startswith("--")]; CLAY = "--clay" in sys.argv; REL = "--relief" in sys.argv
z = np.load(a[0]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"]
if HIDE: k_ = ~np.isin(L, HIDE); F = F[k_]; L = L[k_]
yaw, elev = ([float(t) for t in a[2].split(":")] + [0.0])[:2]; c = np.array([float(t) for t in a[3].split(",")]); hw, hh = [float(t) for t in a[4].split(",")]; ppm = float(a[5]) if len(a) > 5 else 100
E = RD.EmbreeIds(V, F); d = RD.view_dir(yaw, elev); ids, fr = RD.ortho(E, None, d, c, hw, hh, ppm)
n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
ok = ids >= 0; f = np.clip(ids, 0, None)
ld = -d + np.array([0.3, 0, 0.5]); ld /= np.linalg.norm(ld); sh = np.clip(n[f] @ (-ld) * -1, 0, 1) * 0.6 + 0.4
sh = np.clip(np.abs(n[f] @ ld), 0, 1) * 0.65 + 0.35
pal = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in PAL], float)
base = np.full(ids.shape + (3,), 200.0) if CLAY else pal[L[f]]
im = np.full(ids.shape + (3,), 255.0); im[ok] = (base[ok] if CLAY else base[ok]) * sh[ok, None]; im = im.astype(np.uint8)
if REL:
    from scipy import ndimage as ndi
    H0, W0 = ids.shape; xs = (np.arange(W0) + 0.5) / ppm - hw; ys = hh - (np.arange(H0) + 0.5) / ppm; gx, gy = np.meshgrid(xs, ys)
    Pp = c + gx[..., None] * fr["s"] + gy[..., None] * fr["u"]; T0 = V[F[f, 0]]; nf = np.cross(V[F[f, 1]] - T0, V[F[f, 2]] - T0)
    den = nf @ fr["d"]; den = np.where(np.abs(den) < 1e-12, 1e-12, den); dd = np.where(ok, ((T0 - Pp) * nf).sum(-1) / den, np.nan)
    dd = np.nan_to_num(dd, nan=np.nanmax(dd)); rel = -(dd - ndi.gaussian_filter(dd, 0.25 * ppm))
    im = cv2.applyColorMap(np.clip((rel + 0.12) / 0.24 * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_JET)[..., ::-1].copy()
    if not CLAY:   # paint outline over relief: draw label boundaries
        lab = np.where(ok, L[f], -1); edge = (lab != np.roll(lab, 1, 0)) | (lab != np.roll(lab, 1, 1)); im[edge] = 255
H, W = ids.shape
for k in range(-int(hw * 2), int(hw * 2) + 1):
    x = int(round((k * 0.5 + hw) * ppm)); 
    if 0 <= x < W: im[:, x] = (im[:, x] * (0.45 if k % 2 == 0 else 0.75)).astype(np.uint8)
    if k % 2 == 0 and 0 <= x < W: cv2.putText(im, f"{k*0.5:g}", (x + 2, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 0, 0), 1)
for k in range(-int(hh * 2), int(hh * 2) + 1):
    y = int(round((hh - k * 0.5) * ppm))
    if 0 <= y < H: im[y, :] = (im[y, :] * (0.45 if k % 2 == 0 else 0.75)).astype(np.uint8)
    if k % 2 == 0 and 0 <= y < H: cv2.putText(im, f"{k*0.5:g}", (2, y - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 0, 0), 1)
cv2.imwrite(a[1], im[..., ::-1]); np.save(a[1][:-4] + "_ids.npy", ids)
np.savez(a[1][:-4] + "_frame.npz", d=fr["d"], s=fr["s"], u=fr["u"], c=c, hw=hw, hh=hh, ppm=ppm)
print("frame s", np.round(fr["s"], 3), "u", np.round(fr["u"], 3), "d", np.round(fr["d"], 3))
