"""r1e E7: bride nath gold = the added nath BODY exactly (BRIEF fault 7).
The nath is designed geometry (color_r1/s0_nath.py v2, `color_r1/work/nath_v2.npz`: union mesh with a per-face `nath`
flag, in the whole-couple frame = the r1d WORKING frame of the bride part, checked: bboxes agree to 0.05 mm).
Every face of the final in a box round the nose takes the nath flag of the containing face of nath_v2 (point-in-triangle
nearest, r1e.transfer); nath faces -> gold, non-nath gold faces in the box -> skin (the jagged gold that sat on the
cheek / nostril).  The colour edge is then the union seam itself.  usage: e7_nath.py in.npz out.npz"""
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1e  # noqa
GOLD, SKIN = 3, 0
n = np.load(os.path.join(r1e.R1D, "..", "color_r1", "work", "nath_v2.npz"))
SV, SF, flag = n["v"].astype(float), n["f"].astype(np.int64), n["nath"].astype(bool)
z = r1e.load(sys.argv[1], "bride"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
C = V[F].mean(1)
NC = SV[SF[flag]].mean(1)
lo, hi = NC.min(0) - 1.5, NC.max(0) + 1.5
box = ((C > lo) & (C < hi)).all(1)
sbox = ((SV[SF].mean(1) > lo - 1) & (SV[SF].mean(1) < hi + 1)).all(1)
si = np.flatnonzero(sbox)
nath = np.zeros(len(F), bool)
nath[box] = r1e.transfer(SV, SF[si], flag[si], V, F, sel=box)[box]
A = r1e.areas(V, F); L0 = L.copy()
L[nath] = GOLD
L[box & ~nath & (L0 == GOLD)] = SKIN
info = {"box_faces": int(box.sum()), "nath_faces": int(nath.sum()), "nath_mm2": round(float(A[nath].sum()), 3),
        "src_nath_mm2": round(float(r1e.areas(SV, SF)[flag].sum()), 3),
        "gold_before_box_mm2": round(float(A[box & (L0 == GOLD)].sum()), 3),
        "skin_to_gold_mm2": round(float(A[nath & (L0 != GOLD)].sum()), 3),
        "gold_to_skin_mm2": round(float(A[box & ~nath & (L0 == GOLD)].sum()), 3),
        "from_labels_on_nath": {int(k): round(float(A[nath & (L0 == k)].sum()), 3) for k in np.unique(L0[nath])}}
z["l"] = L.astype(np.int16); r1e.save(sys.argv[2], z, "bride")
np.save(sys.argv[2].replace(".npz", "_nath.npy"), nath)
json.dump(info, open(sys.argv[2] + ".json", "w"), indent=1); print(json.dumps(info))
