"""r1d G4 (used): bride bangles -- the gold / green band edges moved onto the SCULPTED grooves between the rings by the
family r14 crease snap (min-cut, cost low in concave creases, sub-triangle smooth), per wrist ball; then skin slivers
between rings inside the stack -> the ring colour, small specks merged.  The band ORDER stays the texture's (gold /
green / gold / green / gold as in the art, checked on the renders).
usage: g4_snap.py in.npz in_prot.npy out.npz   [env R1 R2 EPS]"""
import sys, os, json
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1d  # noqa
sys.path.insert(0, str(r1d.ROOT / "projects/family_70th_birthday/color_r14"))
import snap as SNAP  # noqa

WRISTS = {"right": [15.0, -31.0, 114.0], "left": [-1.0, -25.5, 112.5]}
R_BALL = 7.0
R1 = float(os.environ.get("R1", 0.6)); R2 = float(os.environ.get("R2", 0.3)); EPS = float(os.environ.get("EPS", 0.1))
z = dict(np.load(sys.argv[1]))
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
cap = z["cap"].astype(bool); src = z["src"].astype(np.int64); prot = np.load(sys.argv[2]).astype(bool)
L0n = len(F)
info = {}
for name, ctr in WRISTS.items():
    for rr, ee in ((R1, EPS), (R2, EPS)):
        C = V[F].mean(1)
        ball = np.linalg.norm(C - ctr, axis=1) < R_BALL
        region = ball & np.isin(L, [3, 4]) & ~cap
        fixed = prot & region
        inA = L == 3
        V, F, L, arrs, inA = SNAP.snap(V, F, L, inA, region, fixed, [cap, src, prot], R=rr, eps=ee, smooth_it=4)
        region, fixed, cap, src, prot = arrs
        L = L.copy(); L[region & inA] = 3; L[region & ~inA] = 4
info["faces"] = len(F)
np.savez(sys.argv[3], v=V, f=F.astype(np.int32), l=L.astype(np.int16), cap=cap, src=src)
np.save(sys.argv[3].replace(".npz", "_prot.npy"), prot)
json.dump(info, open(sys.argv[3] + ".json", "w"))
print(info)
