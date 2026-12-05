"""Region close-ups for several part dirs: one block per spot, rows = grey (first dir) + flat per dir, cols = yaws.
usage: regview.py out.jpg "X,Y,Z,HALF[,elev]" [...] --dirs a,b,c [--names n1,n2,n3] [--yaws 0,-35,35] [--W 300]"""
import sys
from pathlib import Path
import cv2, numpy as np
from look import Look, label
from fxview import both

YAWS = (0, -35, 35, -60, 60, -90, 90, 180)

if __name__ == "__main__":
    a = sys.argv
    out = a[1]
    dirs = a[a.index("--dirs") + 1].split(",")
    names = a[a.index("--names") + 1].split(",") if "--names" in a else [Path(d).name for d in dirs]
    yaws = [float(x) for x in a[a.index("--yaws") + 1].split(",")] if "--yaws" in a else YAWS
    W = int(a[a.index("--W") + 1]) if "--W" in a else 260
    grey = "--nogrey" not in a
    opts = {"--dirs", "--names", "--yaws", "--W"}
    spots = [s for i, s in enumerate(a[2:], 2) if s.count(",") >= 3 and a[i - 1] not in opts]
    looks = [(n, Look(*both(d))) for n, d in zip(names, dirs)]
    blocks = []
    for sp in spots:
        q = [float(x) for x in sp.split(",")]; p, half = q[:3], q[3]; elev = q[4] if len(q) > 4 else 0
        rows = []
        if grey:
            rows.append(np.concatenate([label(looks[0][1].shot(p, half, y, elev, W, "grey")[0], f"grey y{int(y)}") for y in yaws], 1))
        for nm, lk in looks:
            rows.append(np.concatenate([label(lk.shot(p, half, y, elev, W, "flat")[0], f"{nm} y{int(y)}") for y in yaws], 1))
        blocks.append(np.concatenate(rows, 0)); blocks.append(np.full((6, blocks[-1].shape[1], 3), 255, np.uint8))
    cv2.imwrite(out, np.concatenate(blocks, 0), [cv2.IMWRITE_JPEG_QUALITY, 82])
    print("wrote", out)
