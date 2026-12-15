"""r9: the colours of r8 stay where they were.  A face that changed part in r9 can show another colour than in r8 (r7_post
recolours skin/red slivers on part 1 and stray black on the saint by the part they are on).  For every outer face in the loop
zone whose r9 colour differs from the r8 colour at the same place (the r8 outer triangle under the face centre, trimesh closest point, within 0.05 mm;
v1 took the nearest r8 face CENTRE: wrong colour for faces cut by the new joint next to a colour edge), take the r8 colour
when the part can print it there: saint = skin/orange/red/white, black only at z 44-68 (the loops' black head);
part 1 = black/orange/brown.  Reports what is left (a colour the part cannot print).
usage: r9_keep_look.py R8_SAINT R8_PART1 R9_SAINT R9_PART1   (R9 files are rewritten)"""
import sys, json, os
import numpy as np
from scipy.spatial import cKDTree
sys.path[:0] = ["../../../../scripts"]; import meshops, pal
def load(p):
    z = dict(np.load(p)); F = z["f"].astype(np.int64); c = z["v"][F].mean(1); cap = z["cap"].astype(bool) | z["newcap"].astype(bool)
    return z, c, cap, meshops.face_areas(z["v"], F)
r8 = [load(p) for p in sys.argv[1:3]]
import trimesh
V8 = np.vstack([z["v"] for z, _, _, _ in r8]); off = len(r8[0][0]["v"])
F8 = np.vstack([r8[0][0]["f"].astype(np.int64)[~r8[0][2]], r8[1][0]["f"].astype(np.int64)[~r8[1][2]] + off])
L8 = np.concatenate([z["l"].astype(np.int64)[~cap] for z, _, cap, _ in r8]); C8 = V8[F8].mean(1)
zone8 = (np.abs(C8[:, 0]) < 54) & (C8[:, 2] > 38) & (C8[:, 2] < 75); L8 = L8[zone8]
pq = trimesh.proximity.ProximityQuery(trimesh.Trimesh(V8, F8[zone8], process=False))
rep = {}
for p, name in zip(sys.argv[3:5], ("saint", "part1")):
    z, c, cap, ar = load(p); L = z["l"].astype(np.int64)
    m = np.flatnonzero(~cap & (np.abs(c[:, 0]) <= 52) & (c[:, 2] >= 40) & (c[:, 2] <= 73))
    _, d, j = pq.on_surface(c[m]); ok = d < 0.05; m = m[ok]; want = L8[j[ok]]
    diff = want != L[m]
    if name == "saint": can = np.isin(want, [pal.SKIN, pal.ORANGE, pal.RED, pal.WHITE]) | ((want == pal.BLACK) & (c[m, 2] > 44) & (c[m, 2] < 68))
    else: can = np.isin(want, [pal.BLACK, pal.ORANGE, pal.BROWN])
    if os.environ.get("R9_KEEP_BLACK"):      # r9b: faces recoloured black on purpose (x0,x1,y0,y1,z0,z1) do not go back to the r8 skin
        b = [float(t) for t in os.environ["R9_KEEP_BLACK"].split(",")]; cm = c[m]
        can &= ~((want == pal.SKIN) & (L[m] == pal.BLACK) & (cm[:, 0] > b[0]) & (cm[:, 0] < b[1]) & (cm[:, 1] > b[2]) & (cm[:, 1] < b[3]) & (cm[:, 2] > b[4]) & (cm[:, 2] < b[5]))
    ch = diff & can; left = diff & ~can
    rep[name] = {"differ_mm2": round(float(ar[m][diff].sum()), 2), "set_back_mm2": {f"{pal.NAMES[a]}>{pal.NAMES[b]}": round(float(ar[m][ch & (L[m] == a) & (want == b)].sum()), 2) for a, b in sorted(set(zip(L[m][ch].tolist(), want[ch].tolist())))},
                 "left_mm2": {f"r8 {pal.NAMES[b]} now {pal.NAMES[a]}": round(float(ar[m][left & (L[m] == a) & (want == b)].sum()), 2) for a, b in sorted(set(zip(L[m][left].tolist(), want[left].tolist())))}}
    L[m[ch]] = want[ch]; z["l"] = L.astype(np.int8); np.savez(p, **z)
print(json.dumps(rep)); json.dump(rep, open(os.environ.get("R9_OUT", "r9") + "_keep_look.json", "w"), indent=1)
