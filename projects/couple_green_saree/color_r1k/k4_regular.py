"""r1k labels regulariser (labels only, no re-meshing): ICM on the faces the design may change (brow pads, eye paint).
Energy = area x [label != design] + LAM x shared-edge length x [labels differ]; a face only takes skin / black /
white (brows: skin / black).  Removes the sliver teeth a new line makes when it crosses old long triangles.
-> work/<who>_final.npy, work/reg_<who>.json.  usage: k4_regular.py [LAM]"""
import sys, json
import numpy as np
import k_common as kc
from k_common import hc

LAM = float(sys.argv[1]) if len(sys.argv) > 1 else 0.02
TAG = sys.argv[2] if len(sys.argv) > 2 else "final"
for who in ("groom", "bride"):
    z = kc.load_final(who); V, F = z["V"], z["f"]
    Ld = np.load(kc.WORK / f"{who}_eyes.npy")
    mb = np.load(kc.WORK / f"{who}_brow_may.npy"); me = np.load(kc.WORK / f"{who}_eye_may.npy")
    may = mb | me
    ar = hc.r1e.areas(V, F)
    # face adjacency via shared edges
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    fid = np.tile(np.arange(len(F)), 3)
    key = E[:, 0].astype(np.int64) * (len(V) + 1) + E[:, 1]
    o = np.argsort(key, kind="stable"); ks = key[o]
    same = ks[1:] == ks[:-1]
    f1, f2 = fid[o][:-1][same], fid[o][1:][same]
    el = np.linalg.norm(V[E[o][:-1][same][:, 0]] - V[E[o][:-1][same][:, 1]], axis=1)
    keep = may[f1] | may[f2]
    f1, f2, el = f1[keep], f2[keep], el[keep]
    nbr = {}
    for a_, b_, w_ in zip(f1, f2, el):
        nbr.setdefault(a_, []).append((b_, w_)); nbr.setdefault(b_, []).append((a_, w_))
    L = Ld.copy(); idx = np.flatnonzero(may)
    for it in range(12):
        ch = 0
        for f in idx:
            opts = (kc.SKIN, kc.BLACK) if (mb[f] and not me[f]) else (kc.SKIN, kc.BLACK, kc.WHITE)
            best, bl = None, L[f]
            for lab in opts:
                e = ar[f] * (lab != Ld[f]) + LAM * sum(w for g, w in nbr.get(f, []) if L[g] != lab)
                if best is None or e < best - 1e-12:
                    best, bl = e, lab
            if bl != L[f]:
                L[f] = bl; ch += 1
        print(who, "iter", it, "changed", ch, flush=True)
        if ch == 0:
            break
    np.save(kc.WORK / f"{who}_{TAG}.npy", L)
    json.dump(dict(lam=LAM, faces_may=int(may.sum()), flipped_vs_design=int((L != Ld).sum()),
                   flipped_mm2=float(ar[L != Ld].sum())), open(kc.WORK / f"reg_{who}_{TAG}.json", "w"), indent=1)
