#!/usr/bin/env python3
"""F1 geometric locks: small RAISED parts (buttons, bangles, necklace, watch dial, brooch, nameplate) take their colour
from their height above the surrounding surface, not from the texture (docs/GEMINI_METHOD.md; couple r5 fix_ops
"relief").  Run on the per-face labels BEFORE the contour split, so the cut smooths the lock's edge like any other.

    python scripts/f1/relief_lock.py mesh.npz labels.npy out_labels.npy --config locks.json [--person person.npy]

locks.json: {"locks": [{"name", "box": [x0,x1,y0,y1,z0,z1], "view": [0,1,0] (camera looks along it; default front),
             "relief": [lo, hi] mm above the surface blurred by "rsig" mm, "from": [labels], "to": label,
             "person": p?, "min_mm2": 0.3, "max_mm2": 1e9, "hull": false (round parts: each piece -> its convex hull),
             "close": 0 (mm, morphological closing of the relief mask), "ppm": 20, "front": 0.3}]}
Height map: the depth of the faces that face the camera, per pixel (empty pixels take the nearest), blurred by rsig
(the fitted surface); relief = blurred - depth.  A face changes only if the camera sees it (its depth is within
`front` of the map), it lies in the box, its label is in `from` and its person matches.  Numbers per lock go to the
job's locks.json, never here (RULES 8.4).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import speed  # noqa: E402


def basis(d):
    d = np.asarray(d, float); d /= np.linalg.norm(d)
    up = np.array([0.0, 0.0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(up, d); u /= np.linalg.norm(u)
    return d, u, np.cross(d, u)


def lock(c, n, area, L, P, o):
    b = o["box"]
    inb = ((c[:, 0] > b[0]) & (c[:, 0] < b[1]) & (c[:, 1] > b[2]) & (c[:, 1] < b[3]) & (c[:, 2] > b[4]) & (c[:, 2] < b[5]))
    d, u, w = basis(o.get("view", [0, 1, 0]))
    ppm = float(o.get("ppm", 20.0)); pad = 3.0 * float(o.get("rsig", 0.8))
    sel = np.flatnonzero(inb & ((n @ d) < 0))
    if len(sel) < 10:
        return 0, 0.0
    pu, pw, dep = c[sel] @ u, c[sel] @ w, c[sel] @ d
    u0, w1 = pu.min() - pad, pw.max() + pad
    Wd = int((pu.max() + pad - u0) * ppm) + 1; Hd = int((w1 - (pw.min() - pad)) * ppm) + 1
    ix = ((pu - u0) * ppm).astype(int).clip(0, Wd - 1); iz = ((w1 - pw) * ppm).astype(int).clip(0, Hd - 1)
    D = np.full((Hd, Wd), np.inf); np.minimum.at(D, (iz, ix), dep)
    j = ndi.distance_transform_edt(~np.isfinite(D), return_distances=False, return_indices=True)
    D = D[j[0], j[1]]
    Db = ndi.gaussian_filter(D, float(o.get("rsig", 0.8)) * ppm)
    R = Db - D
    M = (R > o["relief"][0]) & (R < o["relief"][1])
    cr = float(o.get("close", 0.0)) * ppm
    if cr > 0:
        M = ndi.binary_closing(M, iterations=max(1, int(cr)))
    lab, k = ndi.label(M)
    if k:
        sz = ndi.sum(M, lab, range(1, k + 1)) / ppm ** 2
        ok = (sz >= o.get("min_mm2", 0.3)) & (sz <= o.get("max_mm2", 1e9))
        M = np.isin(lab, 1 + np.flatnonzero(ok))
        if o.get("hull"):
            from skimage.morphology import convex_hull_image
            lab, k = ndi.label(M); H = np.zeros_like(M)
            for i, sl in enumerate(ndi.find_objects(lab), 1):
                H[sl] |= convex_hull_image(lab[sl] == i)
            M = H
    vis = np.abs(D[iz, ix] - dep) < float(o.get("front", 0.3))
    ch = sel[M[iz, ix] & vis & np.isin(L[sel], o["from"])]
    if "person" in o and P is not None:
        ch = ch[P[ch] == o["person"]]
    L[ch] = o["to"]
    return len(ch), float(area[ch].sum())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mesh"); ap.add_argument("labels"); ap.add_argument("out")
    ap.add_argument("--config", required=True); ap.add_argument("--person")
    a = ap.parse_args(argv)
    z = np.load(a.mesh)
    V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
    L = np.load(a.labels).astype(np.int64)
    P = np.load(a.person).astype(np.int64) if a.person else None
    c, n, area = speed.face_geometry(V, F)
    rep = []
    for o in json.loads(Path(a.config).read_text())["locks"]:
        k, mm2 = lock(c, n, area, L, P, o)
        rep.append({"name": o.get("name"), "faces": k, "mm2": round(mm2, 2)})
        print(f"lock {o.get('name')}: {k} faces, {mm2:.2f} mm2 -> label {o['to']}")
    np.save(a.out, L.astype(np.uint8))
    Path(str(a.out) + ".json").write_text(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
