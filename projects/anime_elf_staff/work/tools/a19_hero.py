"""A19 hero: figure_a18l + staff_a19 (A+B) at the art angle (yaw -20) and front, plus wand close-ups; new metallic gold."""
import sys, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
from PIL import Image
fz = np.load(sys.argv[1] if len(sys.argv) > 1 else "figure_a18l.npz"); sz = np.load(sys.argv[2] if len(sys.argv) > 2 else "staff_a19.npz")
tag = sys.argv[3] if len(sys.argv) > 3 else "a19"
FL = fz["l"].astype(np.int16).copy(); FL[FL == 5] = 3
Vs, Fs, Ls = [fz["v"]], [fz["f"]], [FL]; n = len(fz["v"])
for p in "AB":
    Vs.append(sz[p + "_v"]); Fs.append(sz[p + "_f"] + n); Ls.append(sz[p + "_l"].astype(np.int16)); n += len(sz[p + "_v"])
AV, AF, AL = np.vstack(Vs), np.vstack(Fs), np.concatenate(Ls)
lk = rv.Look(AV, AF, AL)
lo, hi = AV.min(0), AV.max(0); c = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.04
for yw, nm in ((-20, "art_angle"), (0, "front")):
    lk.shot(c, half, yaw=yw, elev=0, W=1400, mode="lit", Hh=2400)[0].save(f"renders/{tag}_hero_{nm}.png")
top = np.array([-14.0, -22.0, 128.0])
tiles = [lk.shot(top, 26, yaw=y, elev=0, W=520, mode="lit")[0] for y in (-20, 0, 60, 180, -90)]
W = sum(t.width for t in tiles); s = Image.new("RGB", (W, 520), "white"); x = 0
for t in tiles: s.paste(t, (x, 0)); x += t.width
s.save(f"renders/{tag}_wand_top.png")
bot = np.array([-5.5, -10.5, 12.0])
tiles = [lk.shot(bot, 12, yaw=y, elev=0, W=360, mode="lit")[0] for y in (-20, 90)]
s = Image.new("RGB", (720, 360), "white"); s.paste(tiles[0], (0, 0)); s.paste(tiles[1], (360, 0)); s.save(f"renders/{tag}_wand_tip.png")
print("ok")
