"""Glue fit (RULES 5.14, scripts/qa/glue_fit.py FAILED r2: overlap 2.01 mm3, her palm up to 1.67 mm inside his chest).
Fix that worked on couple_green_saree (4.25 -> 0.08 mm3): bride = bride MINUS groom with the groom's glue caps recessed
0.04 mm (couple_green_saree/color_v8/ready/carve.py), largest body kept.  Gold labels ride through the boolean (label 6),
then -> purple + 'brush_gold'.
usage: s7_fit.py PARTS_DIR"""
import sys, subprocess, json; sys.path.insert(0, "scripts")
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
D = sys.argv[1]; W = D.replace("parts", "work")
g = dict(np.load(f"{D}/groom.npz")); b = dict(np.load(f"{D}/bride.npz"))
V = g["v"].copy(); F = g["f"].astype(np.int64); cap = g["cap"].astype(bool)
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); vn = np.zeros_like(V)
for k in range(3): np.add.at(vn, F[cap, k], fn[cap])
cv = np.unique(F[cap]); nn = np.linalg.norm(vn[cv], axis=1, keepdims=True); V[cv] -= 0.04 * vn[cv] / np.maximum(nn, 1e-12)
np.savez(f"{W}/groom_recessed.npz", v=V, f=F, l=g["l"], cap=cap)
bl = b["l"].copy(); bl[b["brush_gold"]] = 6; np.savez(f"{W}/bride_gold.npz", v=b["v"], f=b["f"], l=bl, cap=b["cap"])
np.savez(f"{W}/bride_prefit.npz", **b)
r = subprocess.run([sys.executable, "projects/couple_green_saree/color_v8/ready/carve.py", f"{W}/bride_gold.npz", f"{W}/groom_recessed.npz", f"{W}/bride_carved.npz"],
                   capture_output=True, text=True); print(r.stdout.strip()[-600:], r.stderr.strip()[-400:])
z = dict(np.load(f"{W}/bride_carved.npz")); F2 = z["f"].astype(np.int64); nv = len(z["v"])
e = np.r_[F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]]
n, cp = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv)), directed=False)
fc = cp[F2[:, 0]]; keep = fc == np.argmax(np.bincount(fc)); print("bodies", n if False else len(np.unique(fc)), "kept faces", keep.sum(), "of", len(F2))
used = np.unique(F2[keep]); rm = -np.ones(nv, np.int64); rm[used] = np.arange(len(used))
L = z["l"][keep]; out = {"v": z["v"][used], "f": rm[F2[keep]].astype(np.int32), "cap": z["cap"][keep], "brush_gold": L == 6}
L = L.copy(); L[L == 6] = 4; out["l"] = L; np.savez(f"{D}/bride.npz", **out); print("bride refit saved", len(out["f"]), "faces")
