"""r1i i2: colour the CLAY moustache tips that hang down beside both mouth corners black (owner 2026-12-10, art circled:
"Art has until here so make the same there is already clay correctly"). The front grid (g1) cannot see their steep
outer sides. 3D: skin faces near each mouth corner that are RAISED above the 1.5 mm neighbourhood mean (the clay tip)
and connected to the moustache black -> black; face-ring closing/opening for a clean edge (faces ~0.03 mm here).
usage: i2_tips.py in.npz out.npz   env HTH (mm, 0.10) RAD (3.0) INW (mm inside the corner, 0.2) BLO (mm below, 2.5)"""
import sys, json, os
from pathlib import Path
HE = Path(__file__).resolve().parent
sys.path.insert(0, str(HE.parent / "color_r1"))
import numpy as np, job  # noqa
sys.path.insert(0, str(job.H / "tools"))
import meshops  # noqa
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
src, dst = sys.argv[1], sys.argv[2]
HTH = float(os.environ.get("HTH", "0.10")); RAD = float(os.environ.get("RAD", "3.0"))
INW = float(os.environ.get("INW", "0.2")); BLO = float(os.environ.get("BLO", "2.5")); RINGS = int(os.environ.get("RINGS", "3"))
z = dict(np.load(src)); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); K = z["kind"].astype(np.int64).copy()
h = job.head(); o, eu, ev, en = h["origin"], h["right"], h["up"], h["normal"]
SC = job.s0()["scale"]; mi = json.load(open(job.JOBD / "intake/measure.json"))["heads"]["person1"]
mL = np.array(mi["mouth"]["left_uv"]) * SC; mR = np.array(mi["mouth"]["right_uv"]) * SC
C = V[F].mean(1); q = C - o; a, b = q @ eu, q @ ev
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
fa, fb, _ = meshops.face_adjacency(F, len(V))
must = (L == 1) & (K == 3)
out = {}; grow_all = np.zeros(len(F), bool); regall = np.zeros(len(F), bool); hfall = np.full(len(F), -1.0)
for nm, cn, sg in [t for t in (("img_left", mL, -1), ("img_right", mR, 1)) if t[0] in os.environ.get("SIDES", "img_left,img_right")]:
    reg = (np.hypot(a - cn[0], b - cn[1]) < RAD) & (sg * (a - cn[0]) > -INW) & (b > cn[1] - BLO)
    regall |= reg
    big = np.hypot(a - cn[0], b - cn[1]) < RAD + 2.0
    vi = np.unique(F[reg]); allv = np.unique(F[big]); T = cKDTree(V[allv])
    fn = np.cross(V[F[big, 1]] - V[F[big, 0]], V[F[big, 2]] - V[F[big, 0]])
    vn = np.zeros_like(V); np.add.at(vn, F[big].ravel(), np.repeat(fn, 3, 0)); vn = vn[vi]; vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
    nb = T.query_ball_point(V[vi], 1.5); mean = np.array([V[allv[n]].mean(0) for n in nb])
    hv = np.zeros(len(V)); hv[vi] = ((V[vi] - mean) * vn).sum(1); hf = hv[F].mean(1)
    hfall[reg] = hf[reg]
    cand = reg & (L == 0) & (hf > HTH) & ~((sg * (a - cn[0]) < 0) & (b < cn[1] + float(os.environ.get('UPB', '-99'))))   # UPB: inward of the corner keep only above corner height + UPB (no lip)
    sel = cand | (reg & must); ee = sel[fa] & sel[fb]
    _, lab = connected_components(coo_matrix((np.ones(ee.sum()), (fa[ee], fb[ee])), shape=(len(F), len(F))), directed=False)
    grow = cand & np.isin(lab, np.unique(lab[reg & must]))
    grow_all |= grow
    out[nm + "_must_in_reg_mm2"] = round(float(A[reg & must].sum()), 3)
    out[nm] = {"cand_mm2": round(float(A[cand].sum()), 3), "grow_mm2": round(float(A[grow].sum()), 3),
               "h_p50_p95": [round(float(np.percentile(hf[reg], p)), 3) for p in (50, 95)]}
# face-ring closing then opening inside the regions (black = moustache black | grow)
blk = must | grow_all
def dil(m):
    m2 = m.copy(); m2[fa[m[fb]]] = True; m2[fb[m[fa]]] = True; return m2
def ero(m):
    return ~dil(~m)
cl = blk.copy()
for _ in range(RINGS): cl = dil(cl)
for _ in range(RINGS): cl = ero(cl)
op = cl.copy()
for _ in range(RINGS): op = ero(op)
for _ in range(RINGS): op = dil(op)
new = regall & op & (L == 0) & (hfall > float(os.environ.get('CLH', '-9')))   # CLH: closing adds only raised faces
rem = regall & ~op & must
L[new] = 1; K[new] = 3; L[rem] = 0; K[rem] = 0
out["final"] = {"to_black_mm2": round(float(A[new].sum()), 3), "to_skin_mm2": round(float(A[rem].sum()), 3)}
z["l"] = L.astype(z["l"].dtype); z["kind"] = K.astype(z["kind"].dtype)
np.savez_compressed(dst, **z); print(json.dumps(out))
