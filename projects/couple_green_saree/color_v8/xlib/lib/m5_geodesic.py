"""m5: constant-width bands by surface distance.
  lash  = one-sided band on the SKIN side of the locked eye opening (opening = faces on the LSQ eyeball sphere fitted
          to the sclera, within 0.06 mm), 0 <= d <= W (default 0.425 mm), upper lid only (above the corner line),
          d = edge-graph geodesic distance from the opening boundary; one conforming cut at d = W; old lash black
          beyond W in the lid ring -> skin; iris = black inside the opening (clipped to it).
  brows = geodesic opening of each brow (black faces within 1.6 mm of the MediaPipe brow landmarks, outside the eye
          zone): erode by r, dilate by r, cut along the dilation isoline (d = r).  r default 0.20 mm.
usage: m5_geodesic.py WHO [--inp npz] [--w 0.425] [--r 0.20] [--out npz] [--no-brow]"""
import sys, json, time, argparse
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

ap = argparse.ArgumentParser()
ap.add_argument("who"); ap.add_argument("--inp"); ap.add_argument("--out")
ap.add_argument("--w", type=float, default=0.425); ap.add_argument("--r", type=float, default=0.20)
ap.add_argument("--no-brow", action="store_true"); ap.add_argument("--no-lash", action="store_true")
ap.add_argument("--planar", action="store_true", help="lash offset in the face-frame plane (front view) instead of geodesic")
a = ap.parse_args()
who = a.who
t0 = time.time()
d = C.load(a.inp or C.X / f"base/{who}.npz")
info = {}
if not a.no_lash:
    d, li = C.lash_band2(d, who, a.w, planar=a.planar)
    info["lash"] = li
if not a.no_brow:
    V, F, L = d["v"], d["f"], d["l"].astype(np.int64)
    fx = C.fixed_mask(d, who)
    ez = C.eye_zone(d, who, 2.4)
    L3 = C.landmarks3d(who)
    B = L3[C.BROW_L + C.BROW_R]; B = B[np.isfinite(B).all(1)]
    cen = V[F].mean(1)
    near, _ = cKDTree(B).query(cen)
    zone = (near < 1.6) & ~fx & ~ez
    brow = zone & (L == C.BLACK)
    nv = len(V)
    inside = C.region_vertices(F, nv, brow) & ~C.region_vertices(F, nv, ~brow)
    Din = C.gdist(V, F, C.region_vertices(F, nv, ~brow) & ~inside, limit=2.0)
    E = inside & (Din > a.r)
    DE = C.gdist(V, F, E, limit=2.0)
    zv = C.region_vertices(F, nv, zone)
    s = np.where(zv, a.r - DE, np.nan)
    before = float(C.face_areas(V, F)[brow].sum())
    d, ncut = C.split_by_field(d, s, C.BLACK, C.SKIN, zone & np.isin(L, [C.BLACK, C.SKIN]))
    after = float(C.face_areas(d["v"], d["f"])[(d["l"] == C.BLACK) & np.isfinite(np.nan_to_num(0))].sum())
    info["brow"] = dict(r=a.r, brow_mm2_before=round(before, 3), eroded_v=int(E.sum()), cut_faces=ncut)
d, npr = C.prune_islands(d, labels=(C.SKIN, C.BLACK, C.WHITE), max_mm2=0.5, keep=C.fixed_mask(d, who))
info["pruned"] = npr
info["runtime_s"] = round(time.time() - t0, 1)
info["faces"] = len(d["f"])
out = Path(a.out) if a.out else C.X / f"m5_geodesic/{who}.npz"
out.parent.mkdir(parents=True, exist_ok=True)
C.save(out, d)
json.dump(info, open(out.with_suffix(".json"), "w"), indent=1)
print(who, info)
