"""v29_flatten.py IN OUT yaw cx,cy,cz hw,hh ppm r_mm "x,y x,y ..." [--sm mm] : remove thin blades / flakes / comb teeth standing in front of
the surface (membranes made ridges or fans, v21 / v24): in that view the depth map is OPENED (disc r_mm: anything thinner than 2 r goes),
lightly blurred, and every vertex inside the polygon that stands in FRONT of the opened surface is pushed back onto it (blade front, back and
rim all land on the surface).  Only v moves; labels untouched -> repaint the feature afterwards."""
import sys
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
a = sys.argv; z = dict(np.load(a[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64)
yaw = float(a[3]); c = np.array([float(t) for t in a[4].split(",")]); hw, hh = [float(t) for t in a[5].split(",")]; ppm = float(a[6]); r = float(a[7])
poly = np.array([[float(t) for t in p.split(",")] for p in a[8].split()]); sm = float(a[a.index("--sm") + 1]) if "--sm" in a else 0.05
for it in range(2):
    E = RD.EmbreeIds(V, F); ids, fr = RD.ortho(E, None, RD.view_dir(yaw, 0), c, hw, hh, ppm); ok = ids >= 0; f = np.clip(ids, 0, None); H, W = ids.shape
    xs = (np.arange(W) + 0.5) / ppm - hw; ys = hh - (np.arange(H) + 0.5) / ppm; gx, gy = np.meshgrid(xs, ys)
    P = c + gx[..., None] * fr["s"] + gy[..., None] * fr["u"]; T0 = V[F[f, 0]]; nf = np.cross(V[F[f, 1]] - T0, V[F[f, 2]] - T0)
    den = nf @ fr["d"]; den = np.where(np.abs(den) < 1e-12, 1e-12, den); t = np.where(ok, ((T0 - P) * nf).sum(-1) / den, 1e3)
    k = 2 * int(r * ppm) + 1; se = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    to = cv2.morphologyEx((-t).astype(np.float32), cv2.MORPH_OPEN, se) * -1.0            # opened surface: larger t = further back
    to = np.maximum(ndi.gaussian_filter(to, sm * ppm), t) if sm else to                  # never in front of today's visible surface
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [poly.round().astype(np.int32)], 1)
    w = np.clip(ndi.distance_transform_edt(m) / (0.08 * ppm), 0, 1)                      # fade at the polygon border
    rel = V - c; x = (rel @ fr["s"] + hw) * ppm - 0.5; y = (hh - rel @ fr["u"]) * ppm - 0.5; tv = rel @ fr["d"]
    i = np.flatnonzero((x > 1) & (x < W - 2) & (y > 1) & (y < H - 2)); co = [y[i], x[i]]
    tf = ndi.map_coordinates(t, co, order=1); ts = ndi.map_coordinates(to, co, order=1); ww = ndi.map_coordinates(w, co, order=1)
    gap = (ts - tv[i]) * ww; mv = (gap > 0.004) & (ts < 100); j = i[mv]
    V[j] += gap[mv][:, None] * fr["d"]
    print(f"pass {it}: pushed back {len(j)} vertices, max {gap[mv].max() if len(j) else 0:.3f} mm, area opened {((to - t > 0.02) & (m > 0)).sum() / ppm / ppm:.3f} mm2")
z["v"] = V.astype(np.float32); np.savez(a[2], **z)
