"""t5_corner.py IN.npz OUT.npz [RAD=0.8] : r8b outer eye corners.  Her sculpted lash flick (a thin clay fin past each outer corner) showed skin
sides with black ragged bits at R35 / R60 / from below (zoom_all): the face-on design paints only its top.  Here every SKIN face of the fin
that the face-on view cannot see (hidden by >= 0.05 mm), within RAD mm of the designed outer corner, outward of a_out - 0.25 and above
chord - 0.12 mm, turns black, so the flick reads as one black wing from every side.  Eyeball (white) and lower lid are never touched."""
import sys, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
import importlib.util
sp_ = importlib.util.spec_from_file_location("f3", os.path.join(HERE, "f3_eyes.py")); f3 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(f3)
RAD = float(sys.argv[3]) if len(sys.argv) > 3 else 0.8; BLO = float(sys.argv[4]) if len(sys.argv) > 4 else 0.02; ALLVIS = os.environ.get("ALLVIS", "")   # r8c try: eyes named here (e.g. "l") also turn VISIBLE skin of the flick black (one solid wing)   # r8b try 1 (a_out - 0.25, chord - 0.12) turned the lower-lid corner crinkle black at 0 / L20 (work/za_c1.jpg)
z = dict(np.load(sys.argv[1])); V = z["v"]; F = z["f"].astype(np.int64); L = z["l"].copy()
o, eu, ev, en = fgrid.frame(); C = V[F].mean(1); q = C - o; a, b, h = q @ eu, q @ ev, q @ en; near = np.linalg.norm(q, axis=1) < 14
g = fgrid.grid(V, F, near, o, eu, ev, en, -9.0, 10.5, -1.6, 1.6, 80); hf = np.where(np.isfinite(g["h"]), g["h"], -99.0); hm = fgrid.sample(hf, g, C, -99)
info = {}; Aa = np.linspace(-9.5, 10.5, 4000)[None, :]; D, R = f3.design_all(Aa, np.zeros_like(Aa), info)
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); tot = 0
ONLY = os.environ.get("ONLY", "lr")
for s, e in [kv for kv in f3.EYES.items() if kv[0] in ONLY]:
    (ai, bi), (ao, bo) = e["inner"], e["outer"]; sg = np.sign(ao - ai); aout = D[s]["a_out"]; ch = lambda x: bi + (bo - bi) * ((x - ai) / (ao - ai))
    cb = ch(aout); m = near & (np.hypot(a - aout, b - cb) < RAD) & (sg * (a - aout) > -0.10) & (b > ch(a) + BLO) & (L == 0) & ((h < hm - 0.05) | (s in ALLVIS))
    L[m] = 1; tot += A[m].sum(); print(f"{s}: corner ({aout:.2f}, {cb:.2f}) hidden skin -> black {m.sum()} faces {A[m].sum():.3f} mm2")
z["l"] = L; np.savez(sys.argv[2], **z)
