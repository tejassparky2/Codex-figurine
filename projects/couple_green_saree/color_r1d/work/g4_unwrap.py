import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from scipy.ndimage import gaussian_filter1d, gaussian_filter
from PIL import Image
z = np.load("work/bride_in.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]
fit = json.load(open("work/bride_g4.npz.json"))
WR = {"right": [15.0, -31.0, 114.0], "left": [-1.0, -25.5, 112.5]}
C = V[F].mean(1)
n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
for name in WR:
    a = np.array(fit[name]["axis"]); e1 = np.cross(a, [1, 0, 0] if abs(a[0]) < 0.9 else [0, 1, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(a, e1)
    g = np.array(fit[name]["grooves_t"]); rg = fit[name]["groove_r"]
    near = np.flatnonzero(np.linalg.norm(C - WR[name], axis=1) < 8)
    W = C[near]; t = W @ a; u = np.c_[W @ e1, W @ e2]
    # axis point from fit
    cp = np.array(fit[name]["axis_point_perp"]); cu = np.array([cp @ e1, cp @ e2])
    du = u - cu; r = np.linalg.norm(du, axis=1); th = np.arctan2(du[:, 1], du[:, 0])
    radial = ((N[near] @ e1) * du[:, 0] + (N[near] @ e2) * du[:, 1]) / np.maximum(r, 1e-9)
    m = (r > rg - 1.0) & (r < rg + 2.0) & (t > g[0] - 1.5) & (t < g[-1] + 1.5) & (radial > 0.3)
    tb = np.arange(g[0] - 1.5, g[-1] + 1.5, 0.02); thb = np.linspace(-np.pi, np.pi, 181)
    img = np.full((len(thb) - 1, len(tb) - 1), np.nan)
    it = np.digitize(t[m], tb) - 1; ih = np.digitize(th[m], thb) - 1
    ok = (it >= 0) & (it < len(tb) - 1) & (ih >= 0) & (ih < len(thb) - 1)
    np.fmax.at(img, (ih[ok], it[ok]), r[m][ok]) if False else None
    img2 = np.full(img.shape, -np.inf); np.maximum.at(img2, (ih[ok], it[ok]), r[m][ok]); img2[np.isinf(img2)] = np.nan
    lab = np.zeros(img.shape); np.add.at(lab, (ih[ok], it[ok]), (L[near][m][ok] == 3).astype(float)); cnt = np.zeros(img.shape); np.add.at(cnt, (ih[ok], it[ok]), 1)
    np.save(f"work/g4_unwrap_{name}.npy", img2)
    v = img2.copy(); fin = np.isfinite(v); lo, hi = np.nanpercentile(v, [2, 98])
    g8 = np.clip((v - lo) / (hi - lo) * 255, 0, 255); g8[~fin] = 0
    gold = np.where(cnt > 0, lab / np.maximum(cnt, 1), 0.5)
    rgb = np.stack([g8, g8 * (0.6 + 0.4 * gold), g8 * (1 - 0.7 * gold)], -1).astype(np.uint8)
    Image.fromarray(rgb).resize((rgb.shape[1] * 2, rgb.shape[0] * 3), Image.NEAREST).save(f"work/g4_unwrap_{name}.png")
    print(name, img2.shape, np.isfinite(img2).mean().round(2))
