"""color_v8 s4 eye post-step: SKIN islands enclosed by the eye paint (black lid / white ball) inside each eye zone
(2.9 mm round the iris point) -> black.  These are the lid-tail wedges at the outer corners (the lid underside seen
at yaw 35-60 between the lash top and the lid's lower edge).  An island = skin faces connected by shared edges;
enclosed = no edge to skin outside the island; only islands < MAXA mm2.  No ball-majority, no smoothing.
usage: s4_eyefill.py in.npz out.npz [MAXA]"""
import sys, json
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import v8
z = dict(np.load(sys.argv[1])); MAXA = float(sys.argv[3]) if len(sys.argv) > 3 else 0.35
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].copy(); per = z["person"]
c = V[F].mean(1); ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
fr = json.load(open(H / "work/frames.json")); rep = {}
for who, pid in (("groom", 0), ("bride", 1)):
    for k in ("eye_l_3d", "eye_r_3d"):
        e = np.asarray(fr[who][k], float)
        zone = (per == pid) & (np.linalg.norm(c - e, axis=1) < 3.2)
        idx = np.flatnonzero(zone); loc = -np.ones(len(F), np.int64); loc[idx] = np.arange(len(idx))
        Fz = F[idx]
        # edge -> faces in the zone
        E = np.sort(np.stack([Fz[:, [0, 1]], Fz[:, [1, 2]], Fz[:, [2, 0]]], 1).reshape(-1, 2), 1)
        fi = np.repeat(np.arange(len(idx)), 3)
        key = E[:, 0] * (len(V) + 1) + E[:, 1]
        o = np.argsort(key); ks = key[o]; same = ks[1:] == ks[:-1]
        a, b = fi[o][:-1][same], fi[o][1:][same]
        sk = L[idx] == v8.SKIN
        both = sk[a] & sk[b]
        g = coo_matrix((np.ones(both.sum()), (a[both], b[both])), shape=(len(idx), len(idx)))
        n, lab = connected_components(g, directed=False)
        lab = np.where(sk, lab, -1)
        # islands touching the zone border are open: mark faces with an edge that has no partner in the zone
        cnt = np.bincount(np.searchsorted(ks, key), minlength=len(ks)) if False else None
        uk, kc = np.unique(key, return_counts=True)
        open_e = np.isin(key, uk[kc == 1]).reshape(-1, 3).any(1)
        bad = np.unique(lab[open_e & sk])
        aa = np.bincount(lab[sk], weights=ar[idx][sk], minlength=n)
        isl = [i for i in range(n) if aa[i] > 0 and aa[i] < MAXA and i not in set(bad.tolist())]
        # the main skin of the zone is the largest component; it is never an island
        big = int(np.argmax(aa)); isl = [i for i in isl if i != big]
        m = np.isin(lab, isl) & sk
        L[idx[m]] = v8.BLACK
        rep[f"{who}_{k}"] = dict(islands=len(isl), to_black_mm2=round(float(ar[idx[m]].sum()), 4),
                                 areas=[round(float(aa[i]), 4) for i in isl][:12])
        print(who, k, rep[f"{who}_{k}"])
z["l"] = L; np.savez(sys.argv[2], **z); json.dump(rep, open(H / "work/s4_eyefill.json", "w"), indent=1)
