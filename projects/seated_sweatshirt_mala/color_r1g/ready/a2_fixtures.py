"""bust READY a2: gate fixtures from the owner-accepted final_r1i (T10: never undo an accepted region).
Every colour piece of the face (brows L/R, moustache, irises, eye whites, bindi) and the mala gets a 'colour' fixture
at its deepest interior point (farthest from any other colour), plus 'not black' on the lips (C4).  Writes the job's
circles.json and objects.json (objects: none named by the owner).  Frame = the npz/print frame (centred XY, z 0-130,
front -Y), the same frame circles.py reads from the exported 3MF.
usage: a2_fixtures.py"""
import sys, json
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[1] / "color_r1"))
import job, meshops  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402
from scipy.sparse import coo_matrix  # noqa: E402
from scipy.sparse.csgraph import connected_components  # noqa: E402

z = np.load(H.parent / "final_r1i.npz")
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
C = V[F].mean(1); A = meshops.face_areas(V, F)
fa, fb, _ = meshops.face_adjacency(F, len(V))
s = L[fa] == L[fb]
n, comp = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(len(F),) * 2), directed=False)
ca = np.bincount(comp, A, n)
hd = job.head(); o = hd["origin"]; nrm = hd["normal"]; up = hd["up"]; right = hd["right"]
PAL = {"skin": "#B79A77", "black": "#0E0E10", "white": "#FFFFFF", "red": "#BB1D11"}


def deepest(mask):
    """face in mask farthest from any face of another label (within 3 mm)."""
    idx = np.where(mask)[0]
    near = (np.linalg.norm(C - C[idx].mean(0), axis=1) < np.linalg.norm(np.ptp(C[idx], 0)) + 3.0)
    oth = np.where(near & (L != L[idx[0]]))[0]
    d, _ = cKDTree(C[oth]).query(C[idx])
    k = idx[np.argmax(d)]
    return k, float(d.max())


fx = []


def add(fid, mask, note, radius=0.3):
    k, d = deepest(mask)
    r = min(radius, max(0.1, d - 0.12))
    fx.append({"id": fid, "at": [round(float(x), 3) for x in C[k]], "radius": round(r, 2),
               "expect": {"kind": "colour", "colour": job.NAMES[L[k]], "min_share": 0.98},
               "note": note + f" (accepted r1i; deepest point {d:.2f} mm from another colour)"})


rel = C - o
fwd = rel @ nrm                       # > 0 = out of the face
x_ = rel @ right; y_ = rel @ up
face = (fwd > -6) & (np.abs(x_) < 25) & (y_ > -25) & (y_ < 25)
# black pieces of the face: brows (above the eyes), moustache (below the nose), eye pieces (irises + lashes)
for c in np.unique(comp[face & (L == job.BLACK)]):
    m = comp == c
    if ca[c] > 500:                   # hair
        continue
    cx, cy = float(x_[m].mean()), float(y_[m].mean())
    if cy < -8:
        add("moustache", m, f"moustache {ca[c]:.1f} mm2 (r1i mirrored tips)")
    elif ca[c] > 20:                  # the brows (28.8 mm2 each in r1i); iris + lash pieces are 6-16 mm2
        add(f"brow-{'R' if cx < 0 else 'L'}", m, f"brow piece {ca[c]:.1f} mm2 (head-frame x {cx:.1f})")
    else:
        add(f"iris-lash-{'R' if cx < 0 else 'L'}-{len(fx)}", m, f"iris + lash piece {ca[c]:.1f} mm2 (head-frame x {cx:.1f}, y {cy:.1f})")
for c in np.unique(comp[face & (L == job.WHITE)]):
    if ca[c] > 500:
        continue
    m = comp == c
    cx = float(x_[m].mean())
    add(f"eye-white-{'R' if cx < 0 else 'L'}-{len(fx)}", m, f"eye white piece {ca[c]:.1f} mm2", radius=0.2)
for c in np.unique(comp[L == job.RED]):
    m = comp == c
    add("bindi" if ca[c] < 50 else "mala", m, f"{'flat bindi' if ca[c] < 50 else 'mala beads + string'} {ca[c]:.1f} mm2")
# lips: skin between the mouth corners, just below the moustache (C4: lips skin, no black inside)
mo = hd["mouth"]; ml, mr = np.asarray(mo["left"], float), np.asarray(mo["right"], float)
mc = (ml + mr) / 2
d, k = cKDTree(C).query(mc)
fx.append({"id": "lips-centre", "at": [round(float(x), 3) for x in C[k]], "radius": 0.3,
           "expect": {"kind": "not", "colour": "black", "max_mm2": 0.05},
           "note": f"mouth centre from intake (face {d:.2f} mm off): lips skin, no black (C4); label there {job.NAMES[L[k]]}"})
root = H.parents[1]
json.dump({"job": "seated_sweatshirt_mala", "palette": PAL,
           "_note": "2026-12-10 bust READY: fixtures from the owner-accepted final_r1i (a2_fixtures.py). No owner circles open.",
           "fixtures": fx}, open(root / "circles.json", "w"), indent=1)
json.dump({"job": "seated_sweatshirt_mala", "palette": PAL,
           "_note": "bust READY: no objects named for scoring; the designed face features are protected by the npz 'protect' "
                    "mask and pinned by circles.json fixtures.", "objects": [], "pairs": [], "boundaries": []},
          open(root / "objects.json", "w"), indent=1)
for f in fx:
    print(f["id"], f["at"], f["radius"], f["expect"], f["note"])
