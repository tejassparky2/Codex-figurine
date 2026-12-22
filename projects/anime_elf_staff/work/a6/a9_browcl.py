import sys, json, numpy as np
sys.path.insert(0, "tools"); import rv
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
tiles = []
for f in sys.argv[1:]:
    z = np.load(f); L = z["l"].astype(np.int16).copy(); L[L == 5] = 3; lk = rv.Look(z["v"], z["f"], L)
    for nm, (a, b) in (("brow_L", (-4.5, 7.3)), ("brow_R", (6.5, 7.0))):
        p = o + a * eu + b * ev + 1.0 * en
        for mode in ("flat", "grey"):
            tiles.append(rv.label(lk.shot(p, 3.6, yaw=0, elev=0, W=420, mode=mode)[0], f"{f[-12:]} {nm} {mode}"))
rv.grid(tiles, 4).save("a6/a9_dbg_browcl.png"); print("ok")
