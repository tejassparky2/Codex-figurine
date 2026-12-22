"""t3_trim.py IN.npz OUT.npz [A0 A1] : r8b clay trim of her RIGHT lower lid's serrated outer half (owner rule "clay follows paint": the sculpted
teeth stick up past the painted lower-lid line and show skin teeth with white / black slits at L35 / L60).  In the face frame (frame_r8.json),
lid vertices between a = A0..A1 that sit ABOVE the designed lower-lid curve (f3_eyes.py design, b > lo(a) - 0.02) and ABOVE the eyeball sphere
(fitted to her white + iris faces; > R + 0.06 mm) are pulled straight down (-up) to lo(a) - 0.03.  Eyeball vertices never move (r6 failed by
moving them).  Faces, labels and topology are unchanged; reports the max move and the smallest face area."""
import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fgrid
os.environ.setdefault("IRIS_DA", "0.46")
import importlib.util
spec = importlib.util.spec_from_file_location("f3", os.path.join(os.path.dirname(os.path.abspath(__file__)), "f3_eyes.py")); f3 = importlib.util.module_from_spec(spec); spec.loader.exec_module(f3)
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float).copy(); F = z["f"].astype(np.int64); L = z["l"]
A0 = float(sys.argv[3]) if len(sys.argv) > 3 else -6.75; A1 = float(sys.argv[4]) if len(sys.argv) > 4 else -4.9
o, eu, ev, en = fgrid.frame(); q = V - o; a, b, h = q @ eu, q @ ev, q @ en
e = f3.EYES["l"]; (ai, bi), (ao, bo) = e["inner"], e["outer"]; info = {}
Aa = np.linspace(-9, 0, 2000)[None, :]; Bb = np.zeros_like(Aa); D, R = f3.design_all(Aa, Bb, info); d = D["l"]
lo = lambda x: np.interp(x, d["lo_curve"][::-1, 0] if d["lo_curve"][0, 0] > d["lo_curve"][-1, 0] else d["lo_curve"][:, 0], d["lo_curve"][::-1, 1] if d["lo_curve"][0, 0] > d["lo_curve"][-1, 0] else d["lo_curve"][:, 1])
# eyeball sphere from her right eye's white / iris faces (visible part of the almond)
C = V[F].mean(1); qc = C - o; ca, cb = qc @ eu, qc @ ev
eye = np.flatnonzero(np.isin(L, [1, 2]) & (ca < -2.6) & (ca > -6.4) & (cb > lo(ca) + 0.05) & (cb < 0.35) & (np.linalg.norm(qc, axis=1) < 12))
P = np.unique(F[eye]); X = V[P]; Am = np.c_[2 * X, np.ones(len(X))]; sol = np.linalg.lstsq(Am, (X * X).sum(1), rcond=None)[0]; cen = sol[:3]; Rs = np.sqrt(sol[3] + cen @ cen)
res = np.abs(np.linalg.norm(X - cen, axis=1) - Rs); print(f"eyeball sphere r {Rs:.3f} mm from {len(P)} vertices, fit residual p50 {np.median(res):.3f} p90 {np.percentile(res, 90):.3f}")
ds = np.linalg.norm(V - cen, axis=1) - Rs
# r8b try 2: the first try (sphere mask only, band lo + 0.45) moved eyeball vertices too: a 0.48 mm cliff at a -6.4 (work/fast_b2.jpg).
# Now: only vertices whose every face is SKIN (lid clay; the eyeball is painted white / black) move, the band is lo .. lo + 0.30, the move
# fades out over 0.3 mm at both a ends and is capped at 0.30 mm.
nonskin = np.zeros(len(V), bool); nonskin[F[L != 0].ravel()] = True
lob = lo(a); cand = (a > A0) & (a < A1) & (b > lob - 0.02) & (b < lob + 0.30) & (ds > 0.06) & ~nonskin & (np.linalg.norm(q, axis=1) < 12) & (h > -3)
wa = np.clip(np.minimum(a - A0, A1 - a) / 0.3, 0, 1); wa = wa * wa * (3 - 2 * wa)
mv = np.where(cand, np.minimum(b - (lob - 0.03), 0.30) * wa, 0.0); V -= mv[:, None] * ev[None, :]
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); touched = np.isin(F, np.flatnonzero(cand)).any(1)
print(f"moved {cand.sum()} vertices, max {mv.max():.3f} mm, mean {mv[cand].mean() if cand.any() else 0:.3f}; touched faces {touched.sum()}, min area there {A[touched].min() if touched.any() else 0:.2e} mm2")
z["v"] = V.astype(z["v"].dtype); np.savez(sys.argv[2], **z)
