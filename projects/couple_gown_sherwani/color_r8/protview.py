"""protect mask / cap overlay: python protview.py part.npz out.jpg X Y Z HALF yaws"""
import sys, cv2, numpy as np
from look import Look, panel
a = sys.argv; z = np.load(a[1]); L = z["l"].copy(); L2 = L.copy(); L2[z["protect"]] = 4; L2[z["cap"]] = 2
lk = Look(z["v"], z["f"], L); lk2 = Look(z["v"], z["f"], L2)
p = [float(x) for x in a[3:6]]; half = float(a[6]); yaws = [float(x) for x in a[7].split(",")]
cv2.imwrite(a[2], panel([("labels", lk, "flat"), ("protect=purple cap=white", lk2, "flat")], p, half, yaws, 0, 420), [cv2.IMWRITE_JPEG_QUALITY, 85])
