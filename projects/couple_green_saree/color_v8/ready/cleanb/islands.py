"""Small colour islands and who surrounds them.  usage: islands.py in.npz [out.npz --fix RULES] [--amax 8]
Lists every connected label component (edge adjacency) under --amax mm2 with its surrounding label (by shared edge
length).  --fix: recolour components whose (label, surround) pair is in RULES (e.g. "0>4,0>5,3>4,3>5,2>4,2>5") with
surround share >= 0.7, outside the protect boxes (color_v8/work/cleanup.json, +0.3 mm) and --keep boxes."""
import sys, json, argparse
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components
H = Path(__file__).resolve().parent
ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out", nargs="?")
ap.add_argument("--fix", default=""); ap.add_argument("--amax", type=float, default=8.0)
ap.add_argument("--share", type=float, default=0.7); ap.add_argument("--keep", default="[]")
ap.add_argument("--list", type=int, default=1)
ap.add_argument("--rules", default="[]", help='json [[label, [targets], amin, amax, share], ...]: share = summed surround share of targets; fill = nearest target face')
ap.add_argument("--only", default="[]", help="json [[x,y,z,r], ...]: also fix comps whose centre lies within r of a point (any label), filled with the nearest other-label face")
a = ap.parse_args()
z = dict(np.load(a.inp)); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
N = ["skin", "black", "white", "gold", "green", "red"]
C = V[F].mean(1); ar = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
E = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); fid = np.tile(np.arange(len(F)), 3)
key = E[:, 0] * len(V) + E[:, 1]; o = np.argsort(key, kind="stable"); ks = key[o]
same = ks[1:] == ks[:-1]; fa = fid[o][:-1][same]; fb = fid[o][1:][same]; eo = o[:-1][same]
elen = np.linalg.norm(V[E[eo, 0]] - V[E[eo, 1]], axis=1)
sl = L[fa] == L[fb]
G = sparse.coo_matrix((np.ones(sl.sum()), (fa[sl], fb[sl])), shape=(len(F), len(F)))
nc, comp = connected_components(G, directed=False)
carea = np.bincount(comp, weights=ar, minlength=nc)
small = np.flatnonzero(carea < a.amax)
# surround: boundary edges of each comp, other side label
bd = ~sl
ca, cb = comp[fa[bd]], comp[fb[bd]]; la, lb = L[fa[bd]], L[fb[bd]]; ww = elen[bd]
S = np.zeros((nc, 6))
np.add.at(S, (ca, lb), ww); np.add.at(S, (cb, la), ww)
cfg = json.load(open(H.parents[1] / "work/cleanup.json"))
boxes = [b for b in cfg["protect_boxes"]] + json.loads(a.keep)
rules = set(tuple(int(t) for t in r.split(">")) for r in a.fix.split(",") if r.strip())
csum = np.zeros((nc, 3)); np.add.at(csum, comp, C * ar[:, None]); cc = csum / np.maximum(carea, 1e-12)[:, None]
lab_of = np.zeros(nc, np.int64); lab_of[comp] = L
fixed = []
from scipy.spatial import cKDTree
RU = json.loads(a.rules); ONLY = json.loads(a.only)
def fill_nearest(k, targets):
    m = np.flatnonzero(comp == k)
    lo = C[m].min(0) - 2.0; hi = C[m].max(0) + 2.0
    near = np.flatnonzero((C >= lo).all(1) & (C <= hi).all(1) & (comp != k) & np.isin(L, targets))
    if not len(near): return False
    d, j = cKDTree(C[near]).query(C[m]); L[m] = L[near[j]]; return True
for k in small[np.argsort(-carea[small])]:
    tot = S[k].sum()
    if tot <= 0: continue
    m = int(np.argmax(S[k])); sh = S[k, m] / tot
    p = cc[k]; inbox = any(b[0] - 0.3 <= p[0] <= b[1] + 0.3 and b[2] - 0.3 <= p[2] <= b[3] + 0.3 and (len(b) < 5 or p[1] <= b[4]) for b in boxes)
    x = lab_of[k]
    act = (x, m) in rules and sh >= a.share and not inbox
    if act:
        L[comp == k] = m; fixed.append((N[x], N[m], round(float(carea[k]), 3), np.round(p, 1).tolist()))
    else:
        for lab, tg, amin, amax, shmin in RU:
            if x == lab and amin <= carea[k] < amax and not inbox and S[k, tg].sum() / tot >= shmin:
                if fill_nearest(k, tg): act = True; fixed.append((N[x], "+".join(N[t] for t in tg), round(float(carea[k]), 3), np.round(p, 1).tolist()))
                break
        if not act:
            for qx, qy, qz, r in ONLY:
                if np.linalg.norm(p - [qx, qy, qz]) <= r:
                    tg = [t for t in range(6) if t != x]
                    if fill_nearest(k, tg): act = True; fixed.append((N[x], "nearest", round(float(carea[k]), 3), np.round(p, 1).tolist()))
                    break
    if a.list and carea[k] >= 0.05:
        print("%-6s in %-6s %5.0f%%  %7.3f mm2  %s%s%s" % (N[x], N[m], 100 * sh, carea[k], np.round(p, 1).tolist(), "  PROTECT" if inbox else "", "  -> FIX" if act else ""))
print("components", nc, "small", len(small), "fixed", len(fixed), "area %.2f mm2" % sum(f[2] for f in fixed))
if a.out:
    z["l"] = L.astype(z["l"].dtype); np.savez(a.out, **z)
    json.dump(fixed, open(a.out + ".islands.json", "w"))
