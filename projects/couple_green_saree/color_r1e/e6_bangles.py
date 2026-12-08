"""r1e E6: bride bangle stack ENDS (BRIEF fault 6): clean end circles + no fringes where the stack meets saree/skin.
Per wrist (PART frame, r1d g4 axis fit `color_r1d/work/bride_g4x.npz.json`, r1d steps):
 1 end planes: t_lo / t_hi = median t of the gold|skin edges beyond the first / last ring step (the outer wall of the
   end bangle as the r1d colours put it; spread was ~1-2 mm = the fringe);
 2 conforming plane cut (face_trace cut_split) at t_lo / t_hi on faces of the stack radius band (rg +- RB_) in the
   wrist ball; the cut = a circle by construction;
 3 beyond the end plane, gold -> the label of the nearest face outside the stack (skin of the hand / forearm, or the
   saree green); between the last step and the end plane, skin in the radius band -> gold (the end bangle);
 4 remaining fringes where the stack rests on the saree (gold|green edges away from every ring step and end plane):
   c4_spot balls (speck < 0.3 mm2, open gold w OPEN, csmooth 3|4 sigma SIG).
usage: e6_bangles.py in.npz out.npz"""
import sys, os, json, time
import numpy as np
from scipy.spatial import cKDTree
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "color_r1c")); sys.path.insert(0, H)
import c4_spot as C4  # noqa
import r6  # noqa
import r1e  # noqa
sys.path.insert(0, str(r1e.r1d.ROOT / "scripts"))
from face_trace import cut_split  # noqa
_ca = C4.csmooth.cut_artefacts


def _ca_safe(V, F, L, *a, **k):
    try:
        return _ca(V, F, L, *a, **k)
    except IndexError:
        return L, 0


C4.csmooth.cut_artefacts = _ca_safe
GOLD, GREEN, SKIN = 3, 4, 0
FIT = json.load(open(os.path.join(r1e.R1D, "work", "bride_g4x.npz.json")))
ST = {"right": [57.624, 59.464, 60.964, 62.884], "left": [33.141, 34.821, 36.621, 38.241]}
WR = {"right": [15.0, -31.0, 114.0], "left": [-1.0, -25.5, 112.5]}
RBALL = float(os.environ.get("RBALL", 8.0)); RB_ = float(os.environ.get("RB_", 1.5))
SIG = float(os.environ.get("SIG", 0.5)); OPEN = float(os.environ.get("OPEN", 0.0)); SPB = float(os.environ.get("SPB", 1.6))
t0 = time.time(); info = {}
z = np.load(sys.argv[1])
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
cap = z["cap"].astype(bool); src = z["src"]
L_in = L.copy(); V_in, F_in = V.copy(), F.copy()


def geom(nm):
    f = FIT[nm]; a = np.array(f["axis"]); e1 = np.cross(a, [1, 0, 0] if abs(a[0]) < 0.9 else [0, 1, 0]); e1 /= np.linalg.norm(e1)
    e2 = np.cross(a, e1); cp = np.array(f["axis_point_perp"]); cu = np.array([cp @ e1, cp @ e2])
    return a, lambda P: (P @ a, np.linalg.norm(np.c_[P @ e1, P @ e2] - cu, axis=1)), f["groove_r"]


ends = {}
for nm in ("right", "left"):
    a, tr, rg = geom(nm); st = ST[nm]
    C = V[F].mean(1); t, r = tr(C)
    fa, fb = r6.adjacency(F)
    ball = np.linalg.norm(C - WR[nm], axis=1) < RBALL
    bd = ball[fa] & ball[fb] & (((L[fa] == GOLD) & (L[fb] == SKIN)) | ((L[fb] == GOLD) & (L[fa] == SKIN)))
    tt = (t[fa[bd]] + t[fb[bd]]) / 2
    t_lo = float(np.median(tt[tt < st[0]])); t_hi = float(np.median(tt[tt > st[-1]]))
    spread = [float(np.percentile(tt[tt < st[0]], 90) - np.percentile(tt[tt < st[0]], 10)),
              float(np.percentile(tt[tt > st[-1]], 90) - np.percentile(tt[tt > st[-1]], 10))]
    ends[nm] = (t_lo, t_hi)
    info[nm] = {"t_end_median": [round(t_lo, 3), round(t_hi, 3)], "gold|skin_t_spread_10_90": [round(x, 2) for x in spread]}
    if os.environ.get("NOPLANE", "1") == "1":
        continue
    for k, te in enumerate((t_lo, t_hi)):
        C = V[F].mean(1); t, r = tr(C)
        ball = np.linalg.norm(C - WR[nm], axis=1) < RBALL
        reg = ball & (np.abs(r - rg) < RB_) & (np.abs(t - te) < 1.2) & ~cap
        vreg = np.zeros(len(V), bool); vreg[F[reg].ravel()] = True
        vbad = np.zeros(len(V), bool); vbad[F[~reg].ravel()] = True
        tv, _ = tr(V)
        fld = np.where(vreg & ~vbad, tv - te, np.nan)
        V, F, arrs, nc = cut_split(V, F, fld, [L, cap, src], tmin=0.06)
        L, cap, src = arrs; L = L.copy()
    C = V[F].mean(1); t, r = tr(C); A = r1e.areas(V, F)
    ball = np.linalg.norm(C - WR[nm], axis=1) < RBALL
    inr = np.abs(r - rg) < RB_
    outside = (t < t_lo) | (t > t_hi)
    # beyond the end planes: gold -> nearest face outside the stack window
    g_out = ball & inr & outside & (L == GOLD) & ~cap
    cand = ball & ~cap & (L != GOLD) & (((t < t_lo - 0.3) | (t > t_hi + 0.3)) | ~inr) & ((t < st[0]) | (t > st[-1]))
    ci = np.flatnonzero(cand)
    j = cKDTree(C[ci]).query(C[g_out])[1]
    newl = L[ci[j]]
    L0 = L.copy(); L[np.flatnonzero(g_out)] = newl
    # between the last step and the end plane: skin in the radius band -> gold
    s_in = ball & inr & ~outside & ((t < st[0]) | (t > st[-1])) & (L == SKIN) & ~cap
    L[s_in] = GOLD
    info[nm].update({"gold_out_mm2": {int(k): round(float(A[g_out & (L == k)].sum()), 3) for k in np.unique(newl)},
                "skin_to_gold_mm2": round(float(A[s_in].sum()), 3)})
# 4 saree-contact fringes
C = V[F].mean(1); fa, fb = r6.adjacency(F); spots = []
for nm in ("right", "left"):
    a, tr, rg = geom(nm); t, r = tr(C)
    ball = np.linalg.norm(C - WR[nm], axis=1) < RBALL
    PAIRS = [(int(x[0]), int(x[1])) for x in os.environ.get("PAIRS", "34").split(",")]
    bd = np.zeros(len(fa), bool)
    for pa_, pb_ in PAIRS:
        bd |= ((L[fa] == pa_) & (L[fb] == pb_)) | ((L[fb] == pa_) & (L[fa] == pb_))
    bd &= ball[fa] & ball[fb] & (np.abs((r[fa] + r[fb]) / 2 - rg) < 2.0)
    tm = (t[fa] + t[fb]) / 2
    planes = np.array(ST[nm] + ([] if os.environ.get("NOPLANE", "1") == "1" else list(ends[nm])))
    far = np.min(np.abs(tm[:, None] - planes[None]), 1) > 0.35
    P = ((C[fa] + C[fb]) / 2)[bd & far]
    if not len(P):
        continue
    pts = [P[0]]; dist = np.linalg.norm(P - P[0], axis=1)
    while dist.max() > SPB:
        i = int(np.argmax(dist)); pts.append(P[i]); dist = np.minimum(dist, np.linalg.norm(P - P[i], axis=1))
    info[nm]["fringe_edges"] = int((bd & far).sum()); info[nm]["fringe_spots"] = len(pts)
    for k, p in enumerate(pts):
        spots.append({"id": f"{nm}_{k}", "p": [float(x) for x in p], "r": 1.2,
                      "ops": [{"op": "speck", "labels": [3, 4], "max_mm2": 0.3}]
                      + ([{"op": "open", "a": 3, "w": OPEN}, {"op": "open", "a": 4, "w": OPEN}] if OPEN > 0 else [])
                      + [{"op": "csmooth", "a": pa_, "b": pb_, "sigma": SIG, "band": 0.4, "min_len": 0.8, "max_dev": 0.4}
                         for pa_, pb_ in PAIRS]
                      + [{"op": "speck", "labels": [3, 4], "max_mm2": 0.3}]})
d = {"v": V, "f": F, "l": L.astype(np.int16), "cap": cap, "src": src, "protect": np.zeros(len(F), bool)}
if spots and os.environ.get("NOFR") != "1":
    d, rep = C4.run(d, spots, log=lambda *a: None)
info["faces"] = [len(F_in), len(d["f"])]; info["seconds"] = round(time.time() - t0, 1)
print(json.dumps(info))
np.savez(sys.argv[2], v=d["v"], f=d["f"].astype(np.int32), l=d["l"].astype(np.int16), cap=d["cap"], src=d["src"])
json.dump(info, open(sys.argv[2] + ".json", "w"), indent=1)
