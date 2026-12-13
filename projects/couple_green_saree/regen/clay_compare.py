"""Grey-clay comparison of two Tripo GLBs of the couple (old vs new), scaled to 150 mm, z-up, front = -y.
usage: python regen/clay_compare.py OLD.glb NEW.glb OUT_PREFIX
writes OUT_PREFIX_full.jpg (front/left/back/right), _faces.jpg (head close-ups at yaw 0/+45/-45), _feet.jpg.
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent / "color_r1"))
import rv  # noqa: E402
sys.path.insert(0, str(H.parents[2] / "scripts"))
import glbread  # noqa: E402


def load(p):
    V, F, _ = glbread.load_colored(p)
    V = V[:, [0, 2, 1]] * np.array([1, -1, 1.0])
    V -= [V[:, 0].mean(), V[:, 1].mean(), V[:, 2].min()]
    V *= 150.0 / V[:, 2].max()
    return V, F


def row(tiles, label):
    w = sum(t.width for t in tiles); h = max(t.height for t in tiles)
    im = Image.new("RGB", (w, h + 30), "white"); x = 0
    for t in tiles:
        im.paste(t, (x, 30)); x += t.width
    ImageDraw.Draw(im).text((8, 8), label, fill=(0, 0, 0))
    return im


def stack(rows):
    w = max(r.width for r in rows); h = sum(r.height for r in rows)
    im = Image.new("RGB", (w, h), "white"); y = 0
    for r in rows:
        im.paste(r, (0, y)); y += r.height
    return im


def main(old, new, out):
    looks = []
    for p in (old, new):
        V, F = load(p); looks.append((Path(p).stem, V, rv.Look(V, F, np.zeros(len(F)))))
    full, faces, feet = [], [], []
    for name, V, lk in looks:
        c = [0, 0, 75]
        full.append(row([lk.shot(c, 80, y, 0, 420, "grey", Hh=840)[0] for y in (0, 90, 180, 270)],
                        f"{name}: front / 90 (their right, groom side) / back / 270 (their left, bride side)"))
        top = V[V[:, 2] > 150 * 0.80]
        hc = [float(np.median(top[:, 0])), 0, 150 * 0.87]
        faces.append(row([lk.shot(hc, 24, y, 0, 600, "grey")[0] for y in (0, 45, -45)], f"{name}: heads 0 / +45 / -45"))
        feet.append(row([lk.shot([0, 0, 8], 40, y, 15, 520, "grey", Hh=300)[0] for y in (0, 90, 270)],
                        f"{name}: feet 0 / 90 / 270"))
    for rows, suf in ((full, "full"), (faces, "faces"), (feet, "feet")):
        stack(rows).save(f"{out}_{suf}.jpg", quality=88)
    print("wrote", out + "_{full,faces,feet}.jpg")


if __name__ == "__main__":
    main(*sys.argv[1:4])
