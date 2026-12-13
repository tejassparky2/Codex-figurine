"""r1n 4 tail: black islands created by the temple pass (not in BASE) in the temple region -> skin (lock-tip chips).
usage: n4_islands.py BASE IN OUT   (groom; region a < AMAX, b > -4, |h| sane)"""
import sys, os, json
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import m_common as mc
import m_cut as mk
from m_common import hc
WHO = os.environ.get("WHO", "groom"); LAB = int(os.environ.get("LAB", 1)); TO = int(os.environ.get("TO", 0))
base, tin, tout = sys.argv[1:4]; AMAX = float(os.environ.get("AMAX", -3)); MAXA = float(os.environ.get("MAXA", 0.4))
z0, _ = mc.load_m(WHO, base); z, m = mc.load_m(WHO, tin)
V, F, L = z["V"], z["f"], z["l"].copy(); C = V[F].mean(1); a, b, h = hc.abh(WHO, C); _, ar = mc.r6.normals(V, F)
reg = (a < AMAX) & (np.abs(a) < float(os.environ.get("AABS", 99))) & (b > -4) & (b < 14) & (h > -10) & ~(m["eye"] | m["frame"] | m["protect"])
blk = np.flatnonzero(reg & (L == LAB))
pos = np.full(len(F), -1); pos[blk] = np.arange(len(blk))
e = np.sort(np.concatenate([F[blk][:, [0, 1]], F[blk][:, [1, 2]], F[blk][:, [2, 0]]]), 1); fi = np.tile(np.arange(len(blk)), 3)
key = e[:, 0].astype(np.int64) * (int(F.max()) + 1) + e[:, 1]; o = np.argsort(key); ks = key[o]; same = ks[1:] == ks[:-1]
n, comp = connected_components(coo_matrix((np.ones(same.sum()), (fi[o][:-1][same], fi[o][1:][same])), shape=(len(blk),) * 2), directed=False)
ca = np.bincount(comp, ar[blk], n)
# was this black in BASE? (nearest base face label at each centroid)
C0 = z0["V"][z0["f"]].mean(1); _, j = cKDTree(C0).query(C[blk]); wasb = z0["l"][j] == LAB
newfrac = np.bincount(comp, (~wasb) * ar[blk], n) / np.maximum(ca, 1e-9)
flip = (ca < MAXA) & (newfrac > 0.5)
sel = blk[flip[comp]]; L[sel] = TO
info = dict(islands=int(flip.sum()), mm2=round(float(ar[sel].sum()), 4), sizes=[round(float(x), 4) for x in ca[flip]])
z["l"] = L; op, nm = mk.topo_check(F); info.update(open=op, nonman=nm)
mc.save_m(WHO, tout, z, m); print(json.dumps(info)); json.dump(info, open(mc.CHK / f"n_islands_{WHO}_{tout}.json", "w"))
