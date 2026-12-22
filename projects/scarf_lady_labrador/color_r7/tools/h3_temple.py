"""h3_temple.py SPEC_OUT.json : r7b, her LEFT temple hair edge seen from her left side (retouch view -18.68,-31.66,128.50 yaw -44 elev 5 ~ R60,
look/b13.jpg): one spline along the lower edge of the temple strands (j5 rule, as h1_hairline.py), hair band skin -> black, face band black -> skin;
removes the jagged notch (skin chip) at u -0.9..-0.6 and the skin spikes at u 2.4..2.9.  The face band stops at u 2.3 (the hair curtain starts there).
TRIED FIRST, DISCARDED: the same rule from the FRONT (h2_lefttemple.py): the 'edge' traced there was the cheek turning away, it painted a black blob
on her left cheek seen at R35 / R60 / R90 (look/b11.jpg)."""
import sys, json, numpy as np
from scipy.interpolate import splprep, splev
VIEW = [-18.68, -31.66, 128.50, -44, 5]; W_HAIR, W_SKIN = 0.55, 0.35
LINE = [(-3.0, 2.4), (-2.0, 1.88), (-1.5, 1.55), (-1.0, 1.05), (-0.6, 0.45), (-0.2, 0.12), (0.5, 0.0), (1.0, -0.05), (1.8, -0.2), (2.3, -0.38), (2.7, -0.5)]
P = np.array(LINE, float); tck, _ = splprep(P.T, s=0.005); e = np.array(splev(np.linspace(0, 1, 300), tck)).T
t = np.gradient(e, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.stack([-t[:, 1], t[:, 0]], 1)
if n[len(n) // 2, 1] < 0: n = -n                                                   # hair = above the line
f = lambda w, k=30: np.r_[np.linspace(.15, w, k), np.full(len(e) - 2 * k, w), np.linspace(w, .15, k)][:, None]
hair = np.vstack([e, (e + n * f(W_HAIR))[::-1]]); es = e[e[:, 0] < 2.3]; ns = n[e[:, 0] < 2.3]; g = lambda w, k=30: np.r_[np.linspace(.15, w, k), np.full(len(es) - 2 * k, w), np.linspace(w, .15, k)][:, None]
skin = np.vstack([es, (es - ns * g(W_SKIN))[::-1]])
json.dump([{"name": "her left temple: skin above the strand-edge spline -> black", "view": VIEW, "poly": hair[::2].round(3).tolist(), "to": 1, "from": [0], "deep": 0.6},
           {"name": "her left temple: black below the spline -> skin", "view": VIEW, "poly": skin[::2].round(3).tolist(), "to": 0, "from": [1], "deep": 0.6}], open(sys.argv[1], "w"), indent=0)
