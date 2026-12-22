"""t4_lidsmooth.py IN.npz OUT.npz [R FEATHER WAVE] : r8b clay fix of her RIGHT lower lid's serrated outer half with the proven
scripts/auto/clay_smooth.py (smooth_along, height field along the local normal): the line runs on the designed lower-lid curve (f3_eyes.py
design, a = -6.95 .. -4.9) at the surface height.  Every vertex of a non-skin face (eyeball white / iris / lash) is put back afterwards, so
the eyeball never moves (r6 failed by moving it).  r8b TRIED first (t3_trim.py): pulling lid vertices down in the face plane made a 0.48 mm
cliff (sphere mask) or moved nothing (skin-only mask: the teeth are height bumps on the rim, not in-plane flaps)."""
import sys, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
sys.path.insert(0, "C:/Users/tejas/Documents/figurines/scripts/auto"); from clay_smooth import smooth_along
os.environ.setdefault("IRIS_DA", "0.46")
import importlib.util
g = None
sp_ = importlib.util.spec_from_file_location("f3", os.path.join(HERE, "f3_eyes.py")); f3 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(f3)
r = float(sys.argv[3]) if len(sys.argv) > 3 else 0.30; fe = float(sys.argv[4]) if len(sys.argv) > 4 else 0.30; wv = float(sys.argv[5]) if len(sys.argv) > 5 else 1.2
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]
o, eu, ev, en = fgrid.frame(); info = {}
Aa = np.linspace(-9, 0, 2000)[None, :]; D, R = f3.design_all(Aa, np.zeros_like(Aa), info); lc = D["l"]["lo_curve"]; lc = lc[np.argsort(lc[:, 0])]
aa = np.linspace(-6.95, -4.9, 12); bb = np.interp(aa, lc[:, 0], lc[:, 1]) - 0.02
C = V[F].mean(1); keep = np.linalg.norm(C - o, axis=1) < 12
g = fgrid.grid(V, F, keep, o, eu, ev, en, -7.2, -4.6, -1.2, 0.2, 100)
j = np.clip(((aa - g["a0"]) * 100).astype(int), 0, g["W"] - 1); i = np.clip(((g["b1"] - bb) * 100).astype(int), 0, g["H"] - 1); hh = g["h"][i, j]
ok = np.isfinite(hh); pts = o + aa[ok, None] * eu + bb[ok, None] * ev + hh[ok, None] * en
V2 = smooth_along(V, F, pts.tolist(), r, fe, wv)
if os.environ.get("STUB", "0") == "1":     # r8b TRIED, NOT KEPT (STUB=1 crumpled the corner into spikes, work/fast_b2s.jpg): the stub fin just past her right outer corner (face frame -7.6..-6.8, b -0.15..-0.35; R35 / R60 pictures)
    a2 = np.linspace(-7.6, -6.8, 6); b2 = np.linspace(-0.18, -0.36, 6); j2 = np.clip(((a2 - g["a0"]) * 100).astype(int), 0, g["W"] - 1); i2 = np.clip(((g["b1"] - b2) * 100).astype(int), 0, g["H"] - 1)
    h2 = g["h"][i2, j2]; k2 = np.isfinite(h2); V2 = smooth_along(V2, F, (o + a2[k2, None] * eu + b2[k2, None] * ev + h2[k2, None] * en).tolist(), 0.25, 0.25, 1.0)
nonskin = np.zeros(len(V), bool); nonskin[F[L != 0].ravel()] = True
d = np.linalg.norm(V2 - V, axis=1); back = nonskin & (d > 0); V2[back] = V[back]
d = np.linalg.norm(V2 - V, axis=1); A = 0.5 * np.linalg.norm(np.cross(V2[F[:, 1]] - V2[F[:, 0]], V2[F[:, 2]] - V2[F[:, 0]]), axis=1)
t = np.isin(F, np.flatnonzero(d > 0)).any(1)
print(f"line {ok.sum()} points; moved {(d > 1e-4).sum()} skin vertices (eyeball / lash vertices put back: {back.sum()}), max {d.max():.3f} mm; min face area there {A[t].min() if t.any() else 0:.2e}")
z["v"] = V2.astype(z["v"].dtype); np.savez(sys.argv[2], **z)
