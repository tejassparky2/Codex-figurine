"""Render both parts together (what the owner sees) at a point: python both.py parts_dir out.jpg X Y Z HALF yaws [elev] [modes]"""
import sys, cv2, numpy as np
from look import Look, panel
a = sys.argv; d = a[1]
zb = np.load(d + "/bride.npz"); zg = np.load(d + "/groom.npz")
V = np.concatenate([zb["v"], zg["v"]]); F = np.concatenate([zb["f"], zg["f"] + len(zb["v"])]); L = np.concatenate([zb["l"], zg["l"]])
lk = Look(V, F, L); p = [float(x) for x in a[3:6]]; half = float(a[6]); yaws = [float(x) for x in a[7].split(",")]
elev = float(a[8]) if len(a) > 8 else 0; modes = a[9].split(",") if len(a) > 9 else ["lit", "flat", "grey"]
cv2.imwrite(a[2], panel([(m, lk, m) for m in modes], p, half, yaws, elev, 380), [cv2.IMWRITE_JPEG_QUALITY, 85])
