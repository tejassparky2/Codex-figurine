"""Small parts: a two-colour edge where the sculpt has no crease to follow (a strap edge crossing the cape's folds):
designed line = the edge smoothed ON THE MESH (r6 smooth3d: indicator diffused, other colours / protect / caps held,
conforming cut at the zero level), then specks.  Optional "mincut" first: the family snap (min-cut in a band round
the edge, cost = length, cheap in concave creases), which removes teeth (they only add length).
run(d, feat, log) -> d, info"""
import numpy as np
import r6, smooth3d

NAMES = {"skin": 0, "black": 1, "white": 2, "gold": 3, "purple": 4}


def run(d, feat, log=print):
    a, b = [NAMES.get(x, x) for x in feat["labels"]]
    V, F = d["v"], d["f"]
    info = {}
    L0 = d["l"].copy()
    for it, (r, iters) in enumerate(feat.get("passes", [[feat.get("r", 3.4), feat.get("iters", 80)]])):
        reg = r6.ball(d["v"], d["f"], feat["at"], r, d["v"][d["f"]].mean(1))
        d, inf = smooth3d.smooth(d, reg, a, b, iters=iters, log=log)
        info[f"pass{it}"] = inf
    if feat.get("speck_mm2"):
        V, F, L = d["v"], d["f"], d["l"]
        reg = r6.ball(V, F, feat["at"], feat.get("speck_r", feat.get("r", 3.4) + 0.5), V[F].mean(1))
        L2 = r6.clean_specks(V, F, L, reg, [a, b], feat["speck_mm2"], keep=d["protect"] | d["cap"], log=log)
        info["speck_faces"] = int((L2 != L).sum()); d = dict(d); d["l"] = L2
    log(f"    edge {feat['id']}: {info}")
    return d, info
