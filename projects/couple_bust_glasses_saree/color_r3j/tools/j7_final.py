"""Write parts/bride.npz from the last work mesh; prove no label changed within 5 mm of either eye (nearest r3i face), list what changed.
usage: j7_final.py WORK.npz R3I_bride.npz OUT.npz frames.json"""
import sys, json
import numpy as np
from scipy.spatial import cKDTree
z, r = (dict(np.load(p)) for p in sys.argv[1:3]); NM = "skin black white brown purple orange gold red".split()
def lab(d): l = d["l"].astype(np.int64).copy(); l[np.asarray(d["brush_gold"], bool)] = 6; return l
def cen(d): t = d["v"].astype(float)[d["f"].astype(np.int64)]; return t.mean(1), 0.5 * np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
L, LR = lab(z), lab(r); C, A = cen(z); CR, AR = cen(r)
l = z["l"].copy(); bg = L == 6; l[bg] = 4; out = {k: z[k] for k in ("v", "f", "cap")}; out["l"] = l; out["brush_gold"] = bg
fr = json.load(open(sys.argv[4]))["bride"]; o, R, U, N = (np.array(fr[k]) for k in ("origin", "right", "up", "normal"))
_, ix = cKDTree(CR).query(C); ch = L != LR[ix]; q = C - o; uv = np.c_[q @ R, q @ U]; front = np.abs(q @ N) < 12
# eye opening faces in r3i: white, in front, near the two eyes
qr = CR - o; ur = np.c_[qr @ R, qr @ U]; eyes = {}
for nm, c in (("her left", (5.7, 0)), ("her right", (-6.8, -0.2))):
    e = (np.linalg.norm(ur - c, axis=1) < 6.5) & np.isin(LR, (1, 2)) & (np.abs(qr @ N) < 12) & (ur[:, 1] < 2.6); d, _ = cKDTree(CR[e]).query(C[ch])
    eyes[nm] = round(float(d.min()), 2); print("eye", nm, "nearest changed face mm", eyes[nm], "eye faces", int(e.sum()))
rep = {"faces": len(L), "nearest_change_mm": eyes, "moves_mm2": {}}
for a in range(8):
    for b in range(8):
        m = ch & (LR[ix] == a) & (L == b)
        if m.any() and A[m].sum() > 0.02: rep["moves_mm2"][f"{NM[a]}->{NM[b]}"] = round(float(A[m].sum()), 2)
rep["area_r3i"] = {NM[i]: round(float(AR[LR == i].sum()), 1) for i in range(8)}; rep["area_r3j"] = {NM[i]: round(float(A[L == i].sum()), 1) for i in range(8)}
print(json.dumps(rep, indent=1)); json.dump(rep, open(sys.argv[3].replace("parts", "work").replace(".npz", "_final.json"), "w"), indent=1); np.savez(sys.argv[3], **out)
