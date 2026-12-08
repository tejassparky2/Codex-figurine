"""r1f F2: 3D ball-majority filter on the designed eyes + brows only (serrated lid / brow-pad sculpt: the face-on
projection leaves single-tooth black spikes and skin notches seen from the sides and from above).
Faces = within NEAR mm (3D) of a designed black/white face from F1 (out_prot of f1), labels skin/black/white only,
inside the eye + brow boxes of her face frame.  Each round: area-weighted vote of the faces within R mm (3D);
a face changes to the winning label when it has >= SHARE of the area.  Face-on outline is kept: a straight conforming
boundary has ~50/50 votes on both sides, so only features thinner than ~R flip.
usage: f2_ball.py in.npz in_prot.npy out.npz      (env R, SHARE, ROUNDS, NEAR)"""
import sys, os, json, time
import numpy as np
from scipy.spatial import cKDTree
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "color_r1e"))
import r1e  # noqa
E = lambda k, d: float(os.environ.get(k, d))  # noqa
RB = E("RB", 0.20)
MODE_ROUNDS = int(E("MODE_ROUNDS", 2))
R, SHARE, ROUNDS, NEAR = E("R", 0.13), E("SHARE", 0.62), int(E("ROUNDS", 3)), E("NEAR", 0.5)
t0 = time.time()
z = r1e.load(sys.argv[1], "bride"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
cap = z["cap"].astype(bool); prot = np.load(sys.argv[2])
o, eu, ev, en, _ = r1e.frame("bride")
C = V[F].mean(1); q = C - o; a, b, h = q @ eu, q @ ev, q @ en
A = r1e.areas(V, F)
browbox = (np.abs(a) > 1.2) & (np.abs(a) < 7.6) & (b > 0.95) & (b < 3.7) & (h > -4.0) & ~cap
box = (((np.abs(a) > 1.5) & (np.abs(a) < 7.6) & (b > -1.7) & (b < 1.7)) |
       ((np.abs(a) > 1.2) & (np.abs(a) < 7.6) & (b > 0.7) & (b < 3.7))) & (h > -4.0) & ~cap
des = box & prot & np.isin(L, [1, 2])
cand = np.flatnonzero(box & np.isin(L, [0, 1, 2]))
dd, _ = cKDTree(C[des]).query(C[cand], distance_upper_bound=NEAR)
work = cand[np.isfinite(dd)]
tree = cKDTree(C[work])
info = {"R": R, "RB_brows": RB, "SHARE": SHARE, "faces_in_filter": int(len(work)), "rounds": []}
L0 = L.copy()
Rw = np.where(np.isin(work, np.flatnonzero(browbox)), RB, R)
nbrs = [tree.query_ball_point(C[w_], r_) for w_, r_ in zip(work, Rw)]
for it in range(ROUNDS):
    Lw = L[work]; Aw = A[work]
    newl = Lw.copy()
    for i, nb in enumerate(nbrs):
        nb = np.asarray(nb)
        v = np.bincount(Lw[nb], Aw[nb], 3)
        k = int(np.argmax(v))
        if k != Lw[i] and v[k] >= SHARE * v.sum():
            newl[i] = k
    ch = newl != Lw
    L[work] = newl
    info["rounds"].append({"changed_faces": int(ch.sum()), "changed_mm2": round(float(Aw[ch].sum()), 4)})
    if not ch.any():
        break
# then the edge-neighbour mode filter (2 of 3 neighbours agree) on the same faces: single-triangle spikes / notches
e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; fi = np.tile(np.arange(len(F)), 3)
key = np.minimum(e[:, 0], e[:, 1]).astype(np.int64) * len(V) + np.maximum(e[:, 0], e[:, 1])
o_ = np.argsort(key, kind="stable"); ks = key[o_]; same = ks[1:] == ks[:-1]
fa, fb = fi[o_][:-1][same], fi[o_][1:][same]
pairs = np.r_[np.c_[fa, fb], np.c_[fb, fa]]; pairs = pairs[np.argsort(pairs[:, 0], kind="stable")]
first = np.searchsorted(pairs[:, 0], work); last = np.searchsorted(pairs[:, 0], work, side="right")
ok3 = (last - first) == 3
w3 = work[ok3]; nb = np.stack([pairs[first[ok3] + k, 1] for k in range(3)], 1)
nmode = 0
for _ in range(MODE_ROUNDS):
    ln = L[nb]
    maj = np.where((ln[:, 0] == ln[:, 1]) | (ln[:, 0] == ln[:, 2]), ln[:, 0], np.where(ln[:, 1] == ln[:, 2], ln[:, 1], -1))
    ch = (maj >= 0) & (maj != L[w3]) & np.isin(maj, [0, 1, 2])
    L[w3[ch]] = maj[ch]; nmode += int(ch.sum())
info["mode_filter_faces"] = nmode
chg = L != L0
info["changed_mm2"] = {f"{x}->{y}": round(float(A[chg & (L0 == x) & (L == y)].sum()), 4)
                       for x in range(3) for y in range(3) if x != y and (chg & (L0 == x) & (L == y)).any()}
info["seconds"] = round(time.time() - t0, 1)
z["l"] = L.astype(np.int16)
r1e.save(sys.argv[3], z, "bride")
np.save(sys.argv[3].replace(".npz", "_prot.npy"), prot | (box & np.isin(L, [1, 2]) & chg))
json.dump(info, open(sys.argv[3] + ".json", "w"), indent=1); print(json.dumps(info))
