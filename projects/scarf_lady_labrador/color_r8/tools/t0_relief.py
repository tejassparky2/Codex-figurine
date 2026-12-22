"""t0_relief.py IN.npz OUT.jpg name=x,y,z,yaw,elev,half ... : local relief (depth minus a 0.35 mm blur) + normals shading in a retouch.py
view, with its mm grid (u right, v up, 0 = view centre), to find where the lower lip's outer surface starts under her teeth."""
import sys
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(int); E = RD.EmbreeIds(V, F); rows = []
PAL = np.array([(230, 186, 168), (28, 28, 32), (244, 244, 242), (1, 56, 123), (255, 204, 51), (140, 151, 157), (215, 202, 171), (241, 179, 192)], float)
for w in sys.argv[3:]:
    n, q = w.split("="); x, y, zz, yaw, el, hw = map(float, q.split(",")); ppm = 200; c = np.array([x, y, zz])
    ids, fr = RD.ortho(E, None, RD.view_dir(yaw, el), c, hw, hw, ppm); ok = ids >= 0; f = np.clip(ids, 0, None)
    W_ = ids.shape[1]; xs = (np.arange(W_) + 0.5) / ppm - hw; gx, gy = np.meshgrid(xs, -xs); P = c + gx[..., None] * fr["s"] + gy[..., None] * fr["u"]
    T0 = V[F[f, 0]]; nf = np.cross(V[F[f, 1]] - T0, V[F[f, 2]] - T0); den = nf @ fr["d"]; den = np.where(np.abs(den) < 1e-12, 1e-12, den)
    d = np.where(ok, ((T0 - P) * nf).sum(-1) / den, np.nan); d = np.nan_to_num(d, nan=np.nanmax(d))   # exact hit depth along the view
    rel = -(d - ndi.gaussian_filter(d, 0.25 * ppm)); im = cv2.applyColorMap(np.clip((rel + 0.12) / 0.24 * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_JET)[..., ::-1].astype(float)
    nn = np.cross(V[F[f, 1]] - V[F[f, 0]], V[F[f, 2]] - V[F[f, 0]]); nn /= np.maximum(np.linalg.norm(nn, axis=-1, keepdims=True), 1e-12)
    sh = 0.3 + 0.7 * np.abs(nn @ (-fr["d"] + 0.6 * fr["u"]) / np.linalg.norm(-fr["d"] + 0.6 * fr["u"]))
    a = (0.5 * im + 0.5 * 220 * sh[..., None]); b = PAL[L[f]] * (0.45 + 0.55 * sh[..., None])
    out = []
    for im2 in (a, b):
        im2 = np.clip(im2, 0, 255).astype(np.uint8).copy(); px = im2.shape[0]
        for t in np.arange(-hw, hw + 1e-9, 0.25):
            i = int((t + hw) * ppm); j = int((hw - t) * ppm); col = (0, 90, 0) if abs(t - round(t)) < 1e-6 else (120, 160, 120)
            cv2.line(im2, (i, 0), (i, px), col, 1); cv2.line(im2, (0, j), (px, j), col, 1)
            if abs(t - round(t)) < 1e-6: cv2.putText(im2, f"{t:.0f}", (i + 2, 14), 0, .5, (200, 0, 0), 1); cv2.putText(im2, f"{t:.0f}", (2, j - 3), 0, .5, (200, 0, 0), 1)
        out.append(im2)
    rows.append(np.hstack(out))
cv2.imwrite(sys.argv[2], np.vstack(rows)[..., ::-1], [1, 90])
