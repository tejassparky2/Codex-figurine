"""r1e E3c: black specks round his glasses / temples / side fill (BRIEF faults 2-3: black only on the frame, the fill and
the designed features).  Edge-connected black pieces < MAXA mm2 in the head window (protected design excluded) take
the label they share the most border edges with.  usage: e3c_specks.py in.npz prot.npy frame.npy out.npz"""
import sys, os, json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1e  # noqa
MAXA = float(os.environ.get("MAXA", 0.3))
z = r1e.load(sys.argv[1], "groom"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
prot = np.load(sys.argv[2]).astype(bool); frame = np.load(sys.argv[3]).astype(bool); cap = z["cap"].astype(bool)
A = r1e.areas(V, F); o, eu, ev, en, _ = r1e.frame("groom"); q = V[F].mean(1) - o
win = (np.abs(q @ eu) < 16) & (np.abs(q @ ev) < 9) & (q @ en > -22)
e = np.sort(np.stack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1).reshape(-1, 2), 1); fid = np.repeat(np.arange(len(F)), 3)
key = e[:, 0] * (len(V) + 1) + e[:, 1]; o_ = np.argsort(key); ks = key[o_]; s = ks[1:] == ks[:-1]
fa = fid[o_][:-1][s]; fb = fid[o_][1:][s]
same = (L[fa] == L[fb])
n, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F),) * 2), directed=False)
ca = np.bincount(comp, A, n)
lab = np.zeros(n, np.int64); lab[comp] = L
inw = np.zeros(n, bool); inw[comp[win]] = True
outw = np.zeros(n, bool); outw[comp[~win]] = True
hasp = np.zeros(n, bool); hasp[comp[prot | cap]] = True
small = (lab == 1) & (ca < MAXA) & inw & ~outw & ~hasp
d = ~same
c1 = np.r_[comp[fa[d]], comp[fb[d]]]; l2 = np.r_[L[fb[d]], L[fa[d]]]
m = small[c1]; W = np.zeros((n, 8)); np.add.at(W, (c1[m], l2[m]), 1)
new = W.argmax(1)
ch = small[comp] & (W.max(1)[comp] > 0)
L[ch] = new[comp[ch]]; frame[ch] = False
info = {"pieces": int(small.sum()), "mm2": round(float(A[ch].sum()), 3),
        "to": {int(k): round(float(A[ch & (L == k)].sum()), 3) for k in np.unique(L[ch])}}
z["l"] = L.astype(np.int16); r1e.save(sys.argv[4], z, "groom")
np.save(sys.argv[4].replace(".npz", "_prot.npy"), prot); np.save(sys.argv[4].replace(".npz", "_frame.npy"), frame)
json.dump(info, open(sys.argv[4] + ".json", "w")); print(json.dumps(info))
