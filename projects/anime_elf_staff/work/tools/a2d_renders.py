"""A2d renders: each item before/after (front + back; sheets from below), adds magenta; 5-view turn of the test union."""
import json, sys, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
J = json.load(open("a2d_add.json")); G = {f["id"]: f for f in json.load(open("gate_a2b_fig/fragile.json"))["features"]}
a = np.load("figure_a2b.npz"); u = np.load("a2d_union_test.npz")
lb = rv.Look(a["v"], a["f"], a["l"].astype(np.int16))
UL = u["l"].astype(np.int16); UM = UL.copy(); UM[u["kind"] == 20] = 8
lu = rv.Look(u["v"], u["f"], UL); lm = rv.Look(u["v"], u["f"], UM)
tiles = []
for it in J["items"]:
    nm = it["name"]; fid = int(nm.split("gate#")[1].split()[0].rstrip(")"))
    p = np.array(G[fid]["centre"])
    if "hair" in nm:
        half = 4.5; views = [(0, 0), (180, 0), (90 if p[0] > 0 else -90, 0)]
    else:
        half = 22; views = [(0, -60), (180, -60)]
    for yw, el in views:
        tiles.append(rv.label(lb.shot(p, half, yaw=yw, elev=el, W=360, mode="lit")[0], f"#{it['item']} BEFORE y{yw} e{el}"))
        tiles.append(rv.label(lu.shot(p, half, yaw=yw, elev=el, W=360, mode="lit")[0], f"#{it['item']} AFTER y{yw} e{el}"))
        tiles.append(rv.label(lm.shot(p, half, yaw=yw, elev=el, W=360, mode="lit")[0], f"#{it['item']} add=magenta"))
rv.grid(tiles, 6).save("renders/a2d_items.png")
t = rv.turnaround(lu, yaws=(0, 35, -35, 90, 180, 270), W=420, Hh=900, mode="lit", title="A2d test union ")
t.save("renders/a2d_union_turn.png")
t2 = rv.turnaround(lm, yaws=(0, 35, -35, 180), W=420, Hh=900, mode="lit", title="A2d adds magenta ")
t2.save("renders/a2d_union_turn_magenta.png"); print("ok")
