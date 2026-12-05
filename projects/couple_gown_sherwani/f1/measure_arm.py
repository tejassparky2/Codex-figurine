"""F1: Hausdorff to the original GLB surface + median edge per region for an arm npz (the pymeshlab-count arms were
run before decimate.py measured these).  usage: measure_arm.py arm.npz [arm.npz ...]  (writes arm.npz.measure.json)"""
import json, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts" / "f1")); sys.path.insert(0, str(H.parents[2] / "scripts"))
import uvsample, meshops
glb = json.load(open(H / "arms" / "b0.npz.json"))["glb"]
src = uvsample.load_glb_uv(str(H.parents[2] / glb) if not Path(glb).is_absolute() else glb, 150.0)
Vw, Fw, _, _ = meshops.weld(src["v"], src["f"], 5)
reg = json.load(open(H / "regions.json"))
for a in sys.argv[1:]:
    z = np.load(a); V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
    _, _, d1 = uvsample.project({"v": V, "f": F}, Vw[::4], k=8)
    _, _, d2 = uvsample.project(src, V, k=8)
    c = V[F].mean(1); el = np.linalg.norm(V[F] - np.roll(V[F], 1, axis=1), axis=2).mean(1)
    r = {}
    for name, b in reg.items():
        m = (c[:, 0] > b[0]) & (c[:, 0] < b[1]) & (c[:, 1] > b[2]) & (c[:, 1] < b[3]) & (c[:, 2] > b[4]) & (c[:, 2] < b[5])
        r[name] = round(float(np.median(el[m])), 4)
    out = {"faces": int(len(F)), "hausdorff_mm": {"orig_to_new_p99": round(float(np.percentile(d1, 99)), 4),
           "new_to_orig_p99": round(float(np.percentile(d2, 99)), 4), "two_sided_max": round(float(max(d1.max(), d2.max())), 4)},
           "regions_median_edge_mm": r}
    Path(a + ".measure.json").write_text(json.dumps(out, indent=1)); print(Path(a).name, json.dumps(out))
