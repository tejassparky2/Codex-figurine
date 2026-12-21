"""v12_probe.py IN.npz OUT_PREFIX yaw elev x0 x1 z0 z1 [ppm] : ortho look (world yaw/elev, qa_az.render) with a mm grid in world x / z
(yaw 0: screen x = world x, screen y = world z), paint (label colours, lambert) and clay (relief = depth minus a 0.5 mm blur).
For picking polylines (wisps, lash ridge) in world coordinates.  Writes PREFIX_paint.png, PREFIX_clay.png, PREFIX_hit.npy (H,W,3 hit points)."""
import sys
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
PAL = ["#E6BAA8", "#1C1C20", "#F4F4F2", "#01387B", "#FFCC33", "#8C979D", "#D7CAAB", "#F1B3C0"]
a = sys.argv; inp, pre = a[1], a[2]; yaw, elev, x0, x1, z0, z1 = map(float, a[3:9]); ppm = float(a[9]) if len(a) > 9 else 40
z = np.load(inp); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
E = RD.EmbreeIds(V, F); d = RD.view_dir(yaw, elev); dd, s, u = RD.basis(d)
import os; cen = np.array([(x0 + x1) / 2, float(os.environ.get("CY", -36.0)), (z0 + z1) / 2])
hw, hh = (x1 - x0) / 2, (z1 - z0) / 2
ids, fr = RD.ortho(E, None, d, cen, hw, hh, ppm)
ok = ids >= 0; f = np.clip(ids, 0, None); H, W = ids.shape
xs = (np.arange(W) + 0.5) / ppm - hw; ys = hh - (np.arange(H) + 0.5) / ppm; gx, gy = np.meshgrid(xs, ys)
P = cen + gx[..., None] * fr["s"] + gy[..., None] * fr["u"]
T0 = V[F[f, 0]]; nf = np.cross(V[F[f, 1]] - T0, V[F[f, 2]] - T0); den = nf @ fr["d"]; den = np.where(np.abs(den) < 1e-12, 1e-12, den)
t = np.where(ok, ((T0 - P) * nf).sum(-1) / den, np.nan); tmax = np.nanmax(t); t = np.nan_to_num(t, nan=tmax)
hit = P + t[..., None] * fr["d"]; np.save(pre + "_hit.npy", hit.astype(np.float32))
nn = nf / np.maximum(np.linalg.norm(nf, axis=-1, keepdims=True), 1e-12); lam = 0.45 + 0.55 * np.abs(nn @ fr["d"])
pal = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in PAL], float)
img = np.where(ok[..., None], pal[np.clip(L[f], 0, 7)] * lam[..., None], 245).astype(np.uint8)[..., ::-1].copy()
rel = -(t - ndi.gaussian_filter(t, 0.5 * ppm)); cl = np.clip(150 + rel * 1500, 0, 255)
cl = np.where(ok, cl * (0.55 + 0.45 * np.abs(nn @ fr["d"])), 245).astype(np.uint8); cl = cv2.cvtColor(cl, cv2.COLOR_GRAY2BGR)
for im in (img, cl):
    # grid every 1 mm in screen coords (world x along s, world z along u for yaw 0)
    o = cen @ fr["s"]; ou = cen @ fr["u"]
    for k in range(int(np.floor(o - hw)), int(np.ceil(o + hw)) + 1):
        xp = int(round((k - o + hw) * ppm)); col = (0, 0, 255) if k % 5 == 0 else (160, 160, 255)
        cv2.line(im, (xp, 0), (xp, H - 1), col, 1)
        if k % 5 == 0: cv2.putText(im, str(k), (xp + 2, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1)
    for k in range(int(np.floor(ou - hh)), int(np.ceil(ou + hh)) + 1):
        yp = int(round((hh - (k - ou)) * ppm)); col = (255, 0, 0) if k % 5 == 0 else (255, 180, 160)
        cv2.line(im, (0, yp), (W - 1, yp), col, 1)
        if k % 5 == 0: cv2.putText(im, str(k), (2, yp - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 0, 0), 1)
cv2.imwrite(pre + "_paint.png", img); cv2.imwrite(pre + "_clay.png", cl)
print("frame s", np.round(fr["s"], 3), "u", np.round(fr["u"], 3), "screen x0 =", round(cen @ fr["s"] - hw, 2), "screen top =", round(cen @ fr["u"] + hh, 2))
