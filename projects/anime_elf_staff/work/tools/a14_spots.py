import sys, json, numpy as np
sys.path.insert(0, "tools"); import rv
J = json.load(open("a3_color.json"))["face_frame"]; o = np.array(J["o"]); ev = np.array(J["up"]); pf = o - 3.0 * ev
SP = [(n, p) for n, p in [("R spike", (905, 320)), ("R inner-lower", (690, 465)), ("L outer corner", (178, 385))] if n in __import__("os").environ.get("SPOTS", "R spike,R inner-lower,L outer corner")]
OUTP = sys.argv[1]; files = sys.argv[2:]
looks = []
for f in files:
    z = np.load(f); L = z["l"].astype(np.int16).copy(); L[L == 5] = 3; looks.append((f, rv.Look(z["v"], z["f"], L), z))
z0 = looks[0][2]
ids, _ = rv.Look(z0["v"], z0["f"], np.zeros(len(z0["f"]), np.int16)).ids(pf, 17, 0, 0, 1100, 900)
clay = rv.Look(z0["v"], z0["f"], np.zeros(len(z0["f"]), np.int16), hexes=["#B9B9B9"])
tiles = []
for nm, (px, py) in SP:
    fid = ids[py - 3:py + 4, px - 3:px + 4].ravel(); fid = fid[fid >= 0]
    p = z0["v"][z0["f"][fid]].astype(float).mean((0, 1))
    tiles.append(rv.label(clay.shot(p, 2.5, 0, 0, 400, mode="lit")[0], f"{nm} clay"))
    for f, lk, _ in looks:
        tiles.append(rv.label(lk.shot(p, 2.5, 0, 0, 400, mode="lit")[0], f"{nm} {f.split('/')[-1][7:-4]}"))
rv.grid(tiles, 1 + len(files)).save(OUTP); print("ok")
