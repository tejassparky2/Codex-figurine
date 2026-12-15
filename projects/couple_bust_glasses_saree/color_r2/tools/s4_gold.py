"""Gold on the bride prints PURPLE and is brushed by hand (owner 2026-12-15).  Lists every gold area (mm2) by object
and renders the gold map: printed colours (gold shown as purple) with the gold areas in bright yellow + outline row.
usage: s4_gold.py WHOLE.npz(person)|parts/bride.npz(brush_gold) OUT.json OUT.jpg"""
import sys, json
from pathlib import Path
sys.path.insert(0, "scripts"); sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "color_r1" / "tools"))
import numpy as np, meshops, rv
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z = np.load(sys.argv[1]); V = z["v"]; F = z["f"].astype(np.int64); L = z["l"].astype(int).copy()
P = z["person"] if "person" in z.files else np.ones(len(F), np.int8)   # the bride part: gold = brush_gold
if "brush_gold" in z.files: L[z["brush_gold"].astype(bool)] = 6
c = V[F].mean(1); nrm, area = meshops.face_normals_areas(V, F); g = (L == 6) & (P == 1)
def obj(p):
    if p[2] > 65: return "jhumka (earring)"
    if p[2] < 35 and p[0] < 5: return "bangle bands (wrist)"
    return "saree border"
fa, fb, _ = meshops.face_adjacency(F, len(V)); s = g[fa] & g[fb]
n, cp = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(len(F), len(F))), directed=False)
rows = {}
for k in np.unique(cp[g]):
    q = g & (cp == k); nm = obj(c[q].mean(0)); r = rows.setdefault(nm, {"mm2": 0.0, "pieces": 0})
    r["mm2"] += float(area[q].sum()); r["pieces"] += 1
for r in rows.values(): r["mm2"] = round(r["mm2"], 1)
out = {"gold_total_mm2": round(float(area[g].sum()), 1), "by_object": rows, "groom_gold_mm2": round(float(area[(L == 6) & (P == 0)].sum()), 2)}
json.dump(out, open(sys.argv[2], "w"), indent=1); print(out)
m = P == 1; vs = np.unique(F[m]); rm = -np.ones(len(V), np.int64); rm[vs] = np.arange(len(vs))
Lp = L[m].copy(); Lp[Lp == 6] = 4
Lg = L[m].copy()                            # map: everything as printed, gold faces in GOLD so they stand out on purple
lk_p = rv.Look(V[vs].astype(np.float32), rm[F[m]], Lp); lk_g = rv.Look(V[vs].astype(np.float32), rm[F[m]], Lg)
tiles = []
for (o, h, yaws) in (((22, -20, 50), 45, (0, 45, 90)), ((31.4, -22.6, 74.5), 7, (40, 75)), ((-8, -18, 24), 12, (0, 30))):
    for yw in yaws:
        im, _ = lk_p.shot(np.array(o, float), h, yw, 0, 700, mode="lit"); tiles.append(rv.label(im.convert("RGB"), f"AS PRINTED (gold -> purple) yaw {yw}"))
        im, _ = lk_g.shot(np.array(o, float), h, yw, 0, 700, mode="lit"); tiles.append(rv.label(im.convert("RGB"), f"BRUSH GOLD here (yellow) yaw {yw}"))
rv.grid(tiles, 4).save(sys.argv[3], quality=90); print("wrote", sys.argv[3])
