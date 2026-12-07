"""Rough one-piece feasibility for couple_green_saree: texture -> 6 filament labels -> despeckle -> per-height colour
count + turn (Z) x tilt (X) scan for a 4-head pause plan (fewest stops).
usage: rough_scan.py model.glb out_dir [height_mm=200] [noscan]
Labels (k-means in Lab seeded with the filament palette, so the texture's shaded colours find their filament):
0 white, 1 green, 2 gold, 3 red, 4 skin, 5 black.  Islands under ISLAND mm2 take their neighbours' label
(texture specks would otherwise stretch every colour's height range).  This is a PLAN estimate, not the colouring."""
import sys, json
from pathlib import Path
sys.path.insert(0, "scripts")
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import glbread, colorspace, pause_plan as pp, meshops, meshutil

NAMES = ["white", "green", "gold", "red", "skin", "black"]
PAL = np.array([[244, 244, 242], [40, 120, 60], [255, 204, 51], [187, 30, 16], [230, 186, 168], [20, 20, 20]], np.uint8)
ISLAND = 3.0

glb, out = sys.argv[1], Path(sys.argv[2]); H = float(sys.argv[3]) if len(sys.argv) > 3 else 200.0
out.mkdir(parents=True, exist_ok=True)
V, F, C = glbread.load_colored(glb)
V = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)          # glTF Y-up, front +Z  ->  Z-up, front -Y
V -= [V[:, 0].mean(), V[:, 1].mean(), V[:, 2].min()]; V *= H / V[:, 2].max()
print(f"{len(V)} verts {len(F)} faces  bbox {np.ptp(V, 0).round(1)} mm", flush=True)
fc = C[F].mean(1).astype(np.uint8)
V, F, _ = meshutil.weld(V, F, 4)          # texture seams split vertices; adjacency needs them joined
print(f"welded: {len(V)} verts", flush=True)
lab = colorspace.srgb_to_lab(fc); area = pp.face_area(V, F)
cent = colorspace.srgb_to_lab(PAL).astype(float)
for it in range(8):
    k = np.argmin(((lab[:, None, :] - cent[None]) ** 2).sum(2), 1)
    for j in range(len(PAL)):
        m = k == j
        if m.sum() > 100:
            cent[j] = 0.5 * cent[j] + 0.5 * np.average(lab[m], 0, area[m])   # keep the seed's pull
L = k
print("texture centroids (Lab):", {NAMES[j]: cent[j].round(0).tolist() for j in range(len(PAL))})
fa, fb, _ = meshops.face_adjacency(F, len(V))
for rnd in range(3):
    same = L[fa] == L[fb]
    g = coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F)))
    n, comp = connected_components(g, directed=False)
    ca = np.bincount(comp, area, n); small = ca[comp] < ISLAND
    if not small.any():
        break
    # neighbour vote: for each small face, the label across its edges that is not small
    d = (L[fa] != L[fb])
    votes = np.zeros((len(F), len(PAL)))
    for a, b in ((fa, fb), (fb, fa)):
        s = d & small[a] & ~small[b]
        np.add.at(votes, (a[s], L[b[s]]), 1)
    # spread inside each small component
    cv = np.zeros((n, len(PAL))); np.add.at(cv, comp, votes)
    has = cv.sum(1) > 0
    newl = np.where(has[comp] & small, cv.argmax(1)[comp], L)
    print(f"despeckle {rnd}: {n} components, {int(small.sum())} faces in islands < {ISLAND} mm2", flush=True)
    L = newl
np.savez_compressed(out / "rough.npz", v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.int8))
ar = np.bincount(L, area, len(PAL)); print("area %:", {NAMES[j]: round(100 * ar[j] / ar.sum(), 1) for j in range(len(PAL))})

def per_height(Vt):
    zf = Vt[F][:, :, 2]; lo, hi = zf.min(1), zf.max(1); zmax = hi.max()
    bands = np.arange(0, zmax, 1.0); cnt = np.zeros(len(bands), int); who = []
    for i, z in enumerate(bands):
        m = (lo < z + 1.3) & (hi > z - 0.3)
        a = np.bincount(L[m], area[m], len(PAL)); present = [NAMES[j] for j in range(len(PAL)) if a[j] > 0.5]
        cnt[i] = len(present); who.append(present)
    return bands, cnt, who

res = {}
for name, Vt in (("upright", pp.tilt(V, 0)), ("tilt-45", pp.tilt(V, -45))):
    b, c, w = per_height(Vt)
    over = [(int(b[i]), w[i]) for i in range(len(b)) if c[i] > 4]
    print(f"{name}: max {c.max()} colours at one height; >4 colours in {len(over)} mm of {len(b)}", flush=True)
    if over:
        print("   first/last over:", over[0], over[-1])
    res[name] = {"max": int(c.max()), "mm_over4": len(over)}
scan = {}
for yaw in ([] if "noscan" in sys.argv else range(-90, 91, 15)):
    cz, sz = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    Vy = V @ np.array([[cz, sz, 0], [-sz, cz, 0], [0, 0, 1]])
    row = []
    for tilt in (0, -15, -30, -45, -60, 15, 30, 45):
        r, _, _ = pp.slot_ranges(pp.tilt(Vy, tilt), F, L)
        pl = pp.assign_heads_min_pauses(r, 4, 0.3, node_cap=20000)
        s = None if pl is None else pp.count_stops(pl)[0]
        scan[f"{yaw},{tilt}"] = s; row.append(f"{tilt:+d}:{'-' if s is None else s}")
    print(f"turn {yaw:+4d}: " + "  ".join(row), flush=True)
res["scan_stops"] = scan
json.dump(res, open(out / "rough_scan.json", "w"), indent=1)
