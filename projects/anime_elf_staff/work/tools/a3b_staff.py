"""A3b staff: ribbon strip -> RED by shape. Gold faces of the Tripo top (kind 0/9) beside the rod (r > 2.3 mm) below
the collar knob (t < T_RIB, conforming plane cut there) = the ribbon strip; the collar knob with rings above stays gold.
in staff_a3_col.npz -> staff_a3b_col.npz, a3b_staff.json"""
import sys, json, numpy as np
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from pipeline import conforming_cut as CC
T_RIB = float(sys.argv[1]) if len(sys.argv) > 1 else 53.8
z = np.load("staff_a3_col.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
K = z["kind"].astype(np.int64); RGB, PAR = z["rgb"], z["parent"]
G = json.load(open("a2c_frame.json")); m, d = np.array(G["m"]), np.array(G["d"])
tv = (V - m) @ d; rvv = np.linalg.norm((V - m) - np.outer(tv, d), axis=1)
sv = np.where((rvv > 2.0) & (np.abs(tv - T_RIB) < 3.0), tv - T_RIB, np.nan)
pid = np.arange(len(F)); V, F, arrs, ncut = CC.split(V, F, sv, [L, K, pid]); L, K, pid = arrs; RGB, PAR = RGB[pid], PAR[pid]
c = V[F].mean(1); t = (c - m) @ d; r = np.linalg.norm((c - m) - np.outer(t, d), axis=1)
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
rib = (L == 3) & np.isin(K, [0, 9]) & (t < T_RIB) & (r > 2.3)
L[rib] = 5
spec = {}
for nm, mm in (("rod t>t_gold (red)", (K == 7) & (t > G["t_gold"])), ("bottom tip t<t_gold (gold)", t < G["t_gold"]),
               ("collar ring kind 8 (red)", K == 8), ("ribbon kind 1/4 + strip (red)", np.isin(K, [1, 4]) | rib),
               ("crescent kind 2/3 (gold)", np.isin(K, [2, 3])), ("top kind 0 t>=T_RIB (gold knob/bezel + red orb)", (K == 0) & (t >= T_RIB))):
    spec[nm] = {("red" if q == 5 else "gold" if q == 3 else str(q)): round(float(ar[mm & (L == q)].sum()), 1) for q in np.unique(L[mm])}
info = dict(t_rib=T_RIB, cut_faces=int(ncut), ribbon_strip_mm2=round(float(ar[rib].sum()), 1),
            red=round(float(ar[L == 5].sum()), 1), gold=round(float(ar[L == 3].sum()), 1), spec=spec, labels=np.unique(L).tolist())
print(json.dumps(info, indent=1))
np.savez("staff_a3b_col.npz", v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.int16), rgb=RGB, parent=PAR, kind=K.astype(np.int8))
json.dump(info, open("a3b_staff.json", "w"), indent=1)
