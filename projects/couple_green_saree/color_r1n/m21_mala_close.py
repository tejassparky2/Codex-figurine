"""groom mala: autocheck (color_r1/leaks.py) flags 29 thin white 'strands' between the bead strands (li 0, g9 29;
a white gap < ~0.45 mm cannot print cleanly with a 0.4 mm nozzle anyway).  Morphological CLOSING of the gold in the
mala zone on face centroids (dilate R, erode R): white faces inside the closed set -> gold.  usage: m21_mala_close.py IN OUT"""
import sys, os, json
import numpy as np
from scipy.spatial import cKDTree
import m_common as mc
import m_cut as mk
R = float(os.environ.get("R", 0.22))
tin, tout = sys.argv[1:3]
z, m = mc.load_m("groom", tin); V, F, L = z["V"], z["f"], z["l"].copy(); C = V[F].mean(1)
dg = mk.face_dist(C, C[L == mc.GREEN], 1.01)
zone = (C[:, 2] > 112) & (C[:, 2] < 178) & (C[:, 0] > -26) & (C[:, 0] < 10) & ~(dg <= 1.0) & ~m["frame"] & ~m["protect"]
box = np.flatnonzero((C[:, 2] > 110) & (C[:, 2] < 180) & (C[:, 0] > -28) & (C[:, 0] < 12))
gold = box[L[box] == mc.GOLD]
d_g, _ = cKDTree(C[gold]).query(C[box], distance_upper_bound=R + 1e-3)
dil = np.isfinite(d_g) & (d_g <= R)
comp = box[~dil]
d_c, _ = cKDTree(C[comp]).query(C[box], distance_upper_bound=R + 1e-3)
closed = dil & ~(np.isfinite(d_c) & (d_c <= R))
f = box[closed & (L[box] == mc.WHITE) & zone[box]]
_, ar = mc.r6.normals(V, F)
L[f] = mc.GOLD
L2 = mc.r6.clean_specks(V, F, L, zone & np.isin(L, [mc.GOLD, mc.WHITE]), [mc.GOLD, mc.WHITE], 0.05, keep=z["cap"], log=lambda *x: None)
info = dict(R=R, white_to_gold_mm2=round(float(ar[f].sum()), 3), specks_mm2=round(float(ar[L2 != L].sum()), 3))
z["l"] = L2; mc.save_m("groom", tout, z, m)
print(json.dumps(info)); json.dump(info, open(mc.CHK / f"m21_close_{tout}.json", "w"))
