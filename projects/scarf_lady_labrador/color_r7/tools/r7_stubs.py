"""r7_stubs.py SPEC_OUT.json: her right eye, outer third (x < -0.95 mm in the eye frame, clear of the iris): the solid comb-tooth stubs that hang
over the eyeball stay black on their sides (black saw-tooth at L35 / L60 in r7 try 1) -> white like the eyeball behind them; deep 1.5 mm so the
stub sides are reached, not only the front-most face.  Almond = color_r6/tools/e0.Eye (r5e trace on the clay)."""
import sys, json, numpy as np
sys.path.insert(0, "C:/Users/tejas/Documents/figurines/projects/scarf_lady_labrador/color_r6/tools")
import e0
e = e0.Eye("l"); up = e.upper[np.argsort(e.upper[:, 0])]; lo = e.lower[np.argsort(e.lower[:, 0])]; X = -0.95
u = up[up[:, 0] < X] - [0, 0.03]; l = lo[lo[:, 0] < X]
poly = np.vstack([u, [[X, np.interp(X, up[:, 0], up[:, 1]) - 0.03]], [[X, np.interp(X, lo[:, 0], lo[:, 1])]], l[::-1]])[::2]
al, _ = e0._spec("l")
json.dump([{"name": "her right eye outer third: black tooth stubs over the eyeball -> white (sides too)", "view": al["view"], "poly": poly.round(3).tolist(), "to": 2, "from": [1], "deep": 1.5}], open(sys.argv[1], "w"), indent=1)
