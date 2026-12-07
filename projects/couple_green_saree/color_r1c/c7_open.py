"""r1c whole-part 3D opening (view-free strand removal): for every colour, the parts of its regions narrower than 2*W mm
(3D distance from a face centre to the nearest face of another colour, then dilated back by W) take the neighbour
colour they share the most edges with.  Designed (protected) faces and caps never change.  Each changed piece is
listed (label, mm2, centre) so a real thin object would show up; pieces > REVIEW mm2 are printed.
usage: c7_open.py in.npz in_protect.npy out.npz out_protect.npy [W=0.15] [labels 0,1,..]"""
import sys, json
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import c4_spot as S
import r6

REVIEW = 0.3
a = sys.argv
d = S.load(a[1], a[2])
W = float(a[5]) if len(a) > 5 else 0.15
labs = [int(x) for x in a[6].split(",")] if len(a) > 6 else list(range(6))
L0 = d["l"].copy()
cen = d["v"][d["f"]].mean(1)
far = np.full(len(d["f"]), 1e9)
rep = {"W": W, "labels": {}}
for lab in labs:
    sp = {"p": cen.mean(0).tolist(), "r": 1e6, "a": lab, "w": W, "id": f"open{lab}"}
    d, info = S.op_open(d, sp, print)
    rep["labels"][lab] = info
ch = d["l"] != L0
A = S.area(d["v"], d["f"])
comp, n = r6.components(d["f"], ch)
pieces = []
for c in range(n):
    m = comp == c
    pieces.append({"from": int(np.bincount(L0[m]).argmax()), "to": int(np.bincount(d["l"][m]).argmax()),
                   "mm2": round(float(A[m].sum()), 3), "at": np.round(cen[m].mean(0), 2).tolist()})
pieces.sort(key=lambda p: -p["mm2"])
rep["pieces"] = len(pieces); rep["changed_mm2"] = round(float(A[ch].sum()), 2)
rep["review"] = [p for p in pieces if p["mm2"] > REVIEW]
S.save(a[3], a[4], d)
json.dump(rep, open(a[3] + ".json", "w"), indent=1)
print(json.dumps({k: rep[k] for k in ("W", "pieces", "changed_mm2")}), "review:", len(rep["review"]))
for p in rep["review"][:30]:
    print("  ", p)
