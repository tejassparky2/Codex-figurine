"""Couple r5: copy the r5 colours (whole model in the 1/SC space; the eye stage cut triangles along the design outlines,
so relabel_parts.py's exact face match does not apply) onto the split 130 mm parts: every part face takes the label of
the nearest r5 face centroid (r5 faces are the part's triangles or pieces of them; faces at the print size are
~0.035 mm, so a face-level outline is far below the nozzle). Caps keep their colour. 'protect' = r5 prot (eyes, mouth
designs) mapped the same way, restricted to faces that look forward in the head frame (autocheck skips them).
usage: to_parts.py r5.npz parts_in parts_out"""
import json, sys, numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
import geo
S = 130.0 / 150.0; DZ = -0.8667
z = np.load(sys.argv[1]); V = z["v"].astype(float) * geo.SC * S + [0, 0, DZ]; F = z["f"].astype(np.int64)
L = z["l"]; prot = z["prot"]; T = cKDTree(V[F].mean(1))
pin, pout = Path(sys.argv[2]), Path(sys.argv[3]); pout.mkdir(exist_ok=True)
for p in sorted(pin.glob("*.npz")):
    q = dict(np.load(p)); Vp = q["v"].astype(float); Fp = q["f"].astype(np.int64); cap = q["cap"].astype(bool)
    d, j = T.query(Vp[Fp].mean(1)); ok = (d < 0.02) & ~cap
    l = q["l"].copy(); ch = int((l[ok] != L[j[ok]]).sum()); l[ok] = L[j[ok]]; q["l"] = l
    name = p.stem; fr = json.load(open(geo.C / "r4" / name / "frame.json")); o = np.array(fr["origin"]); M = np.array(fr["M"])
    Tq = ((Vp - [0, 0, DZ]) / S - o) @ M.T + [0, 0, 100.]; Tq = Tq[Fp]
    nq = np.cross(Tq[:, 1] - Tq[:, 0], Tq[:, 2] - Tq[:, 0]); front = nq[:, 1] < -0.25 * np.linalg.norm(nq, axis=1)
    pr = np.zeros(len(Fp), bool); pr[ok] = prot[j[ok]]; q["protect"] = pr & front & (Tq.mean(1)[:, 1] < 10)
    np.savez(pout / p.name, **q)
    print("%s: %d of %d faces matched (max %.4f mm), %d recoloured, protect %d" % (name, ok.sum(), len(Fp), d[ok].max(), ch, q["protect"].sum()))
