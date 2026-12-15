"""checks.py IN.npz OUT.npz: FACE2 geometry + label + pause checks (bride_clean -> bride_face2)."""
import sys, json
import numpy as np
sys.path.insert(0, r"C:/Users/tejas/Documents/figurines/scripts")
from group_orientation import turn
import pause_plan
from scipy import sparse
from scipy.sparse.csgraph import connected_components
A = np.load(sys.argv[1]); B = np.load(sys.argv[2]); R = {}
Vi, Fi, Li = A["v"], A["f"], A["l"]; Vo, Fo, Lo, par = B["v"], B["f"], B["l"], B["parent"]
def topo(V, F):
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    u, cnt = np.unique(e, axis=0, return_counts=True)
    G = sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(V), len(V)))
    used = np.zeros(len(V), bool); used[F.ravel()] = True
    n, comp = connected_components(G, directed=False)
    return dict(open_edges=int((cnt == 1).sum()), nonmanifold_edges=int((cnt > 2).sum()), bodies=int(len(np.unique(comp[used]))))
R["in"] = topo(Vi, Fi); R["out"] = topo(Vo, Fo)
n0 = len(Vi)
R["old_vertices_max_move_mm"] = float(np.abs(Vo[:n0] - Vi).max())
# every output vertex lies on its face's PARENT triangle (refine + conforming cuts only add points on the surface)
T = Vi[Fi[par]]
def pt_tri(p, a, b, c):
    ab, ac, ap_ = b - a, c - a, p - a
    n = np.cross(ab, ac); nn = np.linalg.norm(n, axis=1, keepdims=True); n = n / np.maximum(nn, 1e-30)
    dpl = np.abs((ap_ * n).sum(1))
    q = p - (ap_ * n).sum(1, keepdims=True) * n
    def bary(q):
        v0, v1, v2 = ab, ac, q - a
        d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
        den = d00 * d11 - d01 * d01; v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den
        return 1 - v - w, v, w
    u, v, w = bary(q)
    return dpl, np.minimum(np.minimum(u, v), w)
dmax = 0.0; outside = 0.0
for k in range(3):
    d, mb = pt_tri(Vo[Fo[:, k]], T[:, 0], T[:, 1], T[:, 2]); dmax = max(dmax, float(d.max())); outside = min(outside, float(mb.min()))
R["new_vertex_to_parent_triangle_plane_max_mm"] = dmax
R["min_barycentric_in_parent"] = outside
# labels
ar = np.linalg.norm(np.cross(Vo[Fo[:, 1]] - Vo[Fo[:, 0]], Vo[Fo[:, 2]] - Vo[Fo[:, 0]]), axis=1) / 2
ari = np.linalg.norm(np.cross(Vi[Fi[:, 1]] - Vi[Fi[:, 0]], Vi[Fi[:, 2]] - Vi[Fi[:, 0]]), axis=1) / 2
R["area_in_mm2"] = float(ari.sum()); R["area_out_mm2"] = float(ar.sum())
Lp = Li[par]; ch = Lp != Lo; c = Vo[Fo].mean(1)
zone = (c[:, 0] > -6.13) & (c[:, 0] < 43.16) & (c[:, 1] > -22.55) & (c[:, 1] < 6.70) & (c[:, 2] > 149.5) & (c[:, 2] < 198.9)
names = ["skin", "black", "white", "gold", "green", "red"]
R["changed_mm2_total"] = float(ar[ch].sum()); R["changed_mm2_outside_face_zone"] = float(ar[ch & ~zone].sum())
R["changed_bbox"] = [c[ch].min(0).round(2).tolist(), c[ch].max(0).round(2).tolist()] if ch.any() else None
pairs = {}
for a_ in range(6):
    for b_ in range(6):
        m = ch & (Lp == a_) & (Lo == b_)
        if m.any():
            pairs[f"{names[a_]}->{names[b_]}"] = round(float(ar[m].sum()), 2)
R["changed_by_pair_mm2"] = pairs
fc = np.array([15.83, -6.78, 174.22])
feat = np.where(c[:, 2] > 175.55, "upper", "eyes")
brow = ch & (c[:, 2] > 175.55) & (c[:, 2] < 179.8) & (np.abs(c[:, 0] - fc[0]) < 8) & (c[:, 1] < -2) & (np.isin(Lo, [0, 1]))
eyes = ch & (c[:, 2] <= 175.55) & (c[:, 2] > 172.5) & (np.abs(c[:, 0] - fc[0]) < 6.5)
rest = ch & ~brow & ~eyes
R["changed_mm2_by_feature"] = dict(brows_box=round(float(ar[brow].sum()), 2), eyes_box=round(float(ar[eyes].sum()), 2), hairline_and_rest=round(float(ar[rest].sum()), 2))
R["kept_labels_changed_mm2"] = round(float(ar[ch & (np.isin(Lp, [3, 4, 5]) | np.isin(Lo, [3, 4, 5]))].sum()), 4)
# pause plan at the print pose: turn +15 about Z, z from 0, tilt -15 about X (r10_bride_clean.sh / export_paint)
def pose(V):
    V = turn(V, 15); V = V.copy(); V[:, 2] -= V[:, 2].min(); return pause_plan.tilt(V, -15)
for tag, V, F, L in (("in", Vi, Fi, Li), ("out", Vo, Fo, Lo)):
    P = pose(V); z = P[:, 2][F]; lo, hi = z.min(1), z.max(1)
    rr = {}
    for k, n in enumerate(names):
        m = L == k
        if m.any():
            rr[n] = [round(float(lo[m].min()), 2), round(float(hi[m].max()), 2)]
    rr["ok_white_above_171.43"] = rr["white"][0] >= 171.43
    rr["ok_gold_below_171.43"] = rr["gold"][1] <= 171.43
    rr["ok_black_above_153.50"] = rr["black"][0] >= 153.50
    R[f"pose_z_ranges_{tag}"] = rr
print(json.dumps(R, indent=1))
