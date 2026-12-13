"""groom forehead: m8 (crease watershed) also grew black chips under the lock tips (the undercut below a raised lock
reads as hair step; renders/m6_groom_m_locks.jpg, li had clean tips).  Keep m8's black -> skin moves, revert its
skin -> black moves on the forehead (b > 1.5, |a| < 9, not brows) to the li parent label.  Parent = the li face that
contains the m face centroid (m faces subdivide li faces, old vertices kept).  usage: m15_revert.py IN OUT"""
import sys, json
import numpy as np
from scipy.spatial import cKDTree
import m_common as mc
from m_common import hc
IN, OUT = sys.argv[1], sys.argv[2]
z0, _ = mc.load_li("groom"); z1, m1 = mc.load_m("groom", IN)
V0, F0, L0 = z0["V"], z0["f"], z0["l"]; V1, F1, L1 = z1["V"], z1["f"], z1["l"].copy()
C1 = V1[F1].mean(1); a, b, h = hc.abh("groom", C1)
brow = (L1 == mc.BLACK) & (np.abs(a) < 9.0) & (b > 0.6) & (b < 5.0) & (h > -4.0)
import os
BB = float(os.environ.get("BROW_B", 3.8))   # brow pads end below BB (lock tips reach b 4-5.5: the brow box hid them)
reg = (b > 1.5) & (np.abs(a) < 9.0) & (h > -6.0) & ~(brow & (b < BB)) & (L1 == mc.BLACK) & ~m1["frame"] & ~m1["eye"]
idx = np.flatnonzero(reg)
C0 = V0[F0].mean(1); tr = cKDTree(C0)
_, nn = tr.query(C1[idx], k=12)
par = np.full(len(idx), -1)
for k in range(12):
    t = nn[:, k]; A, B, C = V0[F0[t, 0]], V0[F0[t, 1]], V0[F0[t, 2]]
    P = C1[idx]; v0, v1, v2 = B - A, C - A, P - A
    d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
    den = d00 * d11 - d01 ** 2 + 1e-30; vv = (d11 * d20 - d01 * d21) / den; ww = (d00 * d21 - d01 * d20) / den; uu = 1 - vv - ww
    n = np.cross(v0, v1); dist = np.abs((v2 * n).sum(1)) / (np.linalg.norm(n, axis=1) + 1e-30)
    inside = (uu > -1e-4) & (vv > -1e-4) & (ww > -1e-4) & (dist < 1e-3) & (par < 0)
    par[inside] = t[inside]
miss = par < 0; par[miss] = nn[miss, 0]
back = L0[par] == mc.SKIN
L1[idx[back]] = mc.SKIN
_, ar = mc.r6.normals(V1, F1)
hz = (b > 1.5) & (np.abs(a) < 12) & (h > -10) & np.isin(L1, [mc.SKIN, mc.BLACK]) & ~brow & ~m1["eye"] & ~m1["frame"] & ~m1["protect"]
L2 = mc.r6.clean_specks(V1, F1, L1, hz, [mc.SKIN, mc.BLACK], 0.05, keep=z1["cap"], log=lambda *x: None)
bb = b[idx[back]]; print("reverted b range", np.round(np.percentile(bb, [0, 5, 50, 95, 100]), 2) if len(bb) else None)
info = dict(reverted_mm2=round(float(ar[idx[back]].sum()), 3), parent_miss=int(miss.sum()), specks_mm2=round(float(ar[L2 != L1].sum()), 3))
z1["l"] = L2; mc.save_m("groom", OUT, z1, m1)
print(json.dumps(info)); json.dump(info, open(mc.CHK / f"m15_revert_{OUT}.json", "w"))
