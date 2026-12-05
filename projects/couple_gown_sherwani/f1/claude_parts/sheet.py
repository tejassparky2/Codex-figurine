"""Group review sheet: for each spot three rows (grey sculpt | before | after, flat filament colours) at yaw 0, +-35,
+-60, +-90, 180, both parts rendered together (what the owner sees).
usage: sheet.py out.jpg before_dir after_dir "X,Y,Z,HALF[,elev]" ["X,Y,Z,HALF" ...] [--yaws 0,-35,35] [--W 260]"""
import sys
import cv2, numpy as np
from look import Look, label

YAWS = (0, -35, 35, -60, 60, -90, 90, 180)


def both(d):
    zb = np.load(d + "/bride.npz"); zg = np.load(d + "/groom.npz")
    V = np.concatenate([zb["v"], zg["v"]]); F = np.concatenate([zb["f"], zg["f"] + len(zb["v"])])
    return V, F, np.concatenate([zb["l"], zg["l"]])


if __name__ == "__main__":
    a = sys.argv; out, bd, ad = a[1], a[2], a[3]
    yaws = [float(x) for x in a[a.index("--yaws") + 1].split(",")] if "--yaws" in a else YAWS
    W = int(a[a.index("--W") + 1]) if "--W" in a else 260
    spots = [s for s in a[4:] if s.count(",") >= 3 and not s.startswith("--") and a[a.index(s) - 1] not in ("--yaws", "--W")]
    lb = Look(*both(bd)); la = Look(*both(ad))
    blocks = []
    for sp in spots:
        q = [float(x) for x in sp.split(",")]; p, half = q[:3], q[3]; elev = q[4] if len(q) > 4 else 0
        rows = []
        for nm, lk, mode in (("grey", la, "grey"), ("before", lb, "flat"), ("after", la, "flat")):
            rows.append(np.concatenate([label(lk.shot(p, half, y, elev, W, mode)[0], f"{nm} y{int(y)}") for y in yaws], 1))
        blocks.append(np.concatenate(rows, 0))
        blocks.append(np.full((6, blocks[-1].shape[1], 3), 255, np.uint8))
    cv2.imwrite(out, np.concatenate(blocks, 0), [cv2.IMWRITE_JPEG_QUALITY, 82])
