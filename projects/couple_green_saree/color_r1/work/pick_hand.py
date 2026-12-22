import sys, json; sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv
from PIL import ImageDraw
z = np.load("projects/couple_green_saree/scan_r1/rough.npz"); V = z["v"].astype(float); F = z["f"]; L = rv.ROUGH2JOB[z["l"]]
lk = rv.Look(V, F, L)
c = V[F].mean(1)
P0 = (-6, -14, 133); half = 13; W = 420
picks = {0: {"him": [(290, 150), (330, 90), (310, 60), (345, 125), (250, 175), (230, 200), (360, 60)],
             "her": [(330, 330), (260, 400), (220, 30), (390, 260)]},
         35: {"him": [(300, 60), (320, 120), (310, 200), (240, 150), (170, 180)],
              "her": [(230, 330), (380, 300)]}}
out = {"him": [], "her": []}
tiles = []
for yaw, d in picks.items():
    ids, cam = lk.ids(P0, half, yaw, 0, W)
    im, _ = lk.shot(P0, half, yaw, 0, W, mode="grey")
    dr = ImageDraw.Draw(im)
    for who, pts in d.items():
        for (u, v) in pts:
            fid = ids[v, u]
            if fid < 0: print("miss", yaw, who, u, v); continue
            out[who].append(c[fid].round(3).tolist())
            col = (0, 0, 255) if who == "him" else (255, 0, 255)
            dr.ellipse((u - 5, v - 5, u + 5, v + 5), outline=col, width=2)
    tiles.append(im)
rv.grid(tiles, 2).save("projects/couple_green_saree/color_r1/work/hand_picks.png")
json.dump(out, open("projects/couple_green_saree/color_r1/work/hand_picks.json", "w"), indent=1)
print(json.dumps(out))
