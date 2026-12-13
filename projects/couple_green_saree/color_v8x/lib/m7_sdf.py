"""m7: each colour as a signed geodesic distance field (potpourri3d heat method, intrinsic mollification + intrinsic
Delaunay = use_robust), geodesic opening then closing r (0.22 mm), labels = argmax of the cleaned fields, islands
< 0.5 mm2 -> neighbour with the longest shared border, thin bands (sclera > iris > lash = the eye zone, 2.4 mm round
each iris) composited AFTER the morphology from the input, fixed faces (gold/green/red, glasses) untouched; then ONE
conforming cut along the black|skin zero isoline (phi_black - phi_skin = 0) in a 0.3 mm band.
The head crop (86-108 k vertices) is used directly as the 'proxy' (it is smaller than Gemini's 350 k).
usage: m7_sdf.py WHO [--inp npz] [--r 0.22] [--out npz]"""
import sys, json, time, argparse
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

ap = argparse.ArgumentParser()
ap.add_argument("who"); ap.add_argument("--inp"); ap.add_argument("--r", type=float, default=0.22)
ap.add_argument("--heat", action="store_true", help="potpourri3d heat method instead of edge Dijkstra")
ap.add_argument("--out"); ap.add_argument("--lash", type=float, default=0.0, help="rebuild the lash as a +w band (0 = keep)")
a = ap.parse_args()
who = a.who; r = a.r; HEAT = a.heat
t0 = time.time()
d = C.load(a.inp or C.X / f"base/{who}.npz")
V, F, L = d["v"], d["f"], d["l"].astype(np.int64)
nv = len(V)
fx = C.fixed_mask(d, who)
ez = C.eye_zone(d, who, 2.4)
import potpourri3d as pp
t1 = time.time()
S = pp.MeshHeatMethodDistanceSolver(V, F, t_coef=1.0, use_robust=True)
t_fac = time.time() - t1


from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
_e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]
ncomp, vcomp = connected_components(coo_matrix((np.ones(len(_e)), (_e[:, 0], _e[:, 1])), shape=(nv, nv)), directed=False)


def dist_from(vmask):
    """heat-method distance; vertices on components that hold no source = 1e3 (the heat method returns noise there)."""
    src = np.flatnonzero(vmask)
    if len(src) == 0:
        return np.full(nv, 1e3)
    if HEAT:
        D = S.compute_distance_multisource(src)
        has = np.zeros(ncomp, bool); has[vcomp[src]] = True
        D[~has[vcomp]] = 1e3
        return D
    return C.gdist(V, F, vmask, limit=3.0)


def vset(fm):
    return C.region_vertices(F, nv, fm)


def faces_from_v(vm):
    return vm[F].sum(1) >= 2


K = [C.SKIN, C.BLACK, C.WHITE]
macro = ~fx & ~ez
cleaned = {}
stats = {}
for k in K:
    R = (L == k) & macro
    if not R.any():
        continue
    inside = vset(R) & ~vset(~R & macro)            # strictly-inside vertices (fixed / eye faces count as outside)
    Dout = dist_from(inside)                          # distance to region
    Din = dist_from(vset(~R) & ~inside)               # distance to complement
    phi = np.where(inside, Din, -Dout)
    # opening: erode (phi > r) then dilate by r
    E = phi > r
    O = dist_from(E) <= r if E.any() else np.zeros(nv, bool)
    # closing: dilate by r then erode by r
    Dl = dist_from(O) <= r
    Cl = ~(dist_from(~Dl) <= r)
    cleaned[k] = Cl
    stats[k] = dict(before_v=int(vset(R).sum()), after_v=int(Cl.sum()))
# signed fields of the cleaned regions
phis = {}
for k, M in cleaned.items():
    phis[k] = np.where(M, dist_from(~M), -dist_from(M))
ks = list(phis)
Phi = np.stack([phis[k] for k in ks], 1)
Pf = Phi[F].mean(1)
L2 = L.copy()
lab = np.array(ks)[Pf.argmax(1)]
L2[macro] = lab[macro]
d1 = dict(d); d1["l"] = L2.astype(np.uint8)
d1, npr = C.prune_islands(d1, labels=(C.SKIN, C.BLACK, C.WHITE), max_mm2=0.5, keep=fx | ez)
# one cut along phi_black - phi_skin = 0, only where the two best fields are black/skin, band 0.3 mm
if C.BLACK in phis and C.SKIN in phis:
    s = phis[C.BLACK] - phis[C.SKIN]
    top2 = np.argsort(-Phi, 1)[:, :2]
    pair = np.sort(np.array(ks)[top2], 1)
    okv = (pair[:, 0] == C.SKIN) & (pair[:, 1] == C.BLACK) & (np.abs(s) < 0.6)
    may = macro & np.isin(d1["l"], [C.SKIN, C.BLACK])
    okv &= vset(may)
    # the cut field must agree with the cleaned labels: faces of may whose vertices all have s defined
    sfield = np.where(okv, s, np.nan)
    d2, ncut = C.split_by_field(d1, sfield, C.BLACK, C.SKIN, may)
else:
    d2, ncut = d1, 0
if a.lash > 0:
    d2, li = C.lash_band(d2, who, a.lash)
ar0 = C.face_areas(V, F)
ch = d1["l"] != L
info = dict(r=r, factor_s=round(t_fac, 1), stats=stats, pruned_faces=npr, cut_faces=ncut,
            changed_before_cut_mm2=round(float(ar0[ch].sum()), 3), faces=len(d2["f"]),
            runtime_s=round(time.time() - t0, 1))
out = Path(a.out) if a.out else C.X / f"m7_sdf/{who}.npz"
C.save(out, d2)
json.dump(info, open(out.with_suffix(".json"), "w"), indent=1)
print(who, info)
