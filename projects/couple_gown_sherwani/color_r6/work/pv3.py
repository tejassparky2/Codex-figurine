"""labels | protect | grey at a spot: pv3.py part.npz out.jpg X Y Z HALF yaws [elev] [W]"""
import sys; sys.path.insert(0, '.')
import cv2, numpy as np
from look import Look, label
a = sys.argv; pf = a[a.index("--prot") + 1] if "--prot" in a else None; a = [x for x in a if x not in ("--prot", pf)]
z = np.load(a[1]); L = z["l"].copy(); L2 = L.copy(); PR = np.load(pf) if pf else z["protect"]
L2[PR & (L == 0)] = 3; L2[PR & (L == 1)] = 4; L2[PR & (L == 2)] = 4
p = [float(x) for x in a[3:6]]; half = float(a[6]); yaws = [float(x) for x in a[7].split(",")]
elev = float(a[8]) if len(a) > 8 else 0; W = int(a[9]) if len(a) > 9 else 360
lk = Look(z["v"], z["f"], L); rows = []
for nm, LL, mode in (("labels", L, "flat"), ("prot skin=gold blk=purple", L2, "flat"), ("grey", L, "grey")):
    lk.set_labels(LL)
    rows.append(np.concatenate([label(lk.shot(p, half, y, elev, W, mode)[0], f"{nm} y{int(y)}") for y in yaws], 1))
cv2.imwrite(a[2], np.concatenate(rows, 0), [cv2.IMWRITE_JPEG_QUALITY, 88])
