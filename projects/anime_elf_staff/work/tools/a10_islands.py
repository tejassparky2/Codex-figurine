"""A10 step 2: skin or white islands < 0.5 mm2 completely enclosed by black in the eye windows (rr < 8.5 mm from the
iris centre, iris disc excluded) -> black (pockets on faces the face-frame view does not see).  IN/OUT npz in place."""
import sys, json, os
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
SK, BK, WH = 0, 1, 2
IN, OUT = sys.argv[1], sys.argv[2]
z = dict(np.load(IN)); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]
cF = V[F].mean(1); rel = cF - o; A_, B_, H_ = rel @ eu, rel @ ev, rel @ en
win = np.zeros(len(F), bool); irs = np.zeros(len(F), bool)
for nm, e in EJ.items():
    r = np.hypot(A_ - e["iris_c_ab"][0], B_ - e["iris_c_ab"][1]); win |= (r < 8.5) & (H_ > -6); irs |= r < e["iris_r"] + 0.1
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
Ed = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; fi = np.tile(np.arange(len(F)), 3); Ed.sort(1)
key = Ed[:, 0] * len(V) + Ed[:, 1]; oo = np.argsort(key, kind="stable"); k_ = key[oo]; f_ = fi[oo]; sm = k_[1:] == k_[:-1]
a_, b_ = f_[:-1][sm], f_[1:][sm]
out = {}
for lab in (SK, WH):
    m = win & ~irs & (lb == lab); ok = m[a_] & m[b_]
    cl = connected_components(coo_matrix((np.ones(ok.sum()), (a_[ok], b_[ok])), shape=(len(F), len(F))), directed=False)[1]
    car = np.bincount(cl[m], ar[m], minlength=cl.max() + 1)
    bad = np.zeros(cl.max() + 1, bool)                        # touches anything that is not black (or leaves the window)
    for x, y in ((a_, b_), (b_, a_)):
        q = m[x] & ~m[y] & ((lb[y] != BK) | ~win[y] | irs[y]); bad[cl[x[q]]] = True
    isl = m & (car[cl] < 0.5) & ~bad[cl]
    out[("skin" if lab == SK else "white") + "_islands_to_black_mm2"] = round(float(ar[isl].sum()), 4); lb[isl] = BK
z["l"] = lb.astype(np.int16); np.savez(OUT, **z); print(out)
info = json.load(open("a10_eyes.json")); info["islands"] = out; json.dump(info, open("a10_eyes.json", "w"), indent=1)
