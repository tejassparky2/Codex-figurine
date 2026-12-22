"""h4_rtemple_top.py SPEC_OUT.json : r7b, her RIGHT temple top (the two ragged chips left by r6c's h1 spline), retouch view -40.5,-41.2,131.8 yaw 5
elev 10 (look/b19.jpg): one short spline on the lower edge of the sculpted strand, hair band 0.3 skin -> black, face band 0.3 black -> skin, tapered."""
import sys, json, numpy as np
from scipy.interpolate import splprep, splev
VIEW = [-40.5, -41.2, 131.8, 5, 10]; W = 0.3
LINE = [(-0.55, 0.0), (-0.3, 0.12), (0.3, 0.35), (1.0, 0.6), (1.6, 0.8), (2.1, 0.93), (2.5, 1.02)]
P = np.array(LINE, float); tck, _ = splprep(P.T, s=0.002, k=3); e = np.array(splev(np.linspace(0, 1, 200), tck)).T
t = np.gradient(e, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.stack([-t[:, 1], t[:, 0]], 1)
if n[100, 1] < 0: n = -n
f = lambda w, k=25: np.r_[np.linspace(.08, w, k), np.full(len(e) - 2 * k, w), np.linspace(w, .08, k)][:, None]
json.dump([{"name": "her right temple top: skin above the strand-edge spline -> black", "view": VIEW, "poly": np.vstack([e, (e + n * f(W))[::-1]])[::2].round(3).tolist(), "to": 1, "from": [0], "deep": 0.6},
           {"name": "her right temple top: black below the spline -> skin", "view": VIEW, "poly": np.vstack([e, (e - n * f(W))[::-1]])[::2].round(3).tolist(), "to": 0, "from": [1], "deep": 0.6}], open(sys.argv[1], "w"), indent=0)
