"""Couple r5: bride teeth back to round 3 (owner OK'd r3 teeth; r4's teeth lost the right-hand teeth under skin, see
base/mouth_cmp.jpg). Inside the bride mouth box (head frame, world 150 mm: |x| < XB, ZA < z < ZB, front half), every
part face takes the label of the nearest r3 part face (both are 130 mm parts in the same frame; r3 teeth were a
sub-triangle decal, so this is the face-level copy of that outline; faces here are ~0.03 mm).
usage: teeth_r3.py parts_in parts_out [XB=7] [ZA=86] [ZB=93]"""
import json, sys, numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
import geo
pin, pout = Path(sys.argv[1]), Path(sys.argv[2]); pout.mkdir(exist_ok=True)
XB = float(sys.argv[3]) if len(sys.argv) > 3 else 7.0; ZA = float(sys.argv[4]) if len(sys.argv) > 4 else 86.0
ZB = float(sys.argv[5]) if len(sys.argv) > 5 else 93.0
S = 130 / 150; DZ = -0.8667
fr = json.load(open(geo.C / "r4" / "bride" / "frame.json")); o = np.array(fr["origin"]); M = np.array(fr["M"])
for nm in ("bride", "groom"):
    z = dict(np.load(pin / (nm + ".npz")))
    if nm == "bride":
        V = z["v"].astype(float); F = z["f"].astype(np.int64); c = V[F].mean(1)
        q = ((c - [0, 0, DZ]) / S - o) @ M.T + [0, 0, 100.]
        box = (np.abs(q[:, 0]) < XB) & (q[:, 2] > ZA) & (q[:, 2] < ZB) & (q[:, 1] < 4) & ~z["cap"].astype(bool)
        r3 = np.load(geo.C / "parts130_r3" / "bride.npz"); T = cKDTree(r3["v"][r3["f"]].mean(1))
        idx = np.flatnonzero(box); d, j = T.query(c[idx]); l3 = r3["l"][j]
        ok = d < 0.05; L = z["l"].copy(); before = L[idx[ok]].copy(); L[idx[ok]] = l3[ok]
        print("bride mouth box %d faces, matched %d (median %.4f mm); white %d -> %d, changed %d" % (
            len(idx), ok.sum(), np.median(d), (before == geo.WHITE).sum(), (l3[ok] == geo.WHITE).sum(), (before != l3[ok]).sum()))
        z["l"] = L; pr = z["protect"].copy(); pr[idx[ok & (l3 == geo.WHITE)]] = True   # the teeth, like r4h
        z["protect"] = pr
    np.savez(pout / (nm + ".npz"), **z)
