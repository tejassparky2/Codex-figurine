"""Owner-paint diff for the groom STRONG-D READY: which faces the owner repainted (his 17:45 save) vs our groom_ss.3mf,
clustered into sites; per site: faces, area (mm2, sub-triangle weights), from -> to colour (slot 2 = green below the
129.63 mm pause, black above), centroid in BUILD (print) and WORK (g_D) coords, work label mix.
usage: paint_diff.py  (reads diff_in.npz from read3mf step)  -> sites.json, changed.npy"""
import json, sys
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
H = Path(__file__).resolve().parent
d = np.load(H / "diff_in.npz")
V, F, T, WA, WB = d["V"], d["F"], d["T_ours"], d["WA"], d["WB"]
B = V @ T[:3] + T[3]
cB = B[F].mean(1)
ar = np.linalg.norm(np.cross(B[F[:, 1]] - B[F[:, 0]], B[F[:, 2]] - B[F[:, 0]]), axis=1) / 2
G = np.load(H.parent / "glasses/g_D.npz"); W_ = G["v"][G["f"]].mean(1); L = G["l"].astype(int)
assert len(G["f"]) == len(F)
PAUSE = 129.63
def cname(slot, z):
    return {0: "gold", 1: ("green" if z < PAUSE else "black"), 2: "white", 3: "skin"}[slot]
LN = ["skin", "black", "white", "gold", "green", "red"]
dw = WB - WA
chg = np.abs(dw).sum(1) / 2 > 0.02
idx = np.flatnonzero(chg)
np.save(H / "changed.npy", idx)
# components over shared vertices, then merge within 1.5 mm
n = len(idx)
rows = np.repeat(np.arange(n), 3); cols = F[idx].ravel()
M = sparse.csr_matrix((np.ones(3 * n), (rows, cols)), shape=(n, len(V)))
A = (M @ M.T) > 0
nc, lab = connected_components(A, directed=False)
cen = np.array([cB[idx[lab == k]].mean(0) for k in range(nc)])
pairs = cKDTree(cen).query_pairs(1.5, output_type="ndarray")
if len(pairs):
    G2 = sparse.csr_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(nc, nc))
    _, lab2 = connected_components(G2, directed=False)
else:
    lab2 = np.arange(nc)
site = lab2[lab]
sites = []
for s in np.unique(site):
    m = idx[site == s]
    a = float((ar[m] * np.abs(dw[m]).sum(1) / 2).sum())
    lost = (np.clip(-dw[m], 0, None) * ar[m, None]).sum(0); got = (np.clip(dw[m], 0, None) * ar[m, None]).sum(0)
    z = float(cB[m, 2].mean())
    fr = cname(int(lost.argmax()), z); to = cname(int(got.argmax()), z)
    labs = np.bincount(L[m], minlength=6)
    sites.append({"faces": int(len(m)), "area_mm2": round(a, 2), "from": fr, "to": to,
                  "from_slots_mm2": np.round(lost, 2).tolist(), "to_slots_mm2": np.round(got, 2).tolist(),
                  "build": np.round(cB[m].mean(0), 2).tolist(), "work": np.round(W_[m].mean(0), 2).tolist(),
                  "work_lo": np.round(W_[m].min(0), 1).tolist(), "work_hi": np.round(W_[m].max(0), 1).tolist(),
                  "work_labels": {LN[i]: int(c) for i, c in enumerate(labs) if c}})
sites.sort(key=lambda s: -s["area_mm2"])
json.dump(sites, open(H / "sites.json", "w"), indent=1)
tot = sum(s["area_mm2"] for s in sites)
print(f"changed faces {len(idx):,}, sites {len(sites)}, area {tot:.1f} mm2")
for i, s in enumerate(sites):
    if i < 40:
        print(f"{i:2d} {s['area_mm2']:7.2f} mm2 {s['faces']:6d} f  {s['from']:>5s} -> {s['to']:<5s} work {s['work']} "
              f"z-build {s['build'][2]:.1f}  labels {s['work_labels']}")
