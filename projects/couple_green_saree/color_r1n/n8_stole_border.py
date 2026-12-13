"""r1n: undo n2c gold -> white changes on the STOLE's gold border (designed flat gold, clay_check counted pieces < 15 mm2
in one view as patches): faces white now, gold in r1m (nearest r1m centroid), within GR mm of green -> gold again;
faces within 2 mm of the O4 fleck (-16.1, 0.1, 167.8) stay white.  usage: n8_stole_border.py IN OUT"""
import sys, os, json
import numpy as np
from scipy.spatial import cKDTree
import m_common as mc
import m_cut as mk
GR = float(os.environ.get("GR", 3.0))
tin, tout = sys.argv[1:3]
z0, _ = mc.load_m("groom", "m"); z, m = mc.load_m("groom", tin)
V, F, L = z["V"], z["f"], z["l"].copy(); C = V[F].mean(1); _, ar = mc.r6.normals(V, F)
C0 = z0["V"][z0["f"]].mean(1); _, j = cKDTree(C0).query(C); was = z0["l"][j]
dg, _ = cKDTree(C[L == mc.GREEN]).query(C, distance_upper_bound=GR)
o4 = np.linalg.norm(C - np.array([-16.1, 0.1, 167.8]), axis=1) < 2.0
sel = (L == mc.WHITE) & (was == mc.GOLD) & np.isfinite(dg) & ~o4 & (C[:, 2] > 130)
L[sel] = mc.GOLD; z["l"] = L
info = dict(GR=GR, to_gold_mm2=round(float(ar[sel].sum()), 3), faces=int(sel.sum()))
op, nm = mk.topo_check(F); info.update(open=op, nonman=nm)
mc.save_m("groom", tout, z, m); print(json.dumps(info)); json.dump(info, open(mc.CHK / f"n8_{tout}.json", "w"))
