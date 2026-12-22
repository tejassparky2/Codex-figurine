import sys; sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv, job
from PIL import ImageDraw
V, F, L = job.base(); H = job.heads()
lk = rv.Look(V, F, L)
tiles = []
for nm in ("bride", "groom"):
    h = H[nm]; o = h["origin"] - 2.0 * h["up"]
    for mode in ("grey", "flat"):
        im, cam = lk.shot(o, 9.5, h["yaw"], 0, 700, mode=mode)
        d = ImageDraw.Draw(im)
        for e in ("eye_l", "eye_r"):
            ol = np.array(h[e]["outline_uv"]); P = h["origin"] + ol[:, :1] * h["right"] + ol[:, 1:] * h["up"]
            pp = cam.project(P)[:, :2]; d.line([tuple(q) for q in pp] + [tuple(pp[0])], fill=(255, 0, 0), width=1)
            q = cam.project(h[e]["iris"][None])[0]; d.ellipse((q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4), outline=(0, 0, 255))
        # uv grid ticks every 1 mm
        for u in range(-9, 10):
            for v in range(-11, 9):
                q = cam.project((h["origin"] + u * h["right"] + v * h["up"])[None])[0]
                d.point((q[0], q[1]), fill=(0, 160, 0) if (u or v) else (255, 0, 0))
        tiles.append(rv.label(im, f"{nm} {mode} y{h['yaw']:.1f}"))
rv.grid(tiles, 2).save("projects/couple_green_saree/color_r1/work/faces_rough.png")
