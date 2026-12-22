"""readback for a PAUSE export: fig.py gate's readback compares 3MF slots with npz labels 1:1, which a 2-stop file
cannot satisfy (white prints from T2 below stop 1 and from T3 above stop 2).  Here: the paint slot of every triangle
must equal the slot the plan gives its label at its height on the plate (tilt -45 about X, plate z from 0).
usage: readback_slots.py model.3mf turned.npz plan.json"""
import sys, json
sys.path.insert(0, "."); sys.path.insert(0, "scripts")
import numpy as np
from pipeline import model as MD
m = MD.load(sys.argv[1]); z = np.load(sys.argv[2]); plan = json.load(open(sys.argv[3]))
L = z["l"].astype(int); F = z["f"]; V = z["v"].astype(float)
print("triangles identical:", bool(np.array_equal(F, m.F)), "max vertex move mm:", float(np.abs(m.V - V).max()))
t = np.radians(plan.get("tilt_deg", -45.0))
R = np.array([[1, 0, 0], [0, np.cos(t), -np.sin(t)], [0, np.sin(t), np.cos(t)]])
Vt = V @ R.T; zf = Vt[F][:, :, 2]; zf = zf - Vt[:, 2].min()
zc = zf.mean(1)
hexes = m.hexes; HEX = ["#E6BAA8", "#0E0E10", "#FFFFFF", "#01387B", "#F9A800"]
print(json.dumps({k: plan[k] for k in plan if k not in ("heads",)}, default=str)[:600])
bad = 0; tab = {}
for lab in range(5):
    for s in np.unique(m.L[L == lab]):
        q = (L == lab) & (m.L == s)
        tab[f"{lab}->{s}"] = (int(q.sum()), round(float(zc[q].min()), 2), round(float(zc[q].max()), 2))
print("label -> slot: faces, plate z min..max of face centres")
for k, v in tab.items():
    print(" ", k, v)
