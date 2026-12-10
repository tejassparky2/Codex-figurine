import sys, json, os, numpy as np
sys.path.insert(0, "tools"); import rv
from PIL import Image
J = json.load(open("a3_color.json"))["face_frame"]; o = np.array(J["o"]); ev = np.array(J["up"]); pf = o - 3.0 * ev
files = sys.argv[2:]; looks = []
for f in files:
    z = np.load(f); L = z["l"].astype(np.int16).copy(); L[L == 5] = 3; looks.append((f, rv.Look(z["v"], z["f"], L), z))
z0 = looks[0][2]; ids, _ = rv.Look(z0["v"], z0["f"], np.zeros(len(z0["f"]), np.int16)).ids(pf, 17, 0, 0, 1100, 900)
art = Image.open("renders/a3_art_eyes.png").convert("RGB"); AW, AH = art.size
tiles = []
for nm, (px, py), crop in (("eye_L outer", (195, 400), (0, 60, AW // 3, AH - 30)), ("eye_R outer", (870, 430), (2 * AW // 3, 60, AW, AH - 30))):
    fid = ids[py - 3:py + 4, px - 3:px + 4].ravel(); fid = fid[fid >= 0]; p = z0["v"][z0["f"][fid]].astype(float).mean((0, 1))
    tiles.append(rv.label(art.crop(crop).resize((360, 360)), f"{nm} art"))
    for f, lk, _ in looks: tiles.append(rv.label(lk.shot(p, 3.0, 0, 0, 360, mode="lit")[0], f"{nm} {f[-8:-4]}"))
    for f, lk, _ in looks: tiles.append(rv.label(lk.shot(p, 3.0, (35 if "L" in nm else -35), 0, 360, mode="lit")[0], f"{nm} {f[-8:-4]} yaw"))
rv.grid(tiles, 1 + 2 * len(files)).save(sys.argv[1]); print("ok")
