"""r1d G4 (used): bride bangles by the SCULPTED rings (BRIEF item 5).
Measured (g4_bangles.py axis search + work/g4_sect.png per-sector r(t) cross-sections): each wrist stack is FIVE
bands, raised (thick) / recessed (thin) / raised / recessed / raised = gold / green / gold / green / gold exactly as the
art; band edges are vertical walls (steps).  So:
 1 axis + axis point from g4_bangles.py (work/bride_g4x.npz.json); step planes t_k refined on the median profile;
 2 stack region = gold/green faces of the ball inside the stack radius band (+ skin between the outer steps: no skin
   between the rings), connected to the stack;
 3 plane cut at each step, shifted DELTA mm to the recessed side (the wall belongs to the raised gold bangle); faces
   of each band take its colour (inner / hidden faces included); the end bands (beyond the first / last step) gold;
 4 crease snap (family r14 snap.py, R SNAP_R) of gold vs green onto the concave foot of each wall (the planes are
   within ~0.2 mm of the walls; the snap puts the edge in the corner), then gold vs skin at the stack ends.
usage: g4_rings.py in.npz in_prot.npy fit.json out.npz"""
import sys, os, json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1d  # noqa
from face_trace import cut_split  # noqa
sys.path.insert(0, str(r1d.ROOT / "projects/family_70th_birthday/color_r14"))
import snap as SNAP  # noqa

WRISTS = {"right": [15.0, -31.0, 114.0], "left": [-1.0, -25.5, 112.5]}
STEPS = {"right": [57.624, 59.464, 60.964, 62.884], "left": [33.141, 34.821, 36.621, 38.241]}
R_BALL = float(os.environ.get("R_BALL_", 8.0))
DELTA = float(os.environ.get("DELTA", 0.05)); SNAP_R = float(os.environ.get("SNAP_R", 0.35))
END_W = float(os.environ.get("END_W", 1.9)); R_HI = float(os.environ.get("R_HI", 1.3)); R_LO = float(os.environ.get("R_LO", 1.3))
GOLD, GREEN, SKIN = 3, 4, 0
z = dict(np.load(sys.argv[1]))
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
cap = z["cap"].astype(bool); src = z["src"].astype(np.int64); prot = np.load(sys.argv[2]).astype(bool)
fit = json.load(open(sys.argv[3]))
L_in = L.copy()
info = {}


def area(V, F):
    return 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)


def comps(F, mask, nv):
    idx = np.flatnonzero(mask); sub = F[idx]
    e = np.sort(np.stack([sub[:, [0, 1]], sub[:, [1, 2]], sub[:, [2, 0]]], 1).reshape(-1, 2), 1)
    fid = np.repeat(np.arange(len(idx)), 3); key = e[:, 0] * (nv + 1) + e[:, 1]; o = np.argsort(key); ks = key[o]
    same = ks[1:] == ks[:-1]
    n, lab = connected_components(coo_matrix((np.ones(same.sum()), (fid[o][:-1][same], fid[o][1:][same])),
                                             shape=(len(idx), len(idx))), directed=False)
    return idx, lab


for name, ctr in WRISTS.items():
    ctr = np.asarray(ctr, float)
    a = np.array(fit[name]["axis"]); e1 = np.cross(a, [1, 0, 0] if abs(a[0]) < 0.9 else [0, 1, 0]); e1 /= np.linalg.norm(e1)
    e2 = np.cross(a, e1); cp = np.array(fit[name]["axis_point_perp"]); cu = np.array([cp @ e1, cp @ e2])
    rg = fit[name]["groove_r"]; st = np.array(STEPS[name])

    def tr(P):
        uu = np.c_[P @ e1, P @ e2] - cu
        return P @ a, np.linalg.norm(uu, axis=1)
    C = V[F].mean(1)
    tC, rC = tr(C)
    ball = np.linalg.norm(C - ctr, axis=1) < R_BALL
    lo, hi = st[0] - END_W, st[-1] + END_W
    inr = (rC > rg - R_LO) & (rC < rg + R_HI)
    reg = ball & inr & (tC > lo) & (tC < hi) & ~cap & ~prot & (
        np.isin(L, [GOLD, GREEN]) | ((L == SKIN) & (tC > st[0]) & (tC < st[-1])))
    # keep the component(s) holding most of the stack
    idx, lab = comps(F, reg, len(V)); A_ = area(V, F)
    ar = np.bincount(lab, A_[idx]); keep = ar >= 0.05 * ar.max()
    reg = np.zeros(len(F), bool); reg[idx[keep[lab]]] = True
    # plane cuts
    arrs = [L, cap, src, prot, reg]
    for k, s_ in enumerate(st):
        sh = DELTA if k % 2 == 0 else -DELTA        # k even: gold below -> boundary on the green side (+t)
        vreg = np.zeros(len(V), bool); vreg[F[arrs[4]].ravel()] = True
        vbad = np.zeros(len(V), bool); vbad[F[~arrs[4]].ravel()] = True
        tv, _ = tr(V)
        fld = np.where(vreg & ~vbad, tv - (s_ + sh), np.nan)
        V, F, arrs, nc = cut_split(V, F, fld, arrs, tmin=0.06)
    L, cap, src, prot, reg = arrs
    L = L.copy()
    C = V[F].mean(1); tC, rC = tr(C)
    bounds = [st[k] + (DELTA if k % 2 == 0 else -DELTA) for k in range(len(st))]
    band = np.searchsorted(bounds, tC)                      # 0..4
    col = np.where(band % 2 == 0, GOLD, GREEN)
    L0 = L.copy()
    L[reg] = col[reg]
    if os.environ.get('END_KEEP', '0') == '1':
        # end bands (beyond the first / last step): the saree / sleeve the stack rests on stays green (the end band
        # reached into it and made gold spikes on the saree, sweep 2026-12-08); only the input gold there is ring
        endg = reg & ((band == 0) | (band == len(st))) & (L0 == GREEN)
        L[endg] = GREEN
    A_ = area(V, F)
    info[name] = {"axis": a.round(4).tolist(), "steps_t": st.tolist(), "region_mm2": round(float(A_[reg].sum()), 2),
                  "skin_to_ring_mm2": round(float(A_[reg & (L0 == SKIN)].sum()), 2),
                  "gold_to_green_mm2": round(float(A_[reg & (L0 == GOLD) & (L == GREEN)].sum()), 2),
                  "green_to_gold_mm2": round(float(A_[reg & (L0 == GREEN) & (L == GOLD)].sum()), 2)}
    # crease snap gold|green inside the stack, then gold|skin at the ends
    if SNAP_R > 0:
        ball = np.linalg.norm(C - ctr, axis=1) < R_BALL
        rs = reg & np.isin(L, [GOLD, GREEN])
        V, F, L, arrs_, inA = SNAP.snap(V, F, L, L == GOLD, rs, prot & rs, [cap, src, prot, reg], R=SNAP_R, eps=0.15,
                                        smooth_it=3, fixed_cost=False)
        rs, _, cap, src, prot, reg = arrs_
        L = L.copy(); L[rs & inA] = GOLD; L[rs & ~inA] = GREEN
    print(name, json.dumps(info[name]))
# final pass per wrist ball: the stack's contacts (bangle underside on the saree, hand / skin ends) onto the creases
for name, ctr in WRISTS.items():
    passes = ((GOLD, [GOLD, GREEN], 0.45), (SKIN, [SKIN, GOLD, GREEN], 0.35))
    if os.environ.get('FINAL_GG', '1') == '0':
        passes = passes[1:]          # plane-cut gold|green edges kept as cut (smooth circles)
    for (lab_a, labs, rr) in passes:
        C = V[F].mean(1)
        rs = (np.linalg.norm(C - np.asarray(ctr), axis=1) < R_BALL) & np.isin(L, labs) & ~cap
        Lb = L.copy()
        V, F, L, arrs_, inA = SNAP.snap(V, F, L, L == lab_a, rs, prot & rs, [cap, src, prot, Lb], R=rr, eps=0.15,
                                        smooth_it=3, fixed_cost=False)
        rs, _, cap, src, prot, Lb = arrs_
        L = L.copy()
        gain = rs & inA & (L != lab_a); L[gain] = lab_a
        lose = rs & ~inA & (L == lab_a)
        if lose.any():
            # lost faces take the main other label of their neighbourhood (nearest face of another label in labs)
            from scipy.spatial import cKDTree
            C2 = V[F].mean(1); oth = np.flatnonzero(rs & ~inA & (L != lab_a))
            if len(oth):
                j = cKDTree(C2[oth]).query(C2[lose])[1]; L[np.flatnonzero(lose)] = L[oth[j]]
A_ = area(V, F)
info["faces"] = len(F)
np.savez(sys.argv[4], v=V, f=F.astype(np.int32), l=L.astype(np.int16), cap=cap, src=src)
np.save(sys.argv[4].replace(".npz", "_prot.npy"), prot)
json.dump(info, open(sys.argv[4] + ".json", "w"), indent=1)
