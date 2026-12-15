"""r9: the loop-zone joint as a minimum cut (scripts/joint_minwall.py) instead of the smoothed mid-surface of r6_split.
Input r9_state.npz (r6_split.py b8r9 dump: union mesh, the r8 joint h) and the rebuilt r8 parts r6b8r9_*.  In the zone
(x -50..50, z 42..71) the joint is re-solved: joint area costs K inside the solid nearer than WALL to the outer surface.
Rule (v4): faces SEEN in the owner's front views (yaw 0/+-35/+-60, el 0/15, assembled, with the pot) keep their r8 side
(hard), so no seam and no colour moves where it shows.  Part-1 brown/orange/white stay on part 1 (hard).  Unseen faces
are soft: saint skin/red/white Cs per mm2, saint orange and part-1 black 0.2 Cs, saint loop black free.
Outside the zone the joint is the r8 joint, node for node.   usage: r9_joint.py [WALL=1.5] [K=25] [Cs=5]
Tried: v1/v2 every saint-seed face seen from yaw -90..90 (el <= 45 / 15) hard, r8 conflict nodes fixed: nothing can move
(shallow joint 1163 -> 965 mm2).  v3 only seen skin/red/white hard, orange cheap: shallow 643 mm2 but 67 mm2 of SEEN robe
and 163 mm2 of SEEN loop black went to part 1 (seams on show): rejected.  v4 every seen face hard on its r8 side, bounds on one node per cell, 297 seam nodes
frozen: saint thin 197.8 -> 120.9 mm2, coil-top shelves stay (a seen coil front on part 1 under a seen skin film on the coil
top on the saint leaves no room for a thick wall in a y heightfield).
out: r9_h.npy, r9_joint.json, r9_vis_union.npy, r9_vis_accept.npy, r9_side.npy"""
import sys, os, json, time
from scipy.spatial import cKDTree
import numpy as np
sys.path[:0] = ["tools", "../../../../scripts"]; import rv, pal, meshops, joint_minwall as jm
WALL = float(sys.argv[1]) if len(sys.argv) > 1 else 1.5; K = float(sys.argv[2]) if len(sys.argv) > 2 else 25.0; CS = float(sys.argv[3]) if len(sys.argv) > 3 else 5.0; SEENW = float(sys.argv[4]) if len(sys.argv) > 4 else 0.4
t0 = time.time(); st = np.load("r9_state.npz")
V = st["V"]; F = st["F"].astype(np.int64); L = st["L"].astype(np.int64); own = st["own"]; cap = st["capleft"]; big = st["big"]
h0 = st["h"]; hi = st["hi"]; lo_old = st["lo"]; G = float(st["G"]); X0 = float(st["X0"]); Z0 = float(st["Z0"]); NX, NZ = h0.shape
xs = X0 + G * np.arange(NX); zs = Z0 + G * np.arange(NZ)
c = V[F].mean(1); ar = meshops.face_areas(V, F)
if os.environ.get("R9_RECOLOR"): L[np.load(os.environ["R9_RECOLOR"])] = pal.BLACK      # r9b: the skin film on the strip's coil top is coil
OUT = os.environ.get("R9_OUT", "r9"); XR = [float(t) for t in os.environ["R9_X"].split(",")] if os.environ.get("R9_X") else None   # r9b: re-solve x range only, from R9_START
if os.environ.get("R9_START"): h0 = np.load(os.environ["R9_START"])
def vis(fn, views):
    if os.path.exists(fn): return np.load(fn)
    pot = np.load("r5_pot.npz"); keep = np.flatnonzero(~cap)
    VV = np.vstack([V, pot["v"]]); FF = np.vstack([F[keep], pot["f"].astype(np.int64) + len(V)]); LL = np.r_[L[keep], pot["l"].astype(np.int64)]
    lk = rv.Look(VV, FF, LL, pal.PREVIEW_HEX); cc = (VV.min(0) + VV.max(0)) / 2; s = np.zeros(len(FF), np.int32)
    for y, e in views:
        ids, _ = lk.ids(cc, 80, y, e, 900, 1300); ids = np.asarray(ids).ravel(); ids = ids[(ids >= 0) & (ids < len(FF))]; np.add.at(s, ids, 1)
    out = np.zeros(len(F), np.int32); out[keep] = s[:len(keep)]; np.save(fn, out); return out
seenW = vis("r9_vis_union.npy", [(y, e) for y in sorted(set(range(-90, 91, 15)) | {-60, -35, 35, 60}) for e in (-15, 0, 15)])   # wide: report only
seen = vis("r9_vis_accept.npy", [(y, e) for y in (0, 35, -35, 60, -60) for e in (0, 15)])                                    # the owner's front views
print("visibility", f"{time.time()-t0:.0f}s", flush=True)
ix = np.clip(np.floor((c[:, 0] - X0) / G).astype(int), 0, NX - 1); iz = np.clip(np.floor((c[:, 2] - Z0) / G).astype(int), 0, NZ - 1)
XX, ZZ = np.meshgrid(xs, zs, indexing="ij")
zone = (np.abs(XX) <= 50) & (ZZ >= 42) & (ZZ <= 71)
fz = zone[ix, iz]
# which side each union face is on in r8 (the rebuilt r8 split r6b8r9_*, before the label post steps)
if os.path.exists("r9_side.npy"): side = np.load("r9_side.npy")
else:
    d = []
    for nm in ("saint", "serpent"):
        z = np.load(f"r6b8r9_{nm}.npz"); k = ~z["newcap"].astype(bool); cz = z["v"][z["f"].astype(np.int64)[k]].mean(1)
        d.append(cKDTree(cz).query(c, workers=-1)[0])
    side = (d[1] < d[0]).astype(np.int8); np.save("r9_side.npy", side)
outer = ~cap; colfix = np.isin(L, [pal.SKIN, pal.RED, pal.WHITE])
# v6: SEEN skin/red/white keep their r8 side (hard: on the other part they would change colour).  Seen black and orange
# print the same on both parts: soft at 0.4 Cs (a seam may move on them when that removes a thin shelf).
seenb = seen > 0
hardA = outer & (side == 0) & seenb & colfix
cand = np.flatnonzero(outer & (side == 0) & ~hardA & fz & colfix); src = np.flatnonzero(hardA & (np.abs(c[:, 0]) < 53) & (c[:, 2] > 39) & (c[:, 2] < 74))
hardA[cand[cKDTree(c[src]).query(c[cand], distance_upper_bound=0.5)[0] < 0.5]] = True     # 0.5 mm ring (edge-on faces miss their pixels)
hardB = outer & (side == 1) & (L != pal.BLACK)                   # part-1 brown/orange/white never go to the saint
softA = outer & (side == 0) & ~hardA & fz; softB = outer & (side == 1) & ~hardB & fz
wA = np.where(colfix, 1.0, np.where(seenb, SEENW, np.where(L == pal.BLACK, 0.0, 0.2))); wB = np.where(seenb, SEENW, 0.2)     # x Cs per mm2
S = np.full((NX, NZ), -np.inf); np.maximum.at(S, (ix[hardA], iz[hardA]), c[hardA, 1])
P = np.full((NX, NZ), np.inf); np.minimum.at(P, (ix[hardB], iz[hardB]), c[hardB, 1])
# the slab is interpolated between nodes: a face in cell (i, k) is cut by the 4 nodes round it -> bounds on all 4 (v5;
# v4 used the cell's own node only: 12.7 mm2 of seen skin/red slipped to part 1 at the jumps)
from scipy import ndimage
S4 = ndimage.maximum_filter(S, size=2, origin=0, mode="nearest"); P4 = ndimage.minimum_filter(P, size=2, origin=0, mode="nearest")
lo4 = np.where(np.isfinite(S4), S4 + 0.15, -np.inf); hi4 = np.where(np.isfinite(P4), P4 - 0.15, np.inf)
conf = lo4 > hi4                                   # the seam itself runs through these nodes: the joint passes between the two faces
lo = np.where(zone, np.where(conf, hi4 - 0.1, lo4), lo_old); hi = np.where(zone, np.where(conf, lo4 + 0.1, hi4), hi)
free = zone.copy()
hard = hardA; soft = softA
rep = {"wall": WALL, "K": K, "Cs": CS, "zone_nodes": int(zone.sum()), "seam_nodes_relaxed": int((zone & conf).sum()),
       "soft_faces_mm2": {pal.NAMES[k]: round(float(ar[soft & (L == k)].sum()), 1) for k in np.unique(L[soft])},
       "hard_saint_zone_mm2": round(float(ar[hardA & fz].sum()), 1), "hard_part1_zone_mm2": round(float(ar[hardB & fz].sum()), 1), "soft_part1_black_mm2": round(float(ar[softB].sum()), 1)}
print(rep, flush=True)
crop = (np.abs(c[:, 0]) < 56) & (c[:, 2] > 36) & (c[:, 2] < 77)
Vc, Fc = V, F[crop]
sel = zone
rep["shallow_joint_mm2_r8"] = round(jm.shallow_joint_area(Vc, Fc, xs[14:267], zs[80:166], h0[14:267, 80:166], WALL, sel=zone[14:267, 80:166]), 1)
h = h0.copy()
for name, m in ((("left", free & (XX < 0)), ("right", free & (XX >= 0))) if XR is None else (("range", free & (XX >= XR[0]) & (XX <= XR[1])),)):
    sf = soft
    h, r = jm.optimise(Vc, Fc, xs, zs, h, lo, hi, m, wall=WALL, dy=0.1, K=K, yrange=(-9.0, 17.0), soft=(ix[sf], iz[sf], c[sf, 1], ar[sf] * wA[sf]), soft_far=(ix[softB], iz[softB], c[softB, 1], ar[softB] * wB[softB]), Cs=CS, verbose=True)
    rep[name] = r
rep["shallow_joint_mm2_r9"] = round(jm.shallow_joint_area(Vc, Fc, xs[14:267], zs[80:166], h[14:267, 80:166], WALL, sel=zone[14:267, 80:166]), 1)
# what moved (by the nearest-node rule; the exact numbers come from the split)
hf0 = h0[ix, iz]; hf1 = h[ix, iz]; out = ~cap & fz
to_p1 = out & (c[:, 1] < hf0) & (c[:, 1] > hf1); to_s = out & (c[:, 1] > hf0) & (c[:, 1] < hf1)
rep["faces_to_part1_mm2"] = {pal.NAMES[k]: [round(float(ar[to_p1 & (L == k)].sum()), 1), round(float(ar[to_p1 & (L == k) & (seen > 0)].sum()), 1), round(float(ar[to_p1 & (L == k) & (seenW > 0)].sum()), 1)] for k in np.unique(L[to_p1])}
rep["faces_to_saint_mm2"] = {pal.NAMES[k]: [round(float(ar[to_s & (L == k)].sum()), 1), round(float(ar[to_s & (L == k) & (seen > 0)].sum()), 1)] for k in np.unique(L[to_s])}
for x_ in (16.0, 22.0, -25.0):
    i_ = int(round((x_ - X0) / G)); print(x_, [(round(float(zs[k_]), 1), round(float(h0[i_, k_]), 1), round(float(h[i_, k_]), 1), round(float(lo[i_, k_]), 1), round(float(hi[i_, k_]), 1)) for k_ in range(134, 150)])
rep["sec"] = round(time.time() - t0, 1)
np.save(f"{OUT}_h.npy", h); json.dump(rep, open(f"{OUT}_joint.json", "w"), indent=1); print(json.dumps(rep))
