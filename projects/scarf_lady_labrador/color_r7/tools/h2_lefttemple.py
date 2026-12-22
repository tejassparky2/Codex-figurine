"""TRIED, FAILED (r7b, not in run_r7b.sh): 7.91 mm2 skin -> black, the front-view line was really the cheek silhouette -> a black blob on her left cheek at R35-R90 (look/b11.jpg).
h2_lefttemple.py SPEC_OUT.json : r7b, her LEFT temple / hair curtain beside the left eye, seen from the FRONT (retouch view -22.52,-35.56,125.39
yaw 0 elev -5, look/b9_chip.jpg).  Same rule as h1_hairline.py (bust r3j j5): ONE spline on the sculpted edge of the hair lock (traced on the clay),
hair side band skin -> black (W_HAIR), face side band black -> skin (W_SKIN), tapered ends; + the skin chip between the strand arcs on the lock
(u 0.3..3.3, v 0.7..2.7) -> black."""
import sys, json, numpy as np
from scipy.interpolate import splprep, splev
VIEW = [-22.52, -35.56, 125.39, 0, -5]; W_HAIR, W_SKIN = 1.2, 0.45
LINE = [(-0.25, 3.3), (0.0, 2.4), (0.35, 1.5), (0.6, 0.7), (0.85, 0.0), (1.05, -0.8), (1.3, -1.6), (1.55, -2.5), (1.8, -3.3)]
P = np.array(LINE, float); tck, _ = splprep(P.T, s=0.01); e = np.array(splev(np.linspace(0, 1, 300), tck)).T
t = np.gradient(e, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.stack([-t[:, 1], t[:, 0]], 1)        # travel runs down: left of travel = +u side = hair
if n[len(n) // 2, 0] < 0: n = -n
f = lambda w, k=40: np.r_[np.linspace(.15, w, k), np.full(len(e) - 2 * k, w), np.linspace(w, .15, k)][:, None]
hair = np.vstack([e, (e + n * f(W_HAIR))[::-1]]); skin = np.vstack([e, (e - n * f(W_SKIN))[::-1]])
k = e[:, 1] > 0.7; chip = np.vstack([e[k], [[3.4, 0.7], [3.4, 3.3]]])
json.dump([{"name": "her left temple: skin on the hair-lock side of the sculpted lock edge -> black", "view": VIEW, "poly": hair[::2].round(3).tolist(), "to": 1, "from": [0], "deep": 0.6},
           {"name": "her left temple: black on the face side of the lock edge -> skin", "view": VIEW, "poly": skin[::2].round(3).tolist(), "to": 0, "from": [1], "deep": 0.6},
           {"name": "her left temple: skin chip between the strand arcs on the lock -> black", "view": VIEW, "poly": chip.round(3).tolist(), "to": 1, "from": [0], "deep": 0.6}],
          open(sys.argv[1], "w"), indent=0)
