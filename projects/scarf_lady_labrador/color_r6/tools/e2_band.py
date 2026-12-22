"""e2_band.py M1.npz OUT.npz SPEC_OUT.json [GROW=0.05]: the upper lash as ONE band on the bevel that e1_membrane made (r6).
Why not r3m's geodesic band (kept as e2_band_geodesic_NOT_USED.py): her comb is a relief whose tooth tips sit on the eyeball,
so the eyeball / lid edge it seeds from is itself a saw-tooth.  Here: band = the bevel (patch) seen in the eye frame,
lower edge = the smoothed lower envelope of the bevel AND of the solid tooth stubs left under it (running min 0.15 mm + Gauss), upper edge = the smooth bead line
of rt6_eyes.json; old lash black / white specks off the eyeball near the lash -> skin; eyeball black outside the iris
ellipse and outside the band -> white.  The polygon is written as a retouch spec (scripts/auto/retouch.py cuts the triangles)."""
import sys, json
import numpy as np
from matplotlib.path import Path as MP
from scipy.ndimage import gaussian_filter1d, minimum_filter1d
sys.path.insert(0, __file__.rsplit("e2_band.py", 1)[0])
import e0 as m0
GROW = float(sys.argv[4]) if len(sys.argv) > 4 else 0.05
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); C = V[F].mean(1)
PM = np.load(sys.argv[1].replace(".npz", "_patch.npy")); eyes = [np.asarray(m0.FR[f"eye_{k}_3d"], float) for k in ("l", "r")]
em = m0.RD.EmbreeIds(V, F); thin = m0.thin_all(em, V, F, C, eyes) | PM
T = V[F]; A = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); spec = []
for k in ("l", "r"):
    E = m0.Eye(k); eye = m0.eyeball(E, V, F, L, C, thin); xy, zz = E.xyz(C); who = "right" if k == "l" else "left"
    al, la = m0._spec(k); iris = next(r for r in m0.RT if r["name"].startswith(f"her {who} eye") and "iris" in r["name"]); ip = np.asarray(iris["poly"], float); ic = ip.mean(0)
    box = m0.SPEC[k]["regions"][0]["box"]; reg = (xy[:, 0] > box[0]) & (xy[:, 0] < box[1]) & (xy[:, 1] > box[2]) & (xy[:, 1] < box[3]) & (zz > -2.5) & (zz < 3)
    pm = PM & reg; x0, x1 = E.lash[:, 0].min(), E.lash[:, 0].max(); xs = np.arange(x0, x1 + 1e-9, 0.02)
    # lower envelope of the bevel per 0.02 mm column (vertices), smoothed
    ins_ir = MP(ic + (ip - ic) * 1.08).contains_points(xy); stub = reg & eye & (L == 1) & ~ins_ir & (E.t_up.query(xy)[0] < E.t_lo.query(xy)[0])   # solid tooth stubs (too thick for the patch) + old lash black on the eyeball between them
    pv = np.unique(F[pm | stub]); pxy = E.xyz(V[pv])[0]; col = np.clip(np.round((pxy[:, 0] - x0) / 0.02).astype(int), 0, len(xs) - 1); lo = np.full(len(xs), np.inf); np.minimum.at(lo, col, pxy[:, 1])
    ok = np.isfinite(lo); lo = np.interp(xs, xs[ok], lo[ok]); lo = gaussian_filter1d(minimum_filter1d(lo, 15, mode="nearest"), 10, mode="nearest") - GROW
    # upper edge = upper chain of the smooth bead polygon
    P = E.lash; i0, i1 = int(np.argmin(P[:, 0])), int(np.argmax(P[:, 0])); n = len(P); ch = lambda a, b: P[[(a + j) % n for j in range((b - a) % n + 1)]]
    c1, c2 = ch(i0, i1), ch(i1, i0)[::-1]; up = c1 if c1[:, 1].mean() > c2[:, 1].mean() else c2; hi = gaussian_filter1d(np.interp(xs, up[:, 0], up[:, 1]), 6, mode="nearest")
    mid = 0.5 * (hi + lo); half = np.maximum(0.5 * (hi - lo), 0.12); s = np.minimum(xs - x0, x1 - xs); half = half * np.clip(s / 0.5, 0.0, 1.0) ** 0.7       # to a point at both ends
    poly = np.vstack([np.c_[xs, mid + half], np.c_[xs, mid - half][::-1]])[::3]
    inb = MP(poly).contains_points(xy); near_l = np.zeros(len(F), bool); ri = np.flatnonzero(reg); near_l[ri] = (E.t_lash.query(xy[ri])[0] < 0.9) | MP(E.lash).contains_points(xy[ri])
    clear = reg & ~eye & (near_l | PM) & ((L == 1) | (L == 2)) & ~inb; L[clear] = 0
    w = reg & eye & (L == 1) & ~ins_ir & ~inb; L[w] = 2
    spec.append({"name": f"her {who} eye: upper lash = one band on the bevel (e2_band)", "view": al["view"], "poly": poly.round(3).tolist(), "to": 1, "from": [0, 2], "deep": 0.6})
    print(f"eye {k}: band polygon {len(poly)} pts, height median {np.median(2 * half[25:-25]):.2f} max {2 * half.max():.2f} mm, x {x0:.2f}..{x1:.2f}; old black/white off the eyeball -> skin {A[clear].sum():.2f} mm2; eyeball black outside iris + band -> white {A[w].sum():.2f} mm2")
z["l"] = L.astype(z["l"].dtype); np.savez(sys.argv[2], **z); json.dump(spec, open(sys.argv[3], "w"), indent=1)
