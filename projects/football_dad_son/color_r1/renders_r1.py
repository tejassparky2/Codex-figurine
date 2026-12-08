"""color_r1 review renders from the FINAL turned npz (= the exported 3MF triangles and labels), turned back into the
intake frame.  Filament colours, lit, plain background (BRIEF step 6, B2/B4):
  r1_turnaround.png         art | front / right / back / left
  r1_dad_face.png           grey + colour, yaw 0 / +-35 / +-60 / +-90 / 180, plus above (+35) and below (-35); 50 px/mm
  r1_boy_face.png           same for the boy (sunglasses + teeth); 50 px/mm
  r1_watches.png            dad's and boy's watch, yaw 0 / +-35 / +-60 / +-90 / 180
  r1_hands.png              ball hand, hugging hand, dad's front hand
  r1_boots.png              dad's front boot, dad's back boot, boy's boots + socks
  r1_ball.png               ball, 8 yaws + above / below
  r1_sunglasses.png         sunglasses 8 yaws + above / below
usage: renders_r1.py turned.npz turn_deg out_dir"""
import sys, json
sys.path.insert(0, "projects/football_dad_son/color_r1")
import numpy as np, rv
from PIL import Image

src, turn, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
z = np.load(src); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
c_, s_ = np.cos(np.radians(turn)), np.sin(np.radians(turn))
Rz = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
V = V @ Rz.T + np.array([0, 0, 1.0])                             # back to the intake frame (soles cut: z - 1.0)
lk = rv.Look(V, F, L)
art = Image.open("projects/football_dad_son/approved/football_v1.jpg").convert("RGB")
Y8 = (0, -35, 35, -60, 60, -90, 90, 180)

t = rv.turnaround(lk, yaws=(0, 90, 180, 270), W=900, Hh=1000, mode="lit", title="r1 ")
a = art.resize((int(art.size[0] * t.size[1] / art.size[1]), t.size[1]))
im = Image.new("RGB", (t.size[0] + a.size[0], t.size[1]), "white"); im.paste(a, (0, 0)); im.paste(t, (a.size[0], 0))
im.save(f"{out}/r1_turnaround.png")


def face(name, p, half, W):
    tiles = []
    for mode in ("grey", "lit"):
        for y in Y8:
            tiles.append(rv.label(lk.shot(p, half, y, 0, W, mode=mode)[0], f"{name} {mode} y{y}"))
        for el in (35, -35):
            tiles.append(rv.label(lk.shot(p, half, 0, el, W, mode=mode)[0], f"{name} {mode} el{el:+d}"))
    rv.grid(tiles, 10).save(f"{out}/r1_{name}_face.png")


fr = json.load(open("projects/football_dad_son/color_r1/work/frames.json"))["person1"]
face("dad", np.asarray(fr["origin"]) + np.asarray(fr["up"]) * -2.0, 10.0, 1000)        # 50 px/mm
face("boy", np.array([26.4, -31.9, 133.0]), 11.0, 1100)                                 # 50 px/mm


def objs(fname, items, W=500, ys=Y8, extra_el=False):
    tiles = []
    for nm, p, half in items:
        for y in ys:
            tiles.append(rv.label(lk.shot(p, half, y, 0, W, mode="lit")[0], f"{nm} y{y}"))
        if extra_el:
            for el in (35, -35):
                tiles.append(rv.label(lk.shot(p, half, 0, el, W, mode="lit")[0], f"{nm} el{el:+d}"))
    n = len(ys) + (2 if extra_el else 0)
    rv.grid(tiles, n).save(f"{out}/{fname}")


objs("r1_watches.png", [("dad watch", (-39.5, -43.0, 77.0), 9), ("boy watch", (1.0, -14.0, 68.0), 8)])
objs("r1_ball.png", [("ball", (53.4, -14.5, 76.8), 16)], extra_el=True)
objs("r1_sunglasses.png", [("sunglasses", (26.4, -30.0, 136.0), 16)], extra_el=True)
objs("r1_boots.png", [("dad front boot", (-58.0, -30.0, 12.0), 16), ("dad back boot", (-40.0, 45.0, 25.0), 18),
                      ("boy boots+socks", (18.0, -5.0, 14.0), 20)])
objs("r1_hands.png", [("ball hand", (50.0, -10.0, 78.0), 16), ("dad hug hand", (40.0, -10.0, 110.0), 14),
                      ("dad front hand", (-50.0, -40.0, 62.0), 14)])
print("renders ->", out)
