"""A17w: a17w_frame.json = a17v_frame.json (moon plane contains the stick axis, up = d) + the TRACED moon and ball:
O = traced outer-circle centre, moon_poly = traced outline (a17y_moon_outline.json) relative to O, ball2d moved toward the
band so the ball overlaps it >= 0.9 mm (owner art: ball nested in the hollow)."""
import json, numpy as np
T = json.load(open("a17w_moon_trace.json")); OL = json.load(open("a17y_moon_outline.json")); D = 4.5
V = json.load(open("a17v_frame.json")); G = json.load(open("a2c_frame.json")); m, d = np.array(G["m"]), np.array(G["d"])
EL = np.array(V["e_lat"]); mb = 70.9
uo, vo = np.array(T["outer"]["c"]) * D; ui, vi = np.array(T["inner"]["c"]) * D
O = m + d * (mb + vo) + EL * uo
UV = np.array(OL["outline_uv_mm"]); bu, bv = OL["ball_uv_mm"]; br = OL["ball_r_mm"]
from matplotlib.path import Path
inside = Path(UV).contains_point((bu, bv))
dist = np.linalg.norm(UV - [bu, bv], axis=1); dmin = dist.min(); k = np.argmin(dist)
if False:   # A17y: ball placed by tools/a17y_place.py
    v_ = (UV[k] - [bu, bv]) / dmin; bu, bv = np.array([bu, bv]) + v_ * (dmin - (br - 0.9))
print("ball centre inside the moon outline: %s; nearest outline %.2f mm, r %.2f -> overlap %.2f mm" % (inside, dmin, br, br - np.min(np.linalg.norm(UV - [bu, bv], axis=1))))
F = dict(V); F.update(O=O.tolist(), LIFT=0.0, R_O=float(T["outer"]["r"] * D), DX=float(ui - uo), C=float(vi - vo), R_I=float(T["inner"]["r"] * D),
                      R_ORB=float(br), tips=[[float(a - uo), float(b - vo)] for a, b in OL["tips_uv_mm"]],
                      moon_poly=[[float(a - uo), float(b - vo)] for a, b in UV], hidden=OL['hidden'], ball2d=[float(bu - uo), float(bv - vo)],
                      _note=__doc__)
json.dump(F, open("a17y_frame_raw.json", "w"), indent=1); print("R_O %.2f R_I %.2f DX %.2f C %.2f tips %s" % (F["R_O"], F["R_I"], F["DX"], F["C"], np.round(F["tips"], 2).tolist()))
