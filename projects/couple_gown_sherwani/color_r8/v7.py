"""r7 viewer: spots of one or more npz folders (both parts rendered together), rows = folders x modes, columns = yaws.
usage: v7.py out.jpg "X,Y,Z,HALF[,elev]" [--dirs d1,d2] [--modes grey,flat] [--yaws 0,20,-35,35] [--W 300] [--part bride|groom]
Look yaw +35 = camera on the figure's right side (screen left); the owner's hero view is yaw +20."""
import sys
import cv2, numpy as np
from look import Look, label


def load(d, part=None):
    parts = [part] if part else ["bride", "groom"]
    Vs, Fs, Ls, off = [], [], [], 0
    for p in parts:
        z = np.load(f"{d}/{p}.npz")
        Vs.append(z["v"]); Fs.append(z["f"] + off); Ls.append(z["l"]); off += len(z["v"])
    return np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ls)


def shot(lk, p, half, y, elev, W, m):
    if m != "ovl":
        return lk.shot(p, half, y, elev, W, m)[0]
    g = lk.shot(p, half, y, elev, W, "grey")[0].copy(); f = lk.shot(p, half, y, elev, W, "flat")[0].astype(int)
    e = (np.abs(np.diff(f, axis=0, prepend=f[:1])).sum(2) > 40) | (np.abs(np.diff(f, axis=1, prepend=f[:, :1])).sum(2) > 40)
    g[e] = (0, 0, 255)
    return g


def arg(a, k, dflt):
    return a[a.index(k) + 1] if k in a else dflt


if __name__ == "__main__":
    a = sys.argv; out = a[1]
    spots = [s for i, s in enumerate(a[2:], 2) if s.count(",") >= 3 and a[i - 1] not in ("--dirs", "--modes", "--yaws")]
    dirs = arg(a, "--dirs", "../color_r6/out").split(",")
    modes = arg(a, "--modes", "grey,flat").split(",")
    yaws = [float(x) for x in arg(a, "--yaws", "0,20,-35,35,-60,60,-90,90").split(",")]
    W = int(arg(a, "--W", "300")); part = arg(a, "--part", None)
    looks = [Look(*load(d, part)) for d in dirs]
    blocks = []
    for sp in spots:
        q = [float(x) for x in sp.split(",")]; p, half = q[:3], q[3]; elev = q[4] if len(q) > 4 else 0
        rows = []
        for di, lk in enumerate(looks):
            for m in modes:
                if m == "grey" and di > 0:
                    continue
                tag = "grey" if m == "grey" else f"{dirs[di].split('/')[-2] if dirs[di].endswith('out') else dirs[di].split('/')[-1]}:{m}"
                rows.append(np.concatenate([label(shot(lk, p, half, y, elev, W, m), f"{tag} y{int(y)}") for y in yaws], 1))
        blocks.append(np.concatenate(rows, 0)); blocks.append(np.full((6, blocks[-1].shape[1], 3), 255, np.uint8))
    cv2.imwrite(out, np.concatenate(blocks, 0), [cv2.IMWRITE_JPEG_QUALITY, 85])
    print("wrote", out)
