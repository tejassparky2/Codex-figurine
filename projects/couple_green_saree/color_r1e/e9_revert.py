"""r1e E9: local revert to the r1d labels in a ball (an unintended side effect of an earlier r1e step).
Used once: bride, the red|green line under the mala at part (20.86, -17.71, 152.02): E5's hem balls ('open red 0.2')
removed the thin red between the green pallu edge and the gold mala, so the gate's autocheck saw a 0.503 mm2 green
strand against gold from a+90 (r1d: 0.13-0.17 mm2 against red).  Faces of IN within R mm of P take the label of the
containing face of REF (point-in-triangle nearest, r1e.transfer); nothing else changes.
usage: e9_revert.py IN.npz REF.npz OUT.npz X Y Z R      (part frame)"""
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1e  # noqa
a, b, out = sys.argv[1:4]; P = np.array([float(x) for x in sys.argv[4:7]]); R = float(sys.argv[7])
z = dict(np.load(a)); r = np.load(b)
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
SV, SF, SL = r["v"].astype(float), r["f"].astype(np.int64), r["l"].astype(np.int64)
sel = np.linalg.norm(V[F].mean(1) - P, axis=1) < R
ssel = np.linalg.norm(SV[SF].mean(1) - P, axis=1) < R + 1.0
si = np.flatnonzero(ssel)
new = r1e.transfer(SV, SF[si], SL[si], V, F, sel=sel)
A = r1e.areas(V, F); L0 = L.copy(); L[sel] = new[sel]
ch = sel & (L != L0)
info = {"faces_in_ball": int(sel.sum()), "changed_mm2": round(float(A[ch].sum()), 4),
        "moves": {f"{i}->{j}": round(float(A[ch & (L0 == i) & (L == j)].sum()), 4) for i in range(6) for j in range(6)
                  if (ch & (L0 == i) & (L == j)).any()}}
z["l"] = L.astype(np.int16); np.savez(out, **z)
json.dump(info, open(out + ".json", "w"), indent=1); print(json.dumps(info))
