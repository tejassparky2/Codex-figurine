"""t6_tipclear.py IN.npz OUT.npz EYE R0 R1 : r8c, her LEFT outer corner ("r").  Past the designed 0.6 mm lash tail the clay carries 2-3 skin
knobs with black flecks on them (work/corner_r.jpg).  Black faces between R0 and R1 mm from the designed outer corner, outward of
a_out + 0.2 mm -> skin, so the lash ends in the designed tail and the knobs are plain skin.  A solid black wing over the knobs was tried
(t5_corner ALLVIS=r, RAD 0.75 / 1.25): skin knobs poking out of the black at 0.75, a 2 mm black blob with saw edges at 1.25 (work/corner_r_ab.jpg,
work/corner_r_d5.jpg): not kept."""
import sys, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
import importlib.util
sp_ = importlib.util.spec_from_file_location("f3", os.path.join(HERE, "f3_eyes.py")); f3 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(f3)
EYE, R0, R1 = sys.argv[3], float(sys.argv[4]), float(sys.argv[5])
z = dict(np.load(sys.argv[1])); V = z["v"]; F = z["f"].astype(np.int64); L = z["l"].copy()
o, eu, ev, en = fgrid.frame(); C = V[F].mean(1); q = C - o; a, b = q @ eu, q @ ev; near = np.linalg.norm(q, axis=1) < 14
info = {}; Aa = np.linspace(-9.5, 10.5, 4000)[None, :]; D, R = f3.design_all(Aa, np.zeros_like(Aa), info)
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
e = f3.EYES[EYE]; (ai, bi), (ao, bo) = e["inner"], e["outer"]; sg = np.sign(ao - ai); aout = D[EYE]["a_out"]; cb = bi + (bo - bi) * ((aout - ai) / (ao - ai))
d = np.hypot(a - aout, b - cb); m = near & (d > R0) & (d < R1) & (sg * (a - aout) > 0.2) & (L == 1)
L[m] = 0; print(f"{EYE}: black -> skin {m.sum()} faces {A[m].sum():.3f} mm2"); z["l"] = L; np.savez(sys.argv[2], **z)
