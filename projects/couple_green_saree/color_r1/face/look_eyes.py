"""eye close-ups in a head's face frame: grey | lit labels, per eye, at elev 0 / +25 / -20 and yaw +-30.
usage: look_eyes.py npz who out.png [half]"""
import sys; sys.path.insert(0, "projects/couple_green_saree/color_r1/face"); sys.path.insert(0, "projects/couple_green_saree/color_r1")
import json, numpy as np, rv, ffcam
npz, who, out = sys.argv[1:4]
half = float(sys.argv[4]) if len(sys.argv) > 4 else 2.6
pid = 0 if who == "groom" else 1
o, eu, ev, en, D = ffcam.frame(who)
z = np.load(npz); V = z["v"]; F = z["f"]; L = z["l"].astype(np.int16); P = z["person"]
try:
    gl = np.load(npz.replace(".npz", "_glasses.npy"))
except Exception:
    gl = np.zeros(len(F), bool)
keep = (P == pid) & ~gl
lk = rv.Look(V, F[keep], L[keep])
info = json.load(open("projects/couple_green_saree/color_r1/face/s4b.json")).get(who, {}).get("eyes", {})
cs = info.get("iris_centres_ab", [[-D / 2, 0], [D / 2, 0]])
tiles = []
for (ia, ib) in cs:
    for yaw, el in ((0, 0), (0, 25), (0, -20), (30, 0), (-30, 0)):
        c = ffcam.cam(o, eu, ev, en, (ia, ib + 0.5), half, 500, yaw=yaw, elev=el)
        if yaw == 0 and el == 0:
            tiles.append(rv.label(ffcam.shot(lk, c, "grey"), f"grey a{ia:+.1f}"))
        tiles.append(rv.label(ffcam.shot(lk, c, "lit"), f"{who} y{yaw} e{el}"))
rv.grid(tiles, 6).save(out)
print(out)
