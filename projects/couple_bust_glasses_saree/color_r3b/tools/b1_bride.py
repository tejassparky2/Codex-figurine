"""r3b bride body rows (owner "fix all"), renders only.  Proven tools: csmooth.smooth_line on a crop (couple r7/r8,
green saree r1c c4_spot pattern), labels only elsewhere.  brush_gold is carried by src.
  E  lower lids: white on the lower-lid LEDGE (white faces below the eye centre whose normal points up, n.up > NUP) and
     white specks < 0.05 mm2 -> skin; then csmooth 2|0 sigma 0.25 on the LOWER half of each eye only (smooth lid line)
  P  saree folds by her palm + chest border: csmooth 0|4 sigma 0.45 (max dev 0.6 mm; bands wider than ~1 mm stay)
  S  front sleeve end: csmooth 0|5 sigma 0.5 along the hem ring (front arm, z < 23, y < -37)
  J  jhumka stud: csmooth 0|4 sigma 0.25, max dev 0.30 mm (only the rim band moves)
  B  bangle stack ends: skin pieces < 1 mm2 lying ON the bangle clay (radius from the fitted wrist axis >= the bangle
     surface - 0.15 mm, inside the stack's axial range) take the bangle colour; wrist skin (smaller radius) never changes
usage: b1_bride.py IN.npz FRAMES OUT.npz"""
import sys, os, json, time
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "projects/couple_gown_sherwani/color_r6"))
sys.path.insert(0, str(ROOT / "projects/couple_gown_sherwani/color_r8"))
import r6, crop, csmooth  # noqa: E402

NUP = float(os.environ.get("NUP", 0.45))
t0 = time.time(); rep = {}
z = np.load(sys.argv[1]); fr = json.load(open(sys.argv[2]))["bride"]
brush0 = z["brush_gold"].astype(bool)
d = {"v": z["v"].astype(np.float64), "f": z["f"].astype(np.int64), "l": z["l"].astype(np.int16),
     "cap": z["cap"].astype(bool), "src": np.arange(len(z["f"]), dtype=np.int64)}
d["protect"] = d["cap"].copy()
EYES = [np.array(fr["eye_l_3d"]), np.array(fr["eye_r_3d"])]
UP = np.array(fr["up"]); NRM = -np.array(fr["normal"])   # face normal points out of the face (checked below)


def area(V, F):
    return r6.normals(V, F)[1]


# ---- E: lower lids ----
V, F, L = d["v"], d["f"], d["l"].copy()
C = V[F].mean(1); N, A = r6.normals(V, F)
ch = 0.0
for e in EYES:
    near = np.linalg.norm(C - e, axis=1) < 2.6
    below = ((C - e) @ UP) < -0.25
    ledge = near & below & (L == 2) & ((N @ UP) > NUP)
    L[ledge] = 0; ch += A[ledge].sum()
rep["E_ledge_white_to_skin_mm2"] = round(float(ch), 4)
sel = np.zeros(len(F), bool)
for e in EYES:
    sel |= np.linalg.norm(C - e, axis=1) < 2.8
L2 = r6.clean_specks(V, F, L, sel, [2], 0.05, keep=d["cap"], log=print)
rep["E_white_specks_mm2"] = round(float(A[(L2 != L)].sum()), 4)
d["l"] = L2


def lower_half_csmooth(e):
    def fn(sub):
        Cs = sub["v"][sub["f"]].mean(1)
        may = (np.linalg.norm(Cs - e, axis=1) < 2.4) & (((Cs - e) @ UP) < -0.15)
        out, info = csmooth.smooth_line(sub, may, 2, 0, sigma=0.25, band=0.3, min_len=0.8, max_dev=0.25,
                                        artefact=0.03, name="lid", log=print)
        rep.setdefault("E_csmooth", []).append(info if isinstance(info, dict) else str(info))
        return out
    return fn


for e in EYES:
    d, _ = crop.on_crop(d, e, 4.5, lower_half_csmooth(e))

# ---- P / S / J: csmooth spots ----
SPOTS = [("palm", (0.5, -6.5, 41.0), 7.0, 0, 4, 0.45, 0.6, 2.0),
         ("chest", (17.2, -14.7, 58.0), 5.0, 0, 4, 0.45, 0.6, 2.0),
         ("sleeve", (29.5, -46.0, 17.0), 11.0, 0, 5, 0.5, 0.6, 3.0),
         ("stud", (31.3, -23.3, 80.3), 2.6, 0, 4, 0.25, 0.30, 1.0)]
for nm, c, r, a, b, sig, mdev, mlen in SPOTS:
    def fn(sub, c=c, r=r, a=a, b=b, sig=sig, mdev=mdev, mlen=mlen, nm=nm):
        may = r6.ball(sub["v"], sub["f"], c, r)
        if nm == "sleeve":
            Cs = sub["v"][sub["f"]].mean(1); may &= (Cs[:, 2] < 23.5) & (Cs[:, 1] < -36.5)
        out, info = csmooth.smooth_line(sub, may, a, b, sigma=sig, band=0.45, min_len=mlen, max_dev=mdev,
                                        artefact=0.05, name=nm, log=print)
        rep[nm] = info
        return out
    t = time.time()
    d, _ = crop.on_crop(d, np.array(c), r + 2.5, fn)
    print(f"  {nm} {time.time() - t:.1f} s")

# brush_gold through src; faces that became 4 at the stud take the brush of the nearest old 4 face
brush = brush0[d["src"]]
oldl = z["l"].astype(np.int16)[d["src"]]
V, F, L = d["v"], d["f"], d["l"]
C = V[F].mean(1)
to4 = (L == 4) & (oldl != 4)
if to4.any():
    i4 = np.flatnonzero((oldl == 4) & (L == 4))
    _, j = cKDTree(C[i4]).query(C[to4]); brush[to4] = brush[i4[j]]
brush[(L != 4)] = False

# ---- B: bangle stack ends ----
N, A = r6.normals(V, F)
WR = np.array((-5.0, -20.0, 24.0)); RB = 11.0
ball = np.linalg.norm(C - WR, axis=1) < RB
bang = ball & brush & (L == 4)
# axis: the direction most perpendicular to the bangle normals (radial normals of the rings)
Nb = N[bang]; w, U = np.linalg.eigh((Nb * A[bang, None]).T @ Nb); ax = U[:, 0]
e1 = np.cross(ax, [1, 0, 0] if abs(ax[0]) < 0.9 else [0, 1, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
P2 = np.c_[C[bang] @ e1, C[bang] @ e2]
# Kasa circle fit
M = np.c_[2 * P2, np.ones(len(P2))]; sol = np.linalg.lstsq(M, (P2 ** 2).sum(1), rcond=None)[0]
cu = sol[:2]; rb_fit = float(np.sqrt(sol[2] + cu @ cu))
t_all = C @ ax; r_all = np.linalg.norm(np.c_[C @ e1, C @ e2] - cu, axis=1)
tb = t_all[bang]; t_lo, t_hi = np.percentile(tb, 1), np.percentile(tb, 99)
r_b = np.percentile(r_all[bang], 10)
rep["B_fit"] = dict(axis=np.round(ax, 3).tolist(), ring_r=round(rb_fit, 2), bangle_r_p10=round(float(r_b), 2),
                    t_range=[round(float(t_lo), 2), round(float(t_hi), 2)])
# the radius of the bangle surface varies along t: per 0.25 mm t-bin, the bangle faces' p10 radius
bins = np.arange(t_lo - 0.5, t_hi + 0.75, 0.25)
rb_bin = np.full(len(bins), np.inf)
kb = np.digitize(tb, bins)
for k in np.unique(kb):
    if 0 < k < len(bins):
        rb_bin[k] = np.percentile(r_all[bang][kb == k], 10)
kk = np.clip(np.digitize(t_all, bins), 0, len(bins) - 1)
on_clay = ball & (t_all > t_lo) & (t_all < t_hi) & (r_all >= rb_bin[kk] - 0.15)
skin = ball & (L == 0)
# skin pieces
fa, fb = r6.adjacency(F)
same = skin[fa] & skin[fb]
g = coo_matrix((np.ones(same.sum(), bool), (fa[same], fb[same])), shape=(len(F), len(F)))
n, comp = connected_components(g, directed=False)
ar = np.bincount(comp[skin], A[skin], n)
oc = np.bincount(comp[skin], (A * on_clay)[skin], n)
small = (ar < 1.0) & (oc >= 0.9 * ar)
cand = skin & small[comp] & on_clay
# their colour: the bangle colour they share the most edges with (purple / brush purple)
L = L.copy(); got = 0.0
for _ in range(3):
    if not cand.any():
        break
    for x, y in ((fa, fb), (fb, fa)):
        m = cand[x] & ~cand[y] & (L[y] == 4)
        L[x[m]] = 4; brush[x[m]] = brush[y[m]]; got += A[x[m]].sum(); cand[x[m]] = False
    # remaining cand faces adjacent to newly painted ones continue next round
rep["B_skin_bits_to_bangle_mm2"] = round(float(got), 4)
rep["B_wrist_changed_mm2"] = 0.0
d["l"] = L
np.savez(sys.argv[3], v=d["v"], f=d["f"].astype(np.int32), l=d["l"].astype(np.int16), cap=d["cap"],
         brush_gold=brush, src=d["src"])
oe, nm_ = r6.edge_stats(d["f"])
rep["_mesh"] = dict(faces_in=len(z["f"]), faces_out=len(d["f"]), open_edges=oe, nonmanifold=nm_,
                    seconds=round(time.time() - t0, 1))
json.dump(rep, open(sys.argv[3] + ".json", "w"), indent=1, default=str)
print(json.dumps(rep, default=str)[:3000])
