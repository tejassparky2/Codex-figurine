"""Fixture close-ups: per fixture one row = grey sculpt (yaw of the fixture) + flat filament colours at yaws 0, +-35,
+-60, +-90, 180 (+ the fixture's own view yaw), circle drawn.  Both parts rendered together (what the owner sees).
usage: fxview.py parts_dir out.jpg [ids comma-prefixes] [--W 260] [--half H] [--cmp other_dir]"""
import sys, json, math
from pathlib import Path
import cv2, numpy as np
from look import Look, label

H = Path(__file__).resolve().parent
CIRCLES = H.parents[1] / "circles.json"
YAWS = (0, -35, 35, -60, 60, -90, 90, 180)


def both(d):
    zb = np.load(Path(d) / "bride.npz"); zg = np.load(Path(d) / "groom.npz")
    V = np.concatenate([zb["v"], zg["v"]]); F = np.concatenate([zb["f"], zg["f"] + len(zb["v"])])
    return V, F, np.concatenate([zb["l"], zg["l"]])


def fx_yaw(vd):
    return round(math.degrees(math.atan2(vd[0], vd[1])))


def mark(img, cam, p, r):
    c = cam.project([p])[0]
    rp = max(2, int(r / cam.mm_per_px(c[2])))
    cv2.circle(img, (int(c[0]), int(c[1])), rp, (0, 0, 255), 1)
    return img


def rows_for(looks, fx, W, half=None, yaws=YAWS):
    p = fx["at"]; r = fx["radius"]; h = half or max(2.5, r * 2.6)
    fy = fx_yaw(fx.get("view_dir", [0, 1, 0]))
    ys = list(yaws)
    if fy not in ys:
        ys = [fy] + ys
    out = []
    first = True
    for nm, lk in looks:
        tiles = []
        if first:
            img, cam = lk.shot(p, h, fy, 0, W, "grey"); tiles.append(label(mark(img, cam, p, r), f"grey y{fy}"))
        else:
            tiles.append(np.full((W, W, 3), 255, np.uint8))
        for y in ys:
            img, cam = lk.shot(p, h, y, 0, W, "flat")
            tiles.append(label(mark(img, cam, p, r), f"{nm} y{y}"))
        out.append(np.concatenate(tiles, 1))
        first = False
    bar = np.full((24, out[0].shape[1], 3), 255, np.uint8)
    cv2.putText(bar, fx["id"] + "  " + json.dumps(fx["expect"]), (6, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    return np.concatenate([bar] + out, 0)


if __name__ == "__main__":
    a = sys.argv
    W = int(a[a.index("--W") + 1]) if "--W" in a else 240
    half = float(a[a.index("--half") + 1]) if "--half" in a else None
    cmp = a[a.index("--cmp") + 1] if "--cmp" in a else None
    want = a[3].split(",") if len(a) > 3 and not a[3].startswith("--") else None
    fxs = json.loads(CIRCLES.read_text())["fixtures"]
    if want:
        fxs = [f for f in fxs if any(f["id"].startswith(w) for w in want)]
    looks = []
    if cmp:
        looks.append(("before", Look(*both(cmp))))
    looks.append(("now", Look(*both(a[1]))))
    if cmp:
        looks = [looks[1], looks[0]] if False else looks
    blocks = [rows_for(looks, f, W, half) for f in fxs]
    wmax = max(b.shape[1] for b in blocks)
    blocks = [np.pad(b, ((0, 6), (0, wmax - b.shape[1]), (0, 0)), constant_values=255) for b in blocks]
    cv2.imwrite(a[2], np.concatenate(blocks, 0), [cv2.IMWRITE_JPEG_QUALITY, 85])
    print("wrote", a[2], len(fxs), "fixtures")
