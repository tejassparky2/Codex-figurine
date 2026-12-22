"""h1_hairline.py SPEC_OUT.json : r6c hairline, her RIGHT side (viewer left), after couple_bust_glasses_saree/color_r3j/tools/j5_hair.py:
ONE spline from the parting side to the temple on the outer edge of the sculpted strands, traced on look/d5_hairR.jpg
(retouch view -39,-41,131 yaw 5 elev 10).  Hair band (W_HAIR mm on the hair side): skin -> black.  Skin band (W_SKIN mm on the face side): black -> skin.
Bands taper to 0.2 mm at both ends so they join the old edge without a step.  Cut by scripts/auto/retouch.py apply."""
import sys, json, numpy as np
from scipy.interpolate import splprep, splev
VIEW = [-39, -41, 131, 5, 10]; W_HAIR, W_SKIN = 0.8, 0.9
LINE = [(6.9, 3.0), (6.0, 2.55), (5.0, 2.3), (4.0, 2.15), (3.0, 2.05), (2.0, 1.95), (1.0, 1.75), (0.0, 1.45), (-1.0, 1.15), (-1.7, 0.8), (-2.1, 0.3), (-2.25, -0.4), (-2.5, -1.1), (-2.9, -1.8),
        (-3.4, -2.5), (-4.0, -2.95), (-4.6, -3.3), (-4.95, -3.9), (-5.05, -4.6), (-5.15, -5.3), (-5.35, -6.0), (-5.6, -6.8)]
P = np.array(LINE, float); tck, _ = splprep(P.T, s=0.02); e = np.array(splev(np.linspace(0, 1, 400), tck)).T
t = np.gradient(e, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.stack([t[:, 1], -t[:, 0]], 1)      # right of travel = hair side here (travel runs down / left)
f = lambda w, k=50: np.r_[np.linspace(.2, w, k), np.full(len(e) - 2 * k, w), np.linspace(w, .2, k)][:, None]
hair = np.vstack([e, (e + n * f(W_HAIR))[::-1]]); skin = np.vstack([e, (e - n * f(W_SKIN))[::-1]])
json.dump([{"name": "her right hairline: skin on the hair side of the spline -> black", "view": VIEW, "poly": hair[::2].round(3).tolist(), "to": 1, "from": [0], "deep": 0.6},
           {"name": "her right hairline: black on the face side of the spline -> skin", "view": VIEW, "poly": skin[::2].round(3).tolist(), "to": 0, "from": [1], "deep": 0.6}], open(sys.argv[1], "w"), indent=0)
