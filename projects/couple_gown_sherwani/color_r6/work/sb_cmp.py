"""before / after panels of one spot: sb_cmp.py before.npz after.npz out.jpg X Y Z HALF yaws"""
import sys; sys.path.insert(0, ".")
import cv2, numpy as np
from look import Look, panel
a = sys.argv
zs = [np.load(a[1]), np.load(a[2])]
p = [float(x) for x in a[4:7]]; half = float(a[7]); yaws = [float(x) for x in a[8].split(",")]
lk = [(n, Look(z["v"], z["f"], z["l"]), "flat") for n, z in zip(("before", "after"), zs)]
cv2.imwrite(a[3], panel(lk, p, half, yaws, 0, 360), [cv2.IMWRITE_JPEG_QUALITY, 85])
