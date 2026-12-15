"""r1e debug (copied from the session scratchpad): list the beads/chains (strand_gate.chains) in the two circled boxes and render a chain map (one chain per colour) at the L shoulder top -> check/chain_map_Ltop.jpg; the R chest variant swapped the chain ids (61/81/86/100 + part 1217) and the spot (-5.5,-6,46.5).  Run from the repo root."""
import sys, numpy as np
sys.path.insert(0, "scripts"); sys.path.insert(0, "."); sys.path.insert(0, "scripts/qa")
import clay_parts as CP, strand_gate as SG
from bump_gate import bumps
P = CP.load_part("projects/krishna_flute_seated/color_r1d/work/krishna_r1d.npz"); L = P.L.astype(np.int64)
part = np.load("projects/krishna_flute_seated/color_r1d/work/d3_parts.npz")["part"]
B = bumps(P, part, L, 6)
ids = np.flatnonzero(B["is_bump"] & (B["area"] >= 0.5) & (B["area"] <= 25))
cent = B["cent"][ids]; rad = np.sqrt(B["area"][ids] / (2 * np.pi)); col = B["maj"][ids]
comp, adj = SG.chains(cent, rad)
nm = "skin black white gold yellow green".split()
for box in ([4, -12, 58, 15, 8, 74], [-10, -12, 40, 0, 0, 58]):
    b = np.array(box, float).reshape(2, 3)
    m = np.all((cent >= b[0]) & (cent <= b[1]), 1)
    print("box", box)
    for i in np.flatnonzero(m)[np.argsort(cent[m][:, 2])[::-1]]:
        sh = B["H"][ids[i]] / B["area"][ids[i]]
        print(f"  bead {i:4d} part {ids[i]:5d} chain {comp[i]:4d} {nm[col[i]]:6s} share {sh.max():.2f} r {rad[i]:.2f} at {np.round(cent[i],2).tolist()} adj {adj[i]}")
# chain map render: chain 152 -> yellow, 153 -> white, 177 -> black (others keep labels)
sys.path.insert(0, "projects/krishna_flute_seated/color_r1c"); import r, rv
from PIL import Image
z = np.load("projects/krishna_flute_seated/color_r1d/work/krishna_r1d.npz")
L2 = z["l"].astype(np.int16).copy()
for ch, lab in ((152, 4), (153, 2), (177, 1)):
    for i in np.flatnonzero(comp == ch):
        L2[part == ids[i]] = lab
lk0 = rv.Look(z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int16))
lk = rv.Look(z["v"].astype(float), z["f"].astype(np.int64), L2)
tiles = []
for y, el in ((0, 0), (-40, 10), (-70, 20)):
    p = np.array([10.0, 2.0, 65.5])
    tiles.append(rv.label(lk0.shot(p, 6.0, y, el, 600, mode="lit")[0], f"r1d yaw{y}"))
    tiles.append(rv.label(lk.shot(p, 6.0, y, el, 600, mode="lit")[0], f"chains 152 yellow 153 white 177 black yaw{y}"))
rv.grid(tiles, 2).convert("RGB").save("projects/krishna_flute_seated/color_r1e/check/chain_map_Ltop.jpg", quality=88)
