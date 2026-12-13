"""krishna color_r1 s7b: tilak re-cut on the final mesh (s4's U had a sawtooth right arm where its top ran under the
hair curls).  Same art numbers as s4 (bottom 0.26 D above the eye midpoint, outer width 0.354 D, stroke 0.10 D), arms
end BELOW the hair at 0.50 D above the bottom with round caps.  Old tilak faces (protected gold in the forehead box)
-> skin, then a conforming cut (face_trace.cut_split, tmin 0.06) along the analytic SDF and faces labelled by the MEAN
of their vertex SDF (b1_fix rule).  in/out: work/krishna_r1.npz (in place; copy kept as krishna_r1_pre7b.npz)"""
import sys, json, shutil
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, job
from face_trace import cut_split
src = job.W / "krishna_r1.npz"
if not (job.W / "krishna_r1_pre7b.npz").exists():
    shutil.copy(src, job.W / "krishna_r1_pre7b.npz")
z = dict(np.load(job.W / "krishna_r1_pre7b.npz"))
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
P = z["protect"].astype(bool); PAR = z["parent"].astype(np.int64)
h = job.head(); o, eu, ev, en = h["origin"], h["right"], h["up"], h["normal"]
mi = json.load(open(job.JOBD / "intake/measure.json"))["heads"]["person1"]; sc = job.s0()["scale"]
Dm = h["interocular_mm"]
eyemid = 0.5 * (np.array(mi["eye_l"]["iris_uv"]) + np.array(mi["eye_r"]["iris_uv"])) * sc
T_ST = 0.10 * Dm; T_W = 0.354 * Dm; rc = (T_W - T_ST) / 2
cb = eyemid + np.array([0.0, 0.26 * Dm + T_ST / 2 + rc])
ARM = 0.50 * Dm - rc - T_ST / 2                     # arm length above the arc centre
OLD_TOP = cb[1] + 0.75 * Dm


def sdf(a, b):
    qa, qb = a - cb[0], b - cb[1]
    d_arc = np.where(qb <= 0, np.abs(np.hypot(qa, qb) - rc), np.inf)
    d_arm = np.where((qb > 0) & (qb <= ARM), np.abs(np.abs(qa) - rc), np.inf)
    d_cap = np.where(qb > ARM, np.hypot(np.abs(qa) - rc, qb - ARM), np.inf)
    return np.minimum(np.minimum(d_arc, d_arm), d_cap) - T_ST / 2


def abh(X):
    q = X - o
    return q @ eu, q @ ev, q @ en


c = V[F].mean(1); a, b, w = abh(c)
box = (np.abs(a - cb[0]) < rc + 2.5) & (b > cb[1] - rc - 2) & (b < OLD_TOP + 1) & (w > -6)
# old tilak = every gold piece in the box that is not the crown (first try used the protect flag: csmooth sub-faces
# had lost it, the old arm tops stayed gold above the new caps)
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
_g = L == job.GOLD; _fa, _fb, _ = __import__("meshops").face_adjacency(F, len(V)); _s = _g[_fa] & _g[_fb]
_nc, _cp = connected_components(coo_matrix((np.ones(_s.sum()), (_fa[_s], _fb[_s])), shape=(len(F), len(F))), directed=False)
_ca = np.bincount(_cp, weights=job.areas(V, F) * _g, minlength=_nc)
old = box & _g & (_ca[_cp] < 60)
L[old] = job.SKIN; P[old] = False
# forehead triangles are up to ~1.5 mm after the QEC simplify (wider than the 1.38 mm stroke: a face with all three
# vertices outside the stroke cannot be cut, first try left a gap in the left arm) -> refine the tilak window
# 2 levels first (scripts/decal_refine.refine, as seated_sweatshirt_mala/color_r1b/b1_fix.py)
import decal_refine
nf0 = len(F)
for _ in range(2):
    c = V[F].mean(1); a, b, w = abh(c)
    sel = (np.abs(a - cb[0]) < rc + 2.0) & (b > cb[1] - rc - 2) & (b < cb[1] + ARM + 2) & (w > -6)
    idx = np.arange(len(F))
    V, F, _, idx = decal_refine.refine(V, F, idx, idx, sel)
    L, P, PAR = L[idx], P[idx], PAR[idx]
nref = [nf0, len(F)]
aV, bV, wV = abh(V)
vm = (np.abs(aV - cb[0]) < rc + 2) & (bV > cb[1] - rc - 2) & (bV < cb[1] + ARM + 2) & (wV > -6)
sv = np.full(len(V), np.nan); sv[vm] = sdf(aV[vm], bV[vm])
V, F, arrs, ncut = cut_split(V, F, sv, [L, P, PAR], tmin=0.06)
L, P, PAR = arrs
aV, bV, wV = abh(V); sV = sdf(aV, bV)
c = V[F].mean(1); a, b, w = abh(c)
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
inside = (sV[F].mean(1) < 0) & (w > -6) & (fn @ en > 0.2) & (L == job.SKIN) & (np.abs(a - cb[0]) < rc + 2)
L[inside] = job.GOLD; P[inside] = True
A = job.areas(V, F)
rep = {"old_tilak_mm2": round(float(job.areas(z["v"].astype(float), z["f"].astype(np.int64))[old].sum()), 2), "new_tilak_mm2": round(float(A[inside].sum()), 2),
       "cut_faces": int(ncut), "refine_faces": nref, "faces": int(len(F)), "arm_top_b": round(float(cb[1] + ARM + T_ST / 2), 2)}
np.savez(src, v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), parent=PAR.astype(np.int32), protect=P)
json.dump(rep, open(job.W / "s7b.json", "w"), indent=1); print(rep)
