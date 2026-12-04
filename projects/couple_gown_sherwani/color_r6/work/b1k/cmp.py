"""Compare variants side by side: grey | out | variant... at given views (full bride + groom).
usage: cmp.py out.jpg var[:back] ... """
import sys
from pathlib import Path
import numpy as np, cv2
H = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(H)); sys.path.insert(0, str(H / "work" / "b1k"))
import r6, crop, exp, run, views
from look import label

SPOTS = [((-17.0, -15.0, 94.0), 3.0, (0, -20, -35, -50)), ((-14.0, -15.0, 93.0), 6.0, (0, -35, 35, -60))]

if __name__ == "__main__":
    out = sys.argv[1]; vs = sys.argv[2:]
    d0 = r6.load(H / "out" / "bride.npz")
    ds = [("out", d0)]
    for v in vs:
        nm, _, b = v.partition(":")
        if b: run.BACK = float(b)
        d1, _ = crop.on_crop(d0, exp.C, 5.0, run.VARS[nm], log=lambda *a: None)
        print(v); exp.check(exp.crop(d1), ("r6.B1",))
        ds.append((v, d1))
    looks = [(n, views.look_of(d)) for n, d in ds]
    rows = []
    for p, half, yaws in SPOTS:
        rows.append(np.concatenate([label(looks[0][1].shot(p, half, y, 0, 320, "grey")[0], f"grey y{y}") for y in yaws], 1))
        for n, lk in looks:
            rows.append(np.concatenate([label(lk.shot(p, half, y, 0, 320, "flat")[0], f"{n} y{y}") for y in yaws], 1))
    cv2.imwrite(out, np.concatenate(rows, 0), [cv2.IMWRITE_JPEG_QUALITY, 86])
