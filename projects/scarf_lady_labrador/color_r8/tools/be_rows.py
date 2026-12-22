"""be_rows.py BE.json : bare_edge rows with their face-frame place (a, b, h) and a plain name of the spot."""
import json, sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fgrid
o, eu, ev, en = fgrid.frame(); NM = ["skin", "black", "white", "blue", "yellow", "grey", "cream", "pink"]
d = json.load(open(sys.argv[1])); print(d.get("status"), d.get("findings"), d.get("area_mm2"))
for k, f in enumerate(d["list"]):
    q = np.array(f["at"]) - o; a, b, h = q @ eu, q @ ev, q @ en
    if np.hypot(a + 4.475, (b + 0.4) * 1.3) < 3.2: w = "her right eye"
    elif np.hypot(a - 6.725, (b - 0.17) * 1.3) < 3.2: w = "her left eye"
    elif 1.0 < b < 4.6 and -11 < a < 12 and h > -3: w = "brow"
    elif b >= 4.6 or h < -3: w = "hairline / temple"
    else: w = "other"
    print(f"{k:2d} {f['kind']:5s} {NM[f['strip_of']]} on {NM[f['belongs_to']]} clay  a {a:6.2f} b {b:6.2f} h {h:6.2f}  {f['area_mm2']:.3f} mm2  {f['length_mm']} x {f['width_mm']}  {w}")
