"""r1d G3: his mala traced by RELIEF (BRIEF item 6; PROVEN C6 relief trace, couple r6 s_b56 idea in 3D).
 1 M0 = the mala's gold component (the biggest gold piece at the neck / chest, z 138-176);
 2 zone = faces within ZONE mm of M0 (gold, white, green; never skin, cap, protected);
 3 the underlying surface: the crop (CTX mm round M0) umbrella-smoothed NIT steps (rim vertices fixed): beads ~1 mm
   vanish, the chest / stole stays; relief = (V - S) . n(S);
 4 bead = relief > T (sub-triangle cut on the per-vertex field relief - T, smoothed SM steps) -> GOLD;
   gold in the zone with relief < T_LOW (flat cloth between strands painted gold by the texture) -> its neighbours'
   cloth colour (white / green majority within 0.6 mm outside the gold).
usage: g3_mala.py in.npz in_prot.npy out.npz   (writes out_prot.npy, out.npz.json, work/g3_relief.npy for renders)"""
import sys, os, json, time
import numpy as np
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1d  # noqa
from face_trace import cut_split  # noqa
sys.path.insert(0, str(r1d.ROOT / 'projects/family_70th_birthday/color_r14'))
import snap as SNAP  # noqa

ZONE = float(os.environ.get("ZONE", 2.0))
SNAP_R = float(os.environ.get("SNAP_R", 0.0))
CTX = float(os.environ.get("CTX", 4.0))
NIT = int(os.environ.get("NIT", 400))
T = float(os.environ.get("T_REL", 0.02))
T_LOW = float(os.environ.get("T_LOW", -0.08))
SM = int(os.environ.get("SM", 3))
ENV = os.environ.get("ENV", "0") == "1"
GOLD, WHITE, GREEN, SKIN = 3, 2, 4, 0

t0 = time.time()
z = r1d.load(sys.argv[1], "groom")
V = z["V"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
cap = z["cap"].astype(bool); src = z["src"].astype(np.int64)
prot = np.load(sys.argv[2]).astype(bool)
C = V[F].mean(1)
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)


def face_comps(mask):
    idx = np.flatnonzero(mask); sub = F[idx]
    e = np.sort(np.stack([sub[:, [0, 1]], sub[:, [1, 2]], sub[:, [2, 0]]], 1).reshape(-1, 2), 1)
    fid = np.repeat(np.arange(len(idx)), 3)
    key = e[:, 0] * (len(V) + 1) + e[:, 1]; o = np.argsort(key); ks = key[o]; same = ks[1:] == ks[:-1]
    a = fid[o][:-1][same]; b = fid[o][1:][same]
    n, lab = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(len(idx), len(idx))), directed=False)
    return idx, lab


idx, lab = face_comps(L == GOLD)
best, bA = -1, 0
for k in np.unique(lab):
    m = idx[lab == k]
    inz = (C[m, 2] > 138) & (C[m, 2] < 176) & (C[m, 0] > -26)
    a_ = A[m][inz].sum()
    if a_ > bA:
        best, bA = k, a_
M0 = idx[lab == best]
info = {"m0_mm2": round(float(A[M0].sum()), 2)}
tr = cKDTree(C[M0])
d, _ = tr.query(C, distance_upper_bound=CTX + 0.5)
ctx = np.isfinite(d) & (d < CTX) & ~cap
zone = ctx & (d < ZONE) & np.isin(L, [GOLD, WHITE, GREEN]) & ~prot
# crop submesh, smoothing
fi = np.flatnonzero(ctx); sub = F[fi]
vid, inv = np.unique(sub, return_inverse=True); Fl = inv.reshape(-1, 3); P = V[vid]
ii = np.r_[Fl[:, 0], Fl[:, 1], Fl[:, 2]]; jj = np.r_[Fl[:, 1], Fl[:, 2], Fl[:, 0]]
W = coo_matrix((np.ones(len(ii)), (ii, jj)), shape=(len(P), len(P))).tocsr(); W = W + W.T; W.data[:] = 1
deg = np.maximum(np.asarray(W.sum(1)).ravel(), 1)
# rim = vertices of crop faces next to non-crop faces (vertex used by a face outside the crop)
inside = np.zeros(len(V), bool); inside[vid] = True
used_out = np.zeros(len(V), bool); used_out[F[~ctx].ravel()] = True
rim = used_out[vid]
# lower envelope (a rolling-ball-from-below analogue): smooth, then never above the surface along its normal
pn = np.cross(P[Fl[:, 1]] - P[Fl[:, 0]], P[Fl[:, 2]] - P[Fl[:, 0]])
nP = np.zeros_like(P)
for k in range(3):
    np.add.at(nP, Fl[:, k], pn)
for _ in range(20):
    nP = 0.5 * nP + 0.5 * (W @ nP) / deg[:, None]
nP /= np.maximum(np.linalg.norm(nP, axis=1, keepdims=True), 1e-12)
S = P.copy()
for _ in range(NIT):
    S2 = 0.5 * S + 0.5 * (W @ S) / deg[:, None]
    if ENV:
        up = ((S2 - P) * nP).sum(1)
        S2 -= np.maximum(up, 0)[:, None] * nP
    S2[rim] = P[rim]; S = S2
fn = np.cross(S[Fl[:, 1]] - S[Fl[:, 0]], S[Fl[:, 2]] - S[Fl[:, 0]])
vn = np.zeros_like(S)
for k in range(3):
    np.add.at(vn, Fl[:, k], fn)
vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
rel = ((P - S) * nP).sum(1)
for _ in range(SM):
    rel = 0.5 * rel + 0.5 * (W @ rel) / deg
relV = np.full(len(V), np.nan); relV[vid] = rel
np.save(os.path.join(os.path.dirname(sys.argv[3]), "g3_relief.npy"), relV)
info["relief_pct_M0"] = np.nanpercentile(np.nanmean(relV[F[M0]], 1), [5, 25, 50, 75, 95]).round(3).tolist()
zr = np.nanmean(relV[F[zone & ~np.isin(L, [GOLD])]], 1)
info["relief_pct_zone_cloth"] = np.nanpercentile(zr, [5, 25, 50, 75, 95]).round(3).tolist() if len(zr) else []
# field only on zone vertices not touching a non-zone face
vz = np.zeros(len(V), bool); vz[F[zone].ravel()] = True
vbad = np.zeros(len(V), bool); vbad[F[~zone].ravel()] = True
T_CORE = float(os.environ.get("T_CORE", 0.15)); D_CORE = float(os.environ.get("D_CORE", 0.6))
core = np.flatnonzero(np.isfinite(relV) & (relV > T_CORE) & vz)
dcore = np.full(len(V), 9.0)
if len(core):
    dcore[vid] = cKDTree(V[core]).query(V[vid], distance_upper_bound=5.0)[0]
    dcore[~np.isfinite(dcore)] = 9.0
s = np.where(vz & ~vbad, np.minimum(relV - T, D_CORE - dcore), np.nan)
nF0 = len(F)
V, F, arrs, ncut = cut_split(V, F, s, [L, cap, src, prot, zone], tmin=0.06)
L, cap, src, prot, zone = arrs
s2 = np.full(len(V), np.nan); s2[:len(s)] = s; s2[len(s):] = 0.0
r2 = np.full(len(V), np.nan); r2[:len(relV)] = relV; r2[len(relV):] = T
with np.errstate(invalid="ignore"):
    fm = np.nanmean(s2[F], 1); fr = np.nanmean(r2[F], 1)
A2 = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
bead = zone & np.isfinite(fm) & (fm > 0)
L0 = L.copy()
L[bead] = GOLD
# crease snap (family r14 snap.py): the bead / cloth line onto the concave foot of each bead, sub-triangle smooth
if SNAP_R > 0:
    inA = (L == GOLD)
    regS = zone | ((L == GOLD) & np.isin(np.arange(len(F)), np.flatnonzero(zone)) )
    V, F, L, arrs_, inA = SNAP.snap(V, F, L, inA, zone.copy(), prot & ~zone, [cap, src, prot, zone, L0, fr], R=SNAP_R,
                                    eps=0.1, smooth_it=3, fixed_cost=False)
    _, _, cap, src, prot, zone, L0, fr = arrs_
    L = L.copy(); L[zone & inA] = GOLD
    gone = zone & ~inA & (L == GOLD)
    L[gone] = np.where(L0[gone] != GOLD, L0[gone], WHITE)
    A2 = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
# flat cloth painted gold between the strands -> neighbouring cloth colour
flat = zone & (L == GOLD) & np.isfinite(fr) & (fr < T_LOW)
if flat.any():
    C2 = V[F].mean(1)
    cloth = np.flatnonzero(np.isin(L, [WHITE, GREEN]) & ~zone)
    near = np.isin(L, [WHITE, GREEN])
    tc = cKDTree(C2[near]); _, j = tc.query(C2[flat], k=8)
    labs = L[np.flatnonzero(near)][j]
    L[np.flatnonzero(flat)] = np.where((labs == WHITE).sum(1) >= (labs == GREEN).sum(1), WHITE, GREEN)
def comps_of(mask):
    idx_, lab_ = face_comps_any(mask)
    return idx_, lab_


def face_comps_any(mask):
    idx_ = np.flatnonzero(mask); sub_ = F[idx_]
    e_ = np.sort(np.stack([sub_[:, [0, 1]], sub_[:, [1, 2]], sub_[:, [2, 0]]], 1).reshape(-1, 2), 1)
    fid_ = np.repeat(np.arange(len(idx_)), 3)
    key_ = e_[:, 0] * (len(V) + 1) + e_[:, 1]; o_ = np.argsort(key_); ks_ = key_[o_]; same_ = ks_[1:] == ks_[:-1]
    a_ = fid_[o_][:-1][same_]; b_ = fid_[o_][1:][same_]
    n_, lab_ = connected_components(coo_matrix((np.ones(len(a_)), (a_, b_)), shape=(len(idx_), len(idx_))), directed=False)
    return idx_, lab_


# thin cloth between beads / strands (narrower than 2 x W_OPEN: unprintable white or green slivers the gate calls
# strands) -> gold: a surface opening of the zone's cloth (erode by W_OPEN, dilate back)
W_OPEN = float(os.environ.get("W_OPEN", 0.25))
C4 = V[F].mean(1)
cl = zone & np.isin(L, [WHITE, GREEN]) & ~prot
gidx = np.flatnonzero(L == GOLD)
if cl.any() and len(gidx):
    tg = cKDTree(C4[gidx]); dg = tg.query(C4[cl], distance_upper_bound=W_OPEN + 0.05)[0]
    clI = np.flatnonzero(cl); core = clI[~np.isfinite(dg) | (dg > W_OPEN)]
    # cloth outside the zone counts as core too (the strip is open to the wide cloth there)
    outc = np.flatnonzero(~zone & np.isin(L, [WHITE, GREEN]))
    outc = outc[np.linalg.norm(C4[outc] - C4[clI].mean(0), axis=1) < 40]
    cc = np.r_[core, outc]
    dc = cKDTree(C4[cc]).query(C4[clI], distance_upper_bound=W_OPEN + 0.08)[0]
    thin = clI[~np.isfinite(dc)]
    L[thin] = GOLD
    info["thin_cloth_to_gold_mm2"] = round(float(A2[thin].sum()), 2)
HOLE = float(os.environ.get("HOLE", 0.35)); SPECK = float(os.environ.get("SPECK", 0.15))
nh = ns = 0
for rnd in range(2):
    # cloth holes inside the beads (in the zone, small) -> gold
    idx_, lab_ = face_comps_any(zone & (L != GOLD) & ~prot)
    ar_ = np.bincount(lab_, A2[idx_])
    small = ar_[lab_] < HOLE
    L[idx_[small]] = GOLD; nh += int(small.sum())
    # small gold specks in the zone that are not beads -> cloth (majority of L0 there, else white)
    idx_, lab_ = face_comps_any(L == GOLD)
    ar_ = np.bincount(lab_, A2[idx_])
    sm = (ar_[lab_] < SPECK) & zone[idx_]
    L[idx_[sm]] = np.where(L0[idx_[sm]] != GOLD, L0[idx_[sm]], WHITE); ns += int(sm.sum())
info["holes_filled_faces"] = nh; info["specks_faces"] = ns
# kurta placket + button under the right strands: r1b painted it gold (it is cloth, not a bead) -> white
C3 = V[F].mean(1)
BTN = [((-8.36, -0.2, 154.57), 1.3), ((-7.91, 1.38, 157.06), 1.3)]
nb = 0
for c_, r_ in BTN:
    m_ = (np.linalg.norm(C3 - np.array(c_), axis=1) < r_) & (L == GOLD) & np.isfinite(fr) & ~prot
    # keep strand beads: only faces whose relief is low OR that lie on the placket side (x < strand)
    L[m_] = WHITE; nb += int(m_.sum())
info["button_to_white_faces"] = nb
info.update({"cut_faces": int(ncut), "faces": len(F), "T": T, "T_LOW": T_LOW, "NIT": NIT, "ZONE": ZONE,
             "to_gold_mm2": round(float(A2[(L == GOLD) & (L0 != GOLD)].sum()), 2),
             "gold_to_cloth_mm2": round(float(A2[(L0 == GOLD) & (L != GOLD)].sum()), 2),
             "green_to_gold_mm2": round(float(A2[(L0 == GREEN) & (L == GOLD)].sum()), 2),
             "white_to_gold_mm2": round(float(A2[(L0 == WHITE) & (L == GOLD)].sum()), 2),
             "seconds": round(time.time() - t0, 1)})
z2 = {k: v for k, v in z.items() if k not in ("V",)}
z2.update({"V": V, "f": F.astype(np.int32), "l": L.astype(np.int16), "cap": cap, "src": src})
r1d.save(sys.argv[3], z2, "groom")
np.save(sys.argv[3].replace(".npz", "_prot.npy"), prot | (zone & (L == GOLD)))
np.save(sys.argv[3].replace(".npz", "_zone.npy"), zone)
json.dump(info, open(sys.argv[3] + ".json", "w"), indent=1)
print(json.dumps(info, indent=1))
