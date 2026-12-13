"""Compare autocheck findings r1j (j2) vs r1l: totals, >= 0.5 mm2, undeclared, and findings near the brow / eye boxes."""
import sys, json
import numpy as np
sys.path.insert(0, '.')
import k_common as kc
from scipy.spatial import cKDTree
R = kc.WORK.parent.parent
out = {}
for who in ("groom", "bride"):
    z = np.load(kc.WORK / f"{who}_li.npz"); kind = np.load(kc.WORK / f"{who}_li_box.npy")
    C = z["v"][z["f"][kind > 0]].mean(1); tr = cKDTree(C)
    row = {}
    for tag, p in (("r1j_j2", R / f"color_r1j/check/leaks_{who}_j2/autocheck.json"), ("r1li", kc.WORK.parent / f"check/leaks_{who}_li/autocheck.json")):
        d = json.load(open(p))["rounds"][-1]
        L = d if isinstance(d, list) else d.get("findings", [])
        at = np.array([f["at"] for f in L]); ar = np.array([f["area_mm2"] for f in L])
        und = sum(1 for f in L if not f.get("declared", True) or "undeclared" in f.get("note", ""))
        near = tr.query(at)[0] < 0.3 if len(at) else np.zeros(0, bool)
        row[tag] = dict(findings=len(L), ge05=int((ar >= 0.5).sum()), in_boxes=int(near.sum()),
                        in_boxes_mm2=round(float(ar[near].sum()), 4), in_boxes_ge05=int((ar[near] >= 0.5).sum()),
                        in_boxes_kinds=sorted({f["kind"] for f, n in zip(L, near) if n}))
    out[who] = row; print(who, json.dumps(row))
json.dump(out, open(kc.WORK.parent / "check/ac_compare_li.json", "w"), indent=1)
