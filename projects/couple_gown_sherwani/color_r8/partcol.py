"""Both parts, coloured by part (bride gold, groom purple) or own labels: python partcol.py parts_dir out.jpg X Y Z HALF yaws [elev]"""
import sys, cv2, numpy as np
from look import Look, panel
a = sys.argv; d = a[1]
zb = np.load(d + "/bride.npz"); zg = np.load(d + "/groom.npz")
V = np.concatenate([zb["v"], zg["v"]]); F = np.concatenate([zb["f"], zg["f"] + len(zb["v"])])
L = np.concatenate([np.full(len(zb["f"]), 3), np.full(len(zg["f"]), 4)])
L2 = np.concatenate([zb["l"], zg["l"]])
lk = Look(V, F, L); lk2 = Look(V, F, L2); p = [float(x) for x in a[3:6]]; half = float(a[6]); yaws = [float(x) for x in a[7].split(",")]
elev = float(a[8]) if len(a) > 8 else 0
cv2.imwrite(a[2], panel([("part", lk, "lit"), ("labels", lk2, "flat")], p, half, yaws, elev, 380), [cv2.IMWRITE_JPEG_QUALITY, 85])
