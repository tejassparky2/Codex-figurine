"""color_r1e e4: brow widths (L vs R) and strand texture left on skin, r1d vs r1e, in the head frame (50 px/mm).
  widths     per brow: vertical extent of the black per grid column (mm), median / p90 / max, inner-end and tail
  strands    top-hat strand energy (d1 settings: 0.2 mm disk, smoothed 0.2 mm) > the d1 threshold of that feature on
             SKIN pixels within 1.0 mm of the feature's black (mm2, projected): clay strands left uncovered
out: work/e4.json.  usage: e4_measure.py"""
import sys, json
from pathlib import Path
HE = Path(__file__).resolve().parent
sys.path.insert(0, str(HE.parent / "color_r1"))
import numpy as np, job  # noqa: E402
sys.path.insert(0, str(job.H / "tools"))
import hmap  # noqa: E402
from scipy import ndimage as ndi  # noqa: E402

PPM = 50; SK, BK = 0, 1
d1 = json.load(open(HE.parent / "color_r1d/work/d1.json"))
h = job.head(); o, eu, ev, en = h["origin"], h["right"], h["up"], h["normal"]


def disk(r_px):
    r = int(np.ceil(r_px)); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    return xx ** 2 + yy ** 2 <= r_px ** 2


def feat(z, kind, ab, half, sg, thr):
    V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); K = z["kind"].astype(np.int64)
    g = hmap.grid(V, F, np.ones(len(F), bool), o, eu, ev, en, ab=ab, half=half, ppm=PPM)
    ok = g["fid"] >= 0; fc = np.maximum(g["fid"], 0)
    side = np.ones_like(ok) if sg is None else (sg * (np.nan_to_num(g["a"]) - 0.82) > 0)
    blk = ok & (L[fc] == BK) & (K[fc] == kind) & side
    Hf = np.where(ok, g["h"], np.nanmedian(g["h"][ok]))
    gy, gx = np.gradient(Hf, 1.0 / PPM)
    okE = ok & ~ndi.binary_dilation(np.hypot(gx, gy) > np.tan(np.radians(60)), iterations=3)
    E = ndi.gaussian_filter(np.where(ok, Hf - ndi.grey_opening(Hf, footprint=disk(0.2 * PPM)), 0.0), 0.2 * PPM)
    near = (ndi.distance_transform_edt(~blk) / PPM < 1.0) & side
    left = okE & near & (L[fc] == SK) & (E > thr)
    out = {"black_projected_mm2": round(float(blk.sum()) / PPM ** 2, 2), "strand_texture_on_skin_mm2": round(float(left.sum()) / PPM ** 2, 3)}
    if kind == 2:
        cols = np.flatnonzero(blk.any(0)); w = blk[:, cols].sum(0) / PPM
        out.update({"width_mm_median": round(float(np.median(w)), 3), "width_mm_p90": round(float(np.percentile(w, 90)), 3),
                    "width_mm_max": round(float(w.max()), 3), "length_mm": round(len(cols) / PPM, 2)})
    return out


rep = {}
zs = {"r1d": np.load(HE.parent / "color_r1d/final_r1d.npz"), "r1e": np.load(HE / "final_r1e.npz")}
for nm, kind, sg, ab, half, thr in (("brow_img_left", 2, -1, tuple(d1["brow_img_left"]["centre_ab"]), 8.0, d1["brow_img_left"]["thr_mm"]),
                                    ("brow_img_right", 2, 1, tuple(d1["brow_img_right"]["centre_ab"]), 8.0, d1["brow_img_right"]["thr_mm"]),
                                    ("moustache", 3, None, None, 13.0, d1["moustache"]["thr_mm"])):
    if ab is None:
        zd = zs["r1d"]; c = zd["v"][zd["f"]].astype(float).mean(1); q = c - o
        m = (zd["kind"] == 3) & (zd["l"] == BK); ab = (float((q[m] @ eu).mean()), float((q[m] @ ev).mean()) - 1.0)
    rep[nm] = {k: feat(z, kind, ab, half, sg, thr) for k, z in zs.items()}
    print(nm, json.dumps(rep[nm]), flush=True)
json.dump(rep, open(HE / "work/e4.json", "w"), indent=1)
