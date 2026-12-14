"""color_v8 s4b: BLACK specks above the eyes (brow zones, head-frame v 0.9..4.0, |u| 1..8.5): edge-connected black
components < MAXA mm2 that do not reach the zone border -> skin (her brow tail-end speck).  Nothing else changes.
usage: s4b_brow_specks.py in.npz out.npz [who] [MAXA]"""
import sys, json
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import v8
z = dict(np.load(sys.argv[1])); WHO = sys.argv[3] if len(sys.argv) > 3 else "bride"
MAXA = float(sys.argv[4]) if len(sys.argv) > 4 else 0.03
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].copy(); per = z["person"]
c = V[F].mean(1); ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
o, R, U, N, D = v8.frame(WHO); pid = {"groom": 0, "bride": 1}[WHO]
q = c - o; u, v, n = q @ R, q @ U, q @ N
zone = (per == pid) & (v > 0.9) & (v < 4.0) & (np.abs(u) > 1.0) & (np.abs(u) < 8.5) & (n > -3.0)
idx = np.flatnonzero(zone); Fz = F[idx]
E = np.sort(np.stack([Fz[:, [0, 1]], Fz[:, [1, 2]], Fz[:, [2, 0]]], 1).reshape(-1, 2), 1)
fi = np.repeat(np.arange(len(idx)), 3); key = E[:, 0] * (len(V) + 1) + E[:, 1]
o_ = np.argsort(key); ks = key[o_]; same = ks[1:] == ks[:-1]
a, b = fi[o_][:-1][same], fi[o_][1:][same]
bk = L[idx] == v8.BLACK; both = bk[a] & bk[b]
g = coo_matrix((np.ones(both.sum()), (a[both], b[both])), shape=(len(idx), len(idx)))
nc, lab = connected_components(g, directed=False); lab = np.where(bk, lab, -1)
uk, kc = np.unique(key, return_counts=True); open_e = np.isin(key, uk[kc == 1]).reshape(-1, 3).any(1)
bad = set(np.unique(lab[open_e & bk]).tolist())
aa = np.bincount(lab[bk], weights=ar[idx][bk], minlength=nc)
isl = [i for i in range(nc) if 0 < aa[i] < MAXA and i not in bad]
m = np.isin(lab, isl) & bk
L[idx[m]] = v8.SKIN
cen = [np.round([float(u[idx][lab == i].mean()), float(v[idx][lab == i].mean())], 2).tolist() for i in isl]
rep = dict(who=WHO, specks=len(isl), to_skin_mm2=round(float(ar[idx[m]].sum()), 4),
           areas=[round(float(aa[i]), 4) for i in isl], uv=cen)
print(rep); z["l"] = L; np.savez(sys.argv[2], **z); json.dump(rep, open(H / "work/s4b_brow_specks.json", "w"), indent=1)
