"""A18 (owner 2026-12-10: "Customer wants red on button can make it white will paint red", then "3 buttons"):
three sculpted buttons print WHITE (owner hand-paints them red):
 - shoulder button: the a5 region (r < 2.25 about the a5 axis, already cut along r = R by a5_button.py) -> labels only;
 - collar gem + cuff gem (were label 5 red = a 5th colour on a 4-head figure): conforming cut |(p-C) x N| = R at the
   dome foot (radial wmax profile flattens: collar 1.3, cuff 1.2 mm), dome r < R, w > -WMIN -> white.
Prints per-button faces/mm2, edges != 2, small islands near each button before/after.
usage (cwd work/): a18_button_white.py in.npz out.npz"""
import sys, sys as _s, json, numpy as np
from pathlib import Path
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT))
from pipeline import conforming_cut as CC
IN, OUT = sys.argv[1], sys.argv[2]
def unit(n): n = np.array(n, float); return n / np.linalg.norm(n)
BTN = dict(shoulder=dict(C=[16.111, -2.195, 76.038], N=unit([0.987, 0.025, 0.159]), R=2.25, WMIN=2.0, cut=False),
           collar=dict(C=[-0.970, -5.996, 81.510], N=unit([-0.447, -0.889, 0.100]), R=1.35, WMIN=1.2, cut=True),
           cuff=dict(C=[1.764, -23.338, 73.106], N=unit([0.206, -0.978, -0.026]), R=1.25, WMIN=1.0, cut=True))
z = dict(np.load(IN)); V = z["v"].astype(float); F = z["f"].astype(np.int64); L0in = z["l"].astype(np.int16)
nF0 = len(F); pid = np.arange(nF0); L = L0in.copy()
def loc(p, b):
    q = p - np.array(b["C"]); w = q @ b["N"]; return np.linalg.norm(q - np.outer(w, b["N"]), axis=1), w
for k, b in BTN.items():
    if not b["cut"]: continue
    r, w = loc(V, b)
    s = np.where((r < b["R"] + 0.8) & (w > -b["WMIN"] - 0.5) & (w < 0.5), r - b["R"], np.nan)
    V, F, (L, pid), n = CC.split(V, F, s, [L, pid]); b["cut_faces"] = int(n)
L_before = L.copy()                                   # labels on the cut mesh, before the change
c = V[F].mean(1); ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
info = {}; allm = np.zeros(len(F), bool)
for k, b in BTN.items():
    r, w = loc(c, b); m = (r < b["R"]) & (w > -b["WMIN"]) & (w < 0.5); allm |= m
    b["mask"] = m
    info[k] = dict(C=b["C"], N=b["N"].round(3).tolist(), R=b["R"], faces=int(m.sum()), mm2=round(float(ar[m].sum()), 3),
                   from_mm2={str(l): round(float(ar[m & (L_before == l)].sum()), 3) for l in np.unique(L_before[m])},
                   cut_faces=b.get("cut_faces", 0))
    L[m] = 2
chg = L != L_before
def edges_not2(F):
    E = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, cnt = np.unique(E, axis=0, return_counts=True)
    return int((cnt != 2).sum())
def small_islands(Lx, near, inner):
    idx = np.where(near)[0]; sub = F[idx]
    E = np.sort(np.r_[sub[:, [0, 1]], sub[:, [1, 2]], sub[:, [2, 0]]], 1); fi = np.tile(np.arange(len(idx)), 3)
    key = E[:, 0] * (len(V) + 1) + E[:, 1]; o = np.argsort(key); key = key[o]; fi = fi[o]; s = key[1:] == key[:-1]
    a, bb = fi[:-1][s], fi[1:][s]; ok = Lx[idx][a] == Lx[idx][bb]
    n, comp = connected_components(coo_matrix((np.ones(ok.sum()), (a[ok], bb[ok])), shape=(len(idx),) * 2), directed=False)
    out = []
    for kk in range(n):
        mm = comp == kk; A = float(ar[idx][mm].sum())
        if A < 0.5 and inner[idx][mm].any(): out.append((int(Lx[idx][mm][0]), int(mm.sum()), round(A, 3)))
    return sorted(out)
for k, b in BTN.items():
    d = np.linalg.norm(c - np.array(b["C"]), axis=1)
    s0 = small_islands(L_before, d < 7, d < 4); s1 = small_islands(L, d < 7, d < 4)
    info[k].update(small_islands_before=s0, small_islands_after=s1, new_small=[x for x in s1 if x not in s0])
info["total"] = dict(changed_faces=int(chg.sum()), changed_mm2=round(float(ar[chg].sum()), 3),
                     changed_outside_buttons=int((chg & ~allm).sum()), hand_paint_mm2=round(float(ar[allm].sum()), 3),
                     faces_in=nF0, faces_out=len(F), edges_not2_in=edges_not2(z["f"].astype(np.int64)), edges_not2_out=edges_not2(F),
                     label_counts_out=np.bincount(L, minlength=6).tolist(), red5_left_mm2=round(float(ar[L == 5].sum()), 3))
print(json.dumps(info, indent=1))
out = {k: z[k] for k in z}
for k in z:
    if k not in ("v", "f", "l") and len(z[k]) == nF0: out[k] = z[k][pid]
out.update(v=V.astype(z["v"].dtype), f=F.astype(z["f"].dtype), l=L.astype(z["l"].dtype), parent_a17f=pid.astype(np.int32))
np.savez(OUT, **out); json.dump(info, open("a18_button.json", "w"), indent=1)
