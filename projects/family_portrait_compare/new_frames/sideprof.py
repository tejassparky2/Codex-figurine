"""Side profile of the head along each temple arm, cast from INSIDE the head outward (the neighbour's head blocks rays
cast from outside).  Per side-view pixel (t behind the front plane, y up): the head surface |x| where the ray leaves
the head, its colour label, and whether the old arm is outside it.  Pictures: hair black, skin pink, old arm red,
the old arm's centre line extended (yellow).
usage: python sideprof.py dad|mom
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import raycam  # noqa: E402

PX = 0.05
name = sys.argv[1]
z = np.load(H / "src.npz")
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
sc = raycam.scene_of(V, F)
m = dict(np.load(H / f"masks2_{name}.npz"))
r, u, d, p0 = m["r"], m["u"], m["d"], m["p0"]
out = {}
tiles = []
for side, sgn in (("L", -1), ("R", +1)):
    TM, T0, Y0 = m[f"{side}_TM"], m[f"{side}_T"], m[f"{side}_Y"]
    yy, tt = np.nonzero(TM)
    # arm centre line in (t, y): fit y = a t + b over the arm body (t >= 3)
    tv, yv = T0[tt], Y0[yy]
    sel = tv > 3.0
    a, b = np.polyfit(tv[sel], yv[sel], 1)
    T = np.arange(-1, 48, PX) + PX / 2
    Yc = 0.5 * (Y0.max() + Y0.min())
    Yv = np.arange(Yc + 14, Yc - 14, -PX) - PX / 2
    gt, gy = np.meshgrid(T, Yv)
    look = sgn * r
    org = p0[None] + gt.reshape(-1, 1) * d + gy.reshape(-1, 1) * u           # x = 0: mid-plane of the pair
    res = sc.run(org.astype(np.float32), np.repeat(look[None].astype(np.float32), len(org), 0), output=1)
    h = res["geomID"] >= 0
    t1 = np.where(h, res["tfar"], np.inf)
    lab1 = np.where(h, L[np.maximum(res["primID"], 0)], -1)
    # inside at the origin? (odd number of crossings outward) - only trust rays that start inside the head
    cnt = np.zeros(len(org), int)
    o = org.copy()
    alive = h.copy()
    tc = np.zeros(len(org))
    for _ in range(12):
        idx = np.flatnonzero(alive)
        if not len(idx):
            break
        rr = sc.run(o[idx].astype(np.float32), np.repeat(look[None].astype(np.float32), len(idx), 0), output=1)
        hh = rr["geomID"] >= 0
        cnt[idx[hh]] += 1
        tc[idx[hh]] += rr["tfar"][hh] + 1e-4
        o[idx[hh]] = org[idx[hh]] + look * tc[idx[hh], None]
        alive[idx[~hh]] = False
    inside0 = (cnt % 2 == 1).reshape(gt.shape)
    xs = t1.reshape(gt.shape)                                    # |x| of the head surface (from the mid-plane)
    lab = lab1.reshape(gt.shape)
    out.update({f"{side}_T": T, f"{side}_Y": Yv, f"{side}_xs": xs, f"{side}_lab": lab, f"{side}_in": inside0,
                f"{side}_line": np.array([a, b])})
    img = np.full(gt.shape + (3,), 235, np.uint8)
    ok = inside0 & np.isfinite(xs)
    img[ok & (lab == 1)] = (30, 30, 30)
    img[ok & (lab == 0)] = (230, 180, 160)
    img[ok & (lab == 2)] = (250, 250, 240)
    img[ok & (lab == 3)] = (30, 40, 90)
    # old arm, mapped into this picture
    ci = np.round((tv - T[0]) / PX).astype(int)
    ri = np.round((Yv[0] - yv) / PX).astype(int)
    okp = (ci >= 0) & (ci < len(T)) & (ri >= 0) & (ri < len(Yv))
    img[ri[okp], ci[okp]] = (230, 30, 30)
    im = Image.fromarray(img)
    dr = ImageDraw.Draw(im)
    pts = [((t - T[0]) / PX, (Yv[0] - (a * t + b)) / PX) for t in (0, 47)]
    dr.line(pts, fill=(250, 220, 0), width=2)
    for tick in range(0, 48, 5):
        dr.text(((tick - T[0]) / PX, 4), f"{tick}", fill=(0, 0, 255))
    dr.text((6, 20), f"{name} {side}: hair black, skin pink, old arm red, arm line yellow; t = mm behind the front", fill=(0, 0, 0))
    tiles.append(np.asarray(im))
    # along the line: what the head surface is, every 1 mm
    prof = []
    for t in np.arange(0, 47, 1.0):
        y = a * t + b
        ci_, ri_ = int((t - T[0]) / PX), int((Yv[0] - y) / PX)
        if 0 <= ri_ < len(Yv) and inside0[ri_, ci_]:
            prof.append(f"{t:.0f}:{'HSWN'[lab[ri_, ci_]] if lab[ri_, ci_] >= 0 else '-'}{xs[ri_, ci_]:.1f}")
        else:
            prof.append(f"{t:.0f}:out")
    print(f"{name} {side}: arm line y = {a:.3f} t + {b:.2f}; old arm ends t={tv.max():.1f}; outer |x| at the end "
          f"{np.median(m[f'{side}_xo'][TM][tv > tv.max() - 1.5]):.2f}")
    print("   head surface along the line (t: label |x|):", " ".join(prof))
np.savez(H / f"sideprof_{name}.npz", **out)
Image.fromarray(np.concatenate(tiles, 0)).save(H / f"sideprof_{name}.png")
