"""r9 review sheet: r8 | r9 front + changed pixels; each part alone at the loop zone with the faces whose wall to the glue
joint is under 1.2 mm in MAGENTA (r9_walls.py lists), glue faces cyan.  usage: r9_fixes.py (after r9_walls.py on r8 and r9)"""
import sys, os, json, numpy as np
T = os.environ.get("R9_OUT", "r9")
sys.path[:0] = ["tools", "../../../../scripts"]; import rv, pal
from PIL import Image
rv.GREY = 7
def asm(paths):
    V, F, L = [], [], []; off = 0
    for p in paths:
        z = np.load(p); V.append(z["v"]); F.append(z["f"].astype(np.int64) + off); L.append(z["l"].astype(np.int64)); off += len(z["v"])
    return np.vstack(V), np.vstack(F), np.concatenate(L)
tiles = []
A = asm([f"r8g_{p}.npz" for p in ("saint", "part1", "pot")]); B = asm([f"{T}g_{p}.npz" for p in ("saint", "part1", "pot")])
la = rv.Look(*A, pal.PREVIEW_HEX); lb = rv.Look(*B, pal.PREVIEW_HEX); ctr = (A[0].min(0) + A[0].max(0)) / 2; half = float(np.ptp(A[0][:, 2])) / 2 * 1.04
d = json.load(open(f"{T}_diff.json"))
for yaw in (0, 35, -35):
    ia, ib = la.shot(ctr, half, yaw, 0, 620, mode="lit", Hh=900)[0], lb.shot(ctr, half, yaw, 0, 620, mode="lit", Hh=900)[0]
    k = d[f"yaw{yaw}_el0"]
    tiles += [rv.label(ia, f"r8 yaw {yaw}"), rv.label(ib, f"{T} yaw {yaw}: {k['px_differ']} px differ ({k['px_differ_above_z30']} above z 30)")]
HX = list(pal.PREVIEW_HEX) + ["#20D0D0", "#FF00C8"]
def part(tag, name, thin, views):
    z = np.load(f"{tag}g_{name}.npz"); L = z["l"].astype(np.int64).copy(); cap = z["cap"].astype(bool) | z["newcap"].astype(bool)
    L[cap] = len(pal.PREVIEW_HEX); t = np.load(thin); L[t] = len(pal.PREVIEW_HEX) + 1
    k = rv.Look(z["v"], z["f"].astype(np.int64), L, HX); w = json.load(open("r9_walls_r8.json" if tag == "r8" else f"{T}_walls.json"))[tag + name]
    return [rv.label(k.shot(np.array(cn, float), hf, y, e, 620, mode="lit", Hh=450)[0], f"{tag} {name} yaw {y} el {e}: thin {w['thin_mm2']} mm2 (magenta)") for cn, hf, y, e in views]
vs = [([-28, 5, 57], 16, 180, 20), ([28, 5, 59], 16, 180, 20), ([0, 5, 58], 30, 180, 60)]
vp = [([-28, 5, 57], 16, 0, 20), ([28, 5, 59], 16, 0, 20), ([0, 5, 58], 30, 0, 60)]
for i in range(3):
    tiles += part("r8", "saint", "r9_thin_r8saint.npy", vs[i:i + 1]) + part(T, "saint", f"r9_thin_{T}saint.npy", vs[i:i + 1])
for i in range(3):
    tiles += part("r8", "part1", "r9_thin_r8part1.npy", vp[i:i + 1]) + part(T, "part1", f"r9_thin_{T}part1.npy", vp[i:i + 1])
W = 620; rows = []
for i in range(0, len(tiles), 2):
    h = max(tiles[i].size[1], tiles[i + 1].size[1]); r = Image.new("RGB", (2 * W, h), "white"); r.paste(tiles[i], (0, 0)); r.paste(tiles[i + 1], (W, 0)); rows.append(r)
# front rows side by side (3 pairs) to keep the sheet short
top = Image.new("RGB", (6 * W, rows[0].size[1]), "white")
for i in range(3): top.paste(rows[i], (2 * W * i, 0))
rest = rows[3:]; bot = Image.new("RGB", (6 * W, 2 * 450), "white")
for i, r in enumerate(rest): bot.paste(r, (2 * W * (i % 3), 450 * (i // 3)))
im = Image.new("RGB", (6 * W, top.size[1] + bot.size[1]), "white"); im.paste(top, (0, 0)); im.paste(bot, (0, top.size[1]))
im.save(f"../renders/{T}_fixes.jpg", quality=90); print(im.size)
