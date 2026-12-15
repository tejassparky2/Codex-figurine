"""tseg2: how far can one part move while it is seated (the owner holds it against the joint and slides it)?  For each in-plane
direction the largest move with overlap <= TOL mm3 (exact boolean), seated and opened 0.1 mm (glue film).  Rotation about
the slide axis through the joint centre: largest angle, and the shift it gives at the far end of the part.  With pins: the
pins' own play is added as solid pins (1.75 mm) fixed in the other part.
usage: t6_shift.py A.npz B.npz AXIS(A leaves B along) OUT.json [pins.json PART_OF_B]"""
from jlib import *
import json
from pin_holes import place
OPENS = [float(x) for x in os.environ.get('OPENS', '0,0.1,0.5,1.0').split(',')]; TOL = 0.5; A = np.load(sys.argv[1]); B = np.load(sys.argv[2]); d = np.array([float(x) for x in sys.argv[3].split(",")]); d /= np.linalg.norm(d); MA = mk(A["v"], A["f"]); MB = mk(B["v"], B["f"])
if len(sys.argv) > 5:
    for p in json.load(open(sys.argv[5])):
        if set(p["parts"]) == set(sys.argv[6].split(",")): MB = MB + place(m3.Manifold.cylinder(2 * p["depth"] - 0.4, 0.875, 0.875, 48, True), np.array(p["axis"]), np.array(p["at"]))
cap = A["cap"].astype(bool); ctr = A["v"][A["f"][cap]].mean((0, 1)); far = np.linalg.norm(np.cross(A["v"] - ctr, d), axis=1).max()
u = np.array([1.0, 0, 0]); u -= d * (u @ d); u /= np.linalg.norm(u); w = np.cross(d, u); w *= np.sign(w[2] or 1)
base = {}
def ov(T, open_): return abs((MA.transform(np.c_[T[:, :3], T[:, 3] + open_ * d].tolist()) ^ MB).volume())
def tr(v): return np.c_[np.eye(3), v]
def rt(deg):
    a = np.radians(deg); K = np.array([[0, -d[2], d[1]], [d[2], 0, -d[0]], [-d[1], d[0], 0]]); Rm = np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K; return np.c_[Rm, ctr - Rm @ ctr]
def largest(fn, hi, op):
    b0 = ov(tr(np.zeros(3)), op); lo = 0.0; 
    if ov(fn(hi), op) - b0 <= TOL: return hi
    for _ in range(6):
        m = (lo + hi) / 2
        if ov(fn(m), op) - b0 <= TOL: lo = m
        else: hi = m
    return round(lo, 3)
rep = {"tol_mm3": TOL, "axis": d.round(3).tolist(), "far_point_mm": round(float(far), 1)}
for op in OPENS:
    r = {n: largest(lambda t, v=v: tr(t * v), 1.5, op) for n, v in (("+u (x)", u), ("-u", -u), ("+w (up)", w), ("-w", -w))}; a1 = largest(lambda t: rt(t), 1.5, op); a2 = largest(lambda t: rt(-t), 1.5, op)
    r["turn_deg +/-"] = [a1, a2]; r["turn_shift_at_far_mm"] = round(float(np.radians(max(a1, a2)) * far), 3); rep[f"opened_{op}mm"] = r; print(op, r, flush=True)
json.dump(rep, open(sys.argv[4], "w"), indent=1)
