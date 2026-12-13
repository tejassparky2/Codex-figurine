"""r1n 2 (O4 + clay_check flatrelief on the collar / kurta around the mala): gold on FLAT clay -> white.
Spots = clay_check findings (kind flatrelief, check/cc_groom_start, mapped to the working frame: check/n2_spots.json),
kept when they lie in the collar / mala zone (x -24..2, z 140..174) and > 1.0 mm from green (the stole and its
designed flat gold border are left alone).  Per spot: gold faces within r = sqrt(size/pi) + 0.4 mm whose bead relief
(relief.py, 400 its, as m2_mala) < RT -> white; then specks, then csmooth (sigma 0.35) on gold|white near the spots.
usage: n2_flatgold.py IN OUT"""
import sys, os, json
import numpy as np
from scipy.spatial import cKDTree
import m_common as mc
import m_cut as mk
RT = float(os.environ.get("RT", 0.04))
tin, tout = sys.argv[1:3]
z, m = mc.load_m("groom", tin); V, F, L = z["V"], z["f"], z["l"].copy(); C = V[F].mean(1)
spots = json.load(open(mc.CHK / "n2_spots.json"))
dg = mk.face_dist(C, C[L == mc.GREEN], 1.01)
zone = (C[:, 2] > 112) & (C[:, 2] < 178) & np.isin(L, [mc.WHITE, mc.GOLD, mc.GREEN]) & ~m["frame"]
r = mc.RL.relief(V, F, zone, iters=400, lam=0.5); rf = np.nan_to_num(np.nanmean(r[F], 1), nan=1.0)
_, ar = mc.r6.normals(V, F)
tr = cKDTree(C); used = []; moved = np.zeros(len(F), bool)
# gold components (shared-edge adjacency) in the collar / mala zone: a spot moves a WHOLE small flat component only
# (try 1 moved faces inside the bead strands and opened white holes in them)
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
AMAX = float(os.environ.get("AMAX", 4.0)); RM = float(os.environ.get("RM", 0.06))
gz = np.flatnonzero((L == mc.GOLD) & (C[:, 2] > 135) & (C[:, 2] < 178) & (C[:, 0] > -26) & (C[:, 0] < 4))
pos = np.full(len(F), -1); pos[gz] = np.arange(len(gz))
e = np.sort(np.concatenate([F[gz][:, [0, 1]], F[gz][:, [1, 2]], F[gz][:, [2, 0]]]), 1)
fi = np.tile(np.arange(len(gz)), 3); key = e[:, 0].astype(np.int64) * (int(F.max()) + 1) + e[:, 1]
o = np.argsort(key); ks = key[o]; same = ks[1:] == ks[:-1]
ncomp, comp = connected_components(coo_matrix((np.ones(same.sum()), (fi[o][:-1][same], fi[o][1:][same])), shape=(len(gz),) * 2), directed=False)
carea = np.bincount(comp, ar[gz], ncomp); crel = np.bincount(comp, ar[gz] * rf[gz], ncomp) / np.maximum(carea, 1e-9)
for size, P, nv in spots:
    P = np.array(P)
    if not (-24 < P[0] < 2 and 140 < P[2] < 174):
        continue
    rad = np.sqrt(size / np.pi) + 0.4
    idx = np.array(tr.query_ball_point(P, rad), int)
    if len(idx) == 0:
        continue
    g = idx[(L[idx] == mc.GOLD) & (pos[idx] >= 0) & ~(dg[idx] <= 1.0) & ~m["protect"][idx]]
    cs = np.unique(comp[pos[g]]) if len(g) else []
    s = np.zeros(0, int)
    for c in cs:
        if carea[c] < AMAX and crel[c] < RM:
            s = np.r_[s, gz[comp == c]]
    moved[s] = True; used.append(dict(at=P.tolist(), size=size, moved_mm2=round(float(ar[s].sum()), 3)))
L[moved] = mc.WHITE
near = np.zeros(len(F), bool)
for u in used:
    near[np.array(tr.query_ball_point(np.array(u["at"]), 2.5), int)] = True
L2 = mc.r6.clean_specks(V, F, L, near & np.isin(L, [mc.GOLD, mc.WHITE]), [mc.GOLD, mc.WHITE], 0.05, keep=z["cap"], log=lambda *x: None)
info = dict(RT=RT, spots_used=len(used), to_white_mm2=round(float(ar[moved].sum()), 3), specks_mm2=round(float(ar[L2 != L].sum()), 3), spots=used)
z["l"] = L2
d = dict(v=V, f=F, l=L2, cap=z["cap"], src=(m["eye"] * 1 + m["frame"] * 2 + m["protect"] * 4).astype(np.int32), protect=m["protect"] | m["eye"] | m["frame"])
logs = []
d2, inf = mc.csmooth.smooth_line(d, near, mc.GOLD, mc.WHITE, sigma=0.35, band=0.4, min_len=1.0, speck=0.05, artefact=0.05, name="collar gold|white", log=lambda *x: logs.append(" ".join(map(str, x))))
z2 = dict(z); z2.update(V=d2["v"], f=d2["f"], l=d2["l"], cap=d2["cap"], v=np.zeros_like(d2["v"]))
sr = d2["src"]; m2 = dict(eye=(sr & 1) > 0, frame=(sr & 2) > 0, protect=(sr & 4) > 0)
op, nm = mk.topo_check(z2["f"]); info.update(csmooth={k: v for k, v in inf.items() if k != "chains"}, open=op, nonman=nm)
mc.save_m("groom", tout, z2, m2)
print("\n".join(logs[-2:])); print(json.dumps({k: v for k, v in info.items() if k != "spots"})); json.dump(info, open(mc.CHK / f"n2_{tout}.json", "w"), indent=1)
