"""A17g hand fit close-ups: both fists with the designed rod in place (front, art angle) + a cut through each socket
(front half removed in a slab round the fist, seen from the front) -> renders/a17g_fists.png"""
import sys, json, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
G = json.load(open("a2c_frame.json")); m, d = np.array(G["m"]), np.array(G["d"])
fz, sz = np.load("figure_a17f.npz"), np.load("staff_a17g.npz")
FL = fz["l"].astype(np.int16).copy(); FL[FL == 5] = 3
AV = np.vstack([fz["v"], sz["v"]]).astype(np.float64); AF = np.vstack([fz["f"], sz["f"] + len(fz["v"])]); AL = np.r_[FL, sz["l"].astype(np.int16)]
c = AV[AF].mean(1)
tiles = []
for nm, tc in (("lower fist", -5.3), ("upper fist", 21.0)):
    p = m + tc * d
    lk = rv.Look(AV, AF, AL)
    for yw in (0, -20, 90, 180):
        im, _ = lk.shot(p, 9, yw, 0, 420, mode="lit"); tiles.append(rv.label(im, f"{nm} y{yw}"))
    keep = ~((c[:, 1] < p[1]) & (np.abs((c - m) @ d - tc) < 9))          # remove the front half (world -y) round the fist
    lk2 = rv.Look(AV, AF[keep], AL[keep])
    im, _ = lk2.shot(p, 9, 0, 0, 420, mode="lit"); tiles.append(rv.label(im, f"{nm} CUT (front half removed)"))
rv.grid(tiles, 5).save("renders/a17g_fists.png"); print("ok")
