"""v37_linecut.py IN OUT CONFIG.py : redraw ONE soft colour edge as one smooth line (exact cut in a view), only within `band` mm of it.
Best of 3 tries on the right brow top edge (2026-12-22): pair smoothing left 0.1-0.2 mm spikes, the surface contest with line seeds wobbled.
CONFIG: VIEWS as v34_surf; LINES = [(view, label left of travel, label right, pts, band_mm, depth_mm)]; spline through pts, y down."""
import sys, runpy
from pathlib import Path
import numpy as np
from scipy.interpolate import splprep, splev
from scipy.spatial import cKDTree
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
import face_trace as FT
a = sys.argv; cfg = runpy.run_path(a[3]); d = np.load(a[1], allow_pickle=True); V, F, L = d["v"].astype(float), d["f"].astype(np.int64), d["l"].astype(int).copy()
ex = {k: d[k] for k in d.files if k not in "vfl"}; fa = [k for k in ex if ex[k].ndim and len(ex[k]) == len(F)]
for v, A, B, pts, band, depth, *only in cfg["LINES"]:                                   # only: the one label this line may paint (line ends that meet another line)
    (yaw, el), c, (hw, hh), ppm, k = cfg["VIEWS"][v]; dr, s, u = RD.basis(RD.view_dir(yaw, el)); c = np.array(c, float); P = np.array(pts, float) * k
    xy = np.c_[(P[:, 0] + .5) / ppm - hw, hh - (P[:, 1] + .5) / ppm]; q = np.array(splev(np.linspace(0, 1, 3000), splprep(xy.T, s=len(xy) * cfg.get("SM", 0.03) ** 2)[0])).T
    t = np.gradient(q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; N = np.c_[-t[:, 1], t[:, 0]]                       # left of travel (y up)
    E = RD.EmbreeIds(V, F); o = c + q[:, :1] * s + q[:, 1:] * u - dr * 1000; pr, dist = E.cast(o, np.repeat(dr[None], len(o), 0)); z0 = dist - 1000
    def field(X, band=band):
        p = np.c_[(X - c) @ s, (X - c) @ u]; dd, i = cKDTree(q).query(p); f = ((p - q[i]) * N[i]).sum(1)
        return np.where((dd < band) & (i > 0) & (i < len(q) - 1) & (np.abs((X - c) @ dr - z0[i]) < depth), f, np.nan)
    near = np.flatnonzero((np.abs(V - c) < max(hw, hh) + 2).all(1)); fld = np.full(len(V), np.nan); fld[near] = field(V[near], band + 1.0)   # wide: big triangles must have all 3 corners
    fld[np.abs(fld) < 0.004] = 0.0
    V, F, arrs, n = FT.cut_split(V, F, fld, [L] + [ex[k] for k in fa]); L = arrs[0]; [ex.__setitem__(k_, t_) for k_, t_ in zip(fa, arrs[1:])]
    C = V[F].mean(1); m = np.flatnonzero((np.abs(C - c) < max(hw, hh) + 2).all(1) & np.isin(L, (A, B))); f = field(C[m]); g = np.isfinite(f); new = np.where(f > 0, A, B); ch = g & (new != L[m]) & (np.isin(new, only) if only else True); L[m[ch]] = new[ch]
    print(v, "cut", n, "relabelled", int(ch.sum()))
np.savez(a[2], v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(d["l"].dtype), **ex)
