"""q3 bindi (owner 2026-12-14: "use bindi as same in real photo"): the real photo's bindi is a red U-shaped crescent
(chandrakor), open at the top.  Coordinator's photo measurement vs the pupil distance D: outer width 0.134 D, height
0.10 D, stroke 0.03 D, centre 0.29 D above the pupils' midpoint on the midline (= the current disc centre).  At true
size the stroke (0.24 mm) is under the 0.4 mm nozzle, so the stroke is STROKE mm and the U is scaled up only as far as
needed: outer width WOUT, height = WOUT x 0.10/0.134.  Centreline = lower semicircle radius r = (WOUT - STROKE)/2 plus
straight arms up to the cap; field = distance to the centreline - STROKE/2 (round caps), in the bride frame (u, v)
projected along her face normal, front faces only (n > -2).  The old disc (red faces within 1.2 mm of the centre)
-> skin, then face_trace.cut_split on the U field (conforming, watertight) -> red + protect.
usage: q3_bindi.py IN.npz OUT.npz [WOUT] [STROKE]"""
import sys, json
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[2] / "scripts"))
import numpy as np, v8 as job
from face_trace import cut_split
WOUT = float(sys.argv[3]) if len(sys.argv) > 3 else 1.40
W_ = float(sys.argv[4]) if len(sys.argv) > 4 else 0.42
HOUT = WOUT * 0.10 / 0.134
z = dict(np.load(sys.argv[1]))
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
keys = [k for k in z if k not in ("v", "f", "l") and len(z[k]) == len(F)]
fr = json.load(open(H / "work" / "frames.json"))["bride"]
o, R, U, N = (np.asarray(fr[k], float) for k in ("origin", "right", "up", "normal")); D = fr["interocular_mm"]
c = V[F].mean(1); cu, cv, cn = (c - o) @ R, (c - o) @ U, (c - o) @ N
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
per = z["person"]
# current disc: red, front, near 0.285 D above the eye midpoint
near = (per == 1) & (L == job.RED) & (np.abs(cu) < 2.5) & (np.abs(cv - 0.285 * D) < 1.5) & (cn > -2)
uc = float((cu[near] * A[near]).sum() / A[near].sum()); vc = float((cv[near] * A[near]).sum() / A[near].sum())
info = {"old_disc_mm2": round(float(A[near].sum()), 3), "centre_uv": [round(uc, 3), round(vc, 3)], "centre_over_D": round(vc / D, 3),
        "WOUT": WOUT, "HOUT": round(HOUT, 3), "STROKE": W_, "D": round(D, 3)}
L[near] = job.SKIN
r = (WOUT - W_) / 2
a = HOUT - r - W_                     # arm length above the semicircle centre (straight part)
yc = (a - r) / 2                      # bbox centre of the centreline+stroke, relative to the semicircle centre
info.update(r=round(r, 3), arm=round(a, 3), opening_mm=round(WOUT - 2 * W_, 3))


def field(P):
    x = (P - o) @ R - uc; y = (P - o) @ U - vc + yc     # y = 0 at the semicircle centre
    d_arc = np.abs(np.hypot(x, y) - r)                  # lower semicircle only
    d_arc = np.where(y <= 0, d_arc, np.inf)
    d_arm = np.hypot(np.abs(x) - r, np.where(y < 0, y, np.where(y > max(a, 0), y - max(a, 0), 0)))
    return np.minimum(d_arc, d_arm) - W_ / 2


# refine first: the skin round the old disc has ~0.2 mm faces, and cut_split puts each new vertex by LINEAR
# interpolation, so a 0.28 mm inner radius cut across them came out polygonal with notches (first try).  Plane cuts
# (exact for a linear field, watertight, tmin-snapped) on a GRID mm lattice inside the U's box make the faces small.
GRID = 0.05
arrs = [L] + [z[k] for k in keys]
for ax, c0, hw in ((R, uc, WOUT / 2 + 0.15), (U, vc, HOUT / 2 + 0.15)):
    for t in np.arange(-hw, hw + 1e-9, GRID):
        rel = V - o
        box = (rel @ N > -2.0) & (np.abs(rel @ R - uc) < WOUT / 2 + 0.2) & (np.abs(rel @ U - vc) < HOUT / 2 + 0.2)
        V, F, arrs, _ = cut_split(V, F, np.where(box, rel @ ax - c0 - t, np.nan), arrs)
L = arrs[0]; z.update(dict(zip(keys, arrs[1:])))
info["faces_after_grid"] = int(len(F))
rel = V - o
front = (rel @ N > -2.0) & (np.abs(rel @ R - uc) < 2.5) & (np.abs(rel @ U - vc) < 2.5)
s = np.where(front, field(V), np.nan)
arrs = [L] + [z[k] for k in keys]
V, F, arrs, ncut = cut_split(V, F, s, arrs)
L = arrs[0]; ex = dict(zip(keys, arrs[1:]))
c = V[F].mean(1); fn = (c - o) @ N
# label by the field the cut used: old vertices keep s, new vertices sit on the (linearised) zero level -> 0; after
# the cut every face is all <= 0 or all >= 0, so the sign of the mean is exact (the true field at the new vertices
# is not 0 on a curved level set, and averaging it painted spikes at the arm tops in the first try)
s2 = np.concatenate([np.nan_to_num(s, nan=9.0), np.zeros(len(V) - len(s))])
sf = s2[F].mean(1)
m = (sf < 0) & (fn > -2.0) & (ex["person"] == 1) & (L == job.SKIN)
L[m] = job.RED
if "protect" in ex:
    ex["protect"] = ex["protect"].copy(); ex["protect"][m] = True
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
info.update(faces_cut=int(ncut), red_faces=int(m.sum()), red_mm2=round(float(A[m].sum()), 3))
out = dict(z); out.update(v=V.astype(z["v"].dtype), f=F.astype(z["f"].dtype), l=L.astype(z["l"].dtype), **ex)
np.savez(sys.argv[2], **out)
print(json.dumps(info))
json.dump(info, open(H / "work" / "port" / "q3_bindi.json", "w"), indent=1)
