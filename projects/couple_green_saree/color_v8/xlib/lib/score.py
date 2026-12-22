"""score one labelled head crop the same way for every method.
usage: score.py METHOD WHO model.npz [--no-saw] [--no-hair]
out: color_v8x/scores/METHOD_WHO.json, tiles color_v8x/scores/tiles/METHOD_WHO_{front,p60,m60}.png"""
import sys, json, time, subprocess, argparse, math
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

ap = argparse.ArgumentParser()
ap.add_argument("method"); ap.add_argument("who"); ap.add_argument("npz")
ap.add_argument("--no-saw", action="store_true"); ap.add_argument("--no-hair", action="store_true")
ap.add_argument("--runtime", type=float, default=None)
a = ap.parse_args()
OUT = C.X / "scores"; (OUT / "tiles").mkdir(parents=True, exist_ok=True)
PY = sys.executable
t0 = time.time()
d = C.load(a.npz)
who = a.who
C.fixed_mask(d, who)
res = {"method": a.method, "who": who, "faces": int(len(d["f"])), "runtime_s": a.runtime}
lk = C.look(d)
ppm = C.PPM_FRONT
lab, ids, cam = C.label_image(lk, d, who)
H_, W_ = lab.shape
cache = C.X / f"base/artcls_{who}.npz"
if cache.exists():
    z = np.load(cache); acls = z["cls"]; R = z["R"]
    rois = C.feature_rois(R, lab.shape, ppm)
else:
    acls, rgb, R, rois = C.art_classes_render(who, cam, W_, H_, ppm)
    np.savez(cache, cls=acls, R=R)
    Image.fromarray(rgb).save(C.X / f"base/art_warp_{who}.png")
# glasses pixels excluded everywhere (render side), dilated 0.3 mm
gl = np.zeros(lab.shape, bool)
if d["glasses"].any():
    gl = (ids >= 0) & d["glasses"][np.maximum(ids, 0)]
    gl = ndi.binary_dilation(gl, iterations=int(0.3 * ppm))
valid = ~gl & (lab >= 0)
rl = np.where(valid, lab, -1); al = np.where(valid, acls, -1)
fr = C.feature_sets(rl, rois); fa = C.feature_sets(al, rois)


def contour_err(A, B, roi):
    """bidirectional boundary distance (mm): A boundary -> nearest B boundary and back, inside the roi."""
    def bd(M):
        return M & ~ndi.binary_erosion(M)
    ba, bb = bd(A) & roi, bd(B) & roi
    if ba.sum() < 3 or bb.sum() < 3:
        return None, None, None
    da = ndi.distance_transform_edt(~bd(B))[ba] / ppm
    db = ndi.distance_transform_edt(~bd(A))[bb] / ppm
    allv = np.r_[da, db]
    return float(np.median(allv)), float(np.percentile(allv, 95)), float(np.percentile(allv, 95))


roi_of = {"brows": rois["brow"], "eye_white": rois["eyes_roi"], "iris": rois["eyes_roi"], "lash": rois["eyes_roi"],
          "hair": rois["hair"]}
res["iou"] = {}; res["contour_mm"] = {}
for k in ("brows", "eye_white", "iris", "lash", "hair"):
    res["iou"][k] = round(C.iou(fr[k], fa[k]), 3)
    med, p95, _ = contour_err(fr[k], fa[k], ndi.binary_dilation(roi_of[k], iterations=2) & valid)
    res["contour_mm"][k] = None if med is None else [round(med, 3), round(p95, 3)]
res["area_mm2"] = {k: [round(fr[k].sum() / ppm ** 2, 3), round(fa[k].sum() / ppm ** 2, 3)] for k in fr}
res["islands"] = C.islands(d)
# lash width (face-frame camera, 80 px/mm)
lw = C.lash_width(lk, d, who)
res["lash"] = lw


# edge quality on black|skin chains in brow + hair zones (not the eye zone, not fixed)
def edge_quality(d):
    import csmooth
    fx = C.fixed_mask(d, who)
    may = ~fx & ~C.eye_zone(d, who, 2.4)
    try:
        chains, topo, eid = csmooth.get_chains(d["v"], d["f"], d["l"].astype(np.int64), may, C.BLACK, C.SKIN)
    except Exception as e:
        return {"error": str(e)[:200]}
    resid = []; tot = 0.0; nch = 0
    for c in chains:
        if c["length"] < 0.8:
            continue
        Q, t, ln = csmooth.resample(c["P"], c["closed"], 0.02)
        nch += 1; tot += ln
        n = len(Q); hw = 10
        for i in range(hw, n - hw, 2):
            W = Q[i - hw:i + hw + 1] - Q[i]
            u, s, vt = np.linalg.svd(W - W.mean(0), full_matrices=False)
            x = W @ vt[0]; y = W @ vt[1]
            A = np.c_[x ** 2, x, np.ones_like(x)]
            co, *_ = np.linalg.lstsq(A, y, rcond=None)
            resid.append(abs(y[hw] - co[2]))
    r = np.array(resid) if resid else np.array([0.0])
    return {"chains": nch, "length_mm": round(tot, 1), "p95_mm": round(float(np.percentile(r, 95)), 4),
            "frac_gt_0.03": round(float((r > 0.03).mean()), 4)}


res["edge_quality"] = edge_quality(d)

# tiles
hy = C.head_yaw(who)
for nm, yaw in (("front", 0.0), ("p60", hy + 60), ("m60", hy - 60)):
    im, _ = C.render(lk, who, yaw=yaw, ppm=40.0)
    im.save(OUT / "tiles" / f"{a.method}_{who}_{nm}.png")
res["score_s_core"] = round(time.time() - t0, 1)

# view_sawtooth (subprocess)
if not a.no_saw:
    t1 = time.time()
    p = C.target(who)
    views = ";".join(f"{hy + dy:.1f},0" for dy in (0, 35, -35, 60, -60, 90, -90))
    js = OUT / f"saw_{a.method}_{who}.json"
    r = subprocess.run([PY, str(C.ROOT / "scripts/view_sawtooth.py"), a.npz, f"--at={p[0]:.3f},{p[1]:.3f},{p[2]:.3f}",
                        "--half", "13", f"--views={views}", "--json", str(js), "--marks",
                        str(OUT / "tiles" / f"saw_{a.method}_{who}.png"), "--name", f"{a.method}_{who}"],
                       capture_output=True, text=True, cwd=str(C.ROOT))
    try:
        sj = json.load(open(js))
        spots = sj.get("spots", [])
        res["sawtooth"] = {"spots": len(spots), "mm2": sj.get("area_mm2"),
                           "pass": r.returncode == 0, "s": round(time.time() - t1, 1)}
    except Exception as e:
        res["sawtooth"] = {"error": (r.stderr or str(e))[-300:]}
if not a.no_hair:
    t1 = time.time()
    js = OUT / f"hair_{a.method}_{who}.json"
    r = subprocess.run([PY, str(C.ROOT / "scripts/hair_edge_score.py"), a.npz, "--job",
                        str(C.J / "JOB.yaml"), "--report", str(js), "--no-render"],
                       capture_output=True, text=True, cwd=str(C.ROOT))
    res["hair_edge"] = {"exit": r.returncode, "tail": [l for l in r.stdout.splitlines() if l.strip()][-6:],
                        "s": round(time.time() - t1, 1)}
res["score_s"] = round(time.time() - t0, 1)
json.dump(res, open(OUT / f"{a.method}_{who}.json", "w"), indent=1)
print(json.dumps({k: res[k] for k in ("iou", "contour_mm", "islands", "lash", "edge_quality") if k in res}))
print("saw", res.get("sawtooth"), "hair", res.get("hair_edge", {}).get("tail"))
