"""r6_options.jpg: every joint option at yaw 0 / -35 / +90 / 180, the glue seam in cyan.
 r5 = the r5 Voronoi joint (glue_fit slide FAIL);  a = r5 parts with the robe that (a) would move to the serpent in
 magenta (not built);  b = r6b (loops on the saint);  e = r6e (loops as forward pieces)."""
import sys
import numpy as np
sys.path.insert(0, "tools"); import rv, pal
from r6_view import load
rows = []
def row(V, F, L, title):
    lk = rv.Look(V, F, L, pal.PREVIEW_HEX); c = (V.min(0) + V.max(0)) / 2
    return [rv.label(lk.shot(c, 77, y, 0, 330, mode="lit", Hh=470)[0], f"{title} yaw {y}") for y in (0, -35, 90, 180)]
# r5
V, F, L = load(["r5_saint.npz", "r5_serpent.npz"]); rows += row(V, F, L, "r5 (slide FAIL)")
# a: saint outer faces behind the serpent's front-most outer surface (the robe (a) gives to the serpent) in magenta
a, b = np.load("r5_saint.npz"), np.load("r5_serpent.npz")
ca = a["v"][a["f"]].mean(1); cb = b["v"][b["f"]].mean(1); oa = ~a["cap"].astype(bool); ob = ~b["cap"].astype(bool)
G = 0.5; key = lambda c: (np.floor(c[:, 0] / G).astype(int) + 300, np.floor(c[:, 2] / G).astype(int))
SB = np.full((600, 400), 1e9); i, j = key(cb[ob]); np.minimum.at(SB, (i, j), cb[ob, 1])
ia, ja = key(ca); ma = oa & (ca[:, 1] > SB[ia, ja] + 0.3) & (ca[:, 2] > 20)
La = a["l"].astype(np.int64).copy(); La[ma] = 9
V = np.vstack([a["v"], b["v"]]); F = np.vstack([a["f"][oa], b["f"][ob] + len(a["v"])]).astype(np.int64)
L = np.concatenate([La[oa], b["l"][ob].astype(np.int64)]); rows += row(V, F, L, "(a) robe->serpent magenta")
V, F, L = load(["r6b_saint.npz", "r6b_serpent.npz"]); rows += row(V, F, L, "(b) loops on saint")
import glob
V, F, L = load(["r6g_saint.npz", "r6g_serpent.npz", "r6g_pot.npz"] + sorted(glob.glob("r6g_loop*.npz"))); rows += row(V, F, L, "(e) loops as pieces")
rv.grid(rows, 4).save("../renders/r6_options.jpg", quality=88); print("wrote r6_options.jpg")
