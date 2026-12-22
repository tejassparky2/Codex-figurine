"""close-ups of his RIGHT lens (viewer-left) side, several npz in rows: yaw -30 / -50 / -70 / -90, el 0 and -20.
usage: look_side.py out.png a.npz b.npz ..."""
import sys; sys.path.insert(0, "projects/couple_green_saree/color_r1")
import json, numpy as np, rv
C = "projects/couple_green_saree/color_r1/"
fr = json.load(open(C + "work/frames.json"))["groom"]
o = np.asarray(fr["origin"], float) + np.array([0, 0, -1.0])
eu, en = np.asarray(fr["right"]), np.asarray(fr["normal"])
tiles = []
for path in sys.argv[2:]:
    z = np.load(path); V = z["v"]; F = z["f"]; L = z["l"].astype(np.int16)
    c = V[F].mean(1)
    for side, sg in (("his right", -1), ("his left", 1)):
        p = o + eu * 7.0 * sg + en * 0.5
        keep = np.linalg.norm(c - p, axis=1) < 16
        lk = rv.Look(V, F[keep], L[keep])
        for yaw, el in (((-30, 0), (-55, 0), (-80, 0), (-55, -20)) if sg < 0 else ((20, 0), (45, 0), (70, 0), (45, -20))):
            tiles.append(rv.label(lk.shot(p, 6, yaw, el, 330, mode="lit")[0], f"{path.split('/')[-1][:-4]} {side} y{yaw} e{el}"))
rv.grid(tiles, 8).save(sys.argv[1]); print(sys.argv[1])
