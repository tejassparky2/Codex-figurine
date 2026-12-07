"""r1c: re-rank edge-sweep spots by how FACE-ON the view that found them was (a border seen at the silhouette is not a
paint defect; the same border seen face-on is).  facing = median |normal . view| of the faces within 0.4 mm of the
spot.  Writes spots_faceon.json and crop sheets (grey sculpt | filament colours) of the top N face-on spots.
usage: c9_rerank.py part.npz sweep_dir [--min-facing 0.55] [--top 30] [--tag faceon]"""
import sys, json, math, argparse
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent / "color_r1"))
import rv
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser(); ap.add_argument("model"); ap.add_argument("sweep")
ap.add_argument("--min-facing", type=float, default=0.55); ap.add_argument("--top", type=int, default=30)
ap.add_argument("--tag", default="faceon")
a = ap.parse_args()
z = np.load(a.model); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]
cen = V[F].mean(1)
n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
tree = cKDTree(cen)
S = json.load(open(Path(a.sweep) / "spots.json"))
out = []
for s in S["spots"]:
    yw, el = s["best_view"]; t, e = math.radians(yw), math.radians(el)
    d = np.array([math.sin(t) * math.cos(e), math.cos(t) * math.cos(e), -math.sin(e)])
    idx = tree.query_ball_point(s["at_best"], 0.4)
    if not idx:
        continue
    fac = float(np.median(np.abs(n[idx] @ d)))
    s["facing"] = round(fac, 2)
    if fac >= a.min_facing:
        out.append(s)
out.sort(key=lambda s: -s["score"])
json.dump({"summary": dict(S["summary"], faceon=len(out), faceon_ge_0_5=sum(s["gate_size"] for s in out),
                           faceon_ge_0_2=sum(s["max_mm2"] >= 0.2 for s in out)), "spots": out},
          open(Path(a.sweep) / f"spots_{a.tag}.json", "w"), indent=0)
print(f"{len(out)} face-on spots of {len(S['spots'])}; >= 0.5 mm2: {sum(s['gate_size'] for s in out)}, "
      f">= 0.2 mm2: {sum(s['max_mm2'] >= 0.2 for s in out)}")
lk = rv.Look(V, F, L, rv.HEXPV)
tiles = []
for k, s in enumerate(out[:a.top]):
    yw, el = s["best_view"]
    g, _ = lk.shot(s["at_best"], 2.2, yw, el, 260, mode="grey")
    fl, _ = lk.shot(s["at_best"], 2.2, yw, el, 260, mode="flat")
    for im in (g, fl):
        ImageDraw.Draw(im).ellipse((100, 100, 160, 160), outline=(255, 0, 255), width=2)
    pair = Image.new("RGB", (520, 260), "white"); pair.paste(g, (0, 0)); pair.paste(fl, (260, 0))
    rv.label(pair, f"#{k} {s['kind']} {s['max_mm2']:.2f} {','.join(s['pairs'][:2])} f{s['facing']} y{yw}e{el} {s['at']}")
    tiles.append(pair)
for b in range(0, len(tiles), 10):
    rv.grid(tiles[b:b + 10], 2).save(Path(a.sweep) / f"{a.tag}_{b // 10}.png")
for s in out[:a.top]:
    print(f"  {s['kind']:7s} {s['max_mm2']:.2f} {','.join(s['pairs'][:3]):30s} f{s['facing']} v{s['views']} {s['best_view']} {s['at']}")
