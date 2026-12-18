"""Flat cover strips (owner 2026-12-19: "Make flats only let me bend curve after print but no support"). The curved
covers printed rough (0.9 mm curved strip, supports) and the A1 white did not match. Flat stadium strips print with no
supports on the U1 with the figure's own spools (Silk Gold #EFC13A, Pure White); he warms and bends them on the wrist.
Lengths from the curved covers (outer area / (2W+2T): gold ~12 mm, white ~28 mm) + spare to trim; two of each."""
import sys, numpy as np, manifold3d as m3
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts")); import mesh3mf
W, T = 3.6, 0.8
def strip(L):
    cs = m3.CrossSection.square([L - W, W]).translate([-(L - W) / 2, -W / 2]) + m3.CrossSection.circle(W / 2, 64).translate([-(L - W) / 2, 0]) \
         + m3.CrossSection.circle(W / 2, 64).translate([(L - W) / 2, 0])
    m = cs.extrude(T).to_mesh(); return np.asarray(m.vert_properties)[:, :3].astype(float), np.asarray(m.tri_verts).astype(np.int64)
items = [("gold", 22.0, 0), ("gold", 22.0, 0), ("white", 36.0, 1), ("white", 36.0, 1)]
objs, off, y = [], [], 0.0
V = []; F = []; P = []; n = 0
for k, (nm, L, slot) in enumerate(items):
    v, f = strip(L); v = v + [0, y, 0]; y += W + 5
    V.append(v); F.append(f + n); n += len(v); P += ["" if slot == 0 else mesh3mf.PAINT_CODES[1]] * len(f)
    print(nm, L, "x", W, "x", T, "mm")
V = np.vstack(V); F = np.vstack(F); V -= [V[:, 0].min(), V[:, 1].min(), 0]
mesh3mf.write_bambu_project(sys.argv[1], [(V, F, P)], ["#EFC13A", "#FFFFFF"], name="SareeCouple-FlatCovers")
