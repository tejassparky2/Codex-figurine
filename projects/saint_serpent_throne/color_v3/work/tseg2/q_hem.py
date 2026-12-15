"""Close-up of the two red/orange hem spots the job gate lists: tseg | tseg2, front and 3/4."""
import sys, numpy as np
sys.path[:0] = [".", "tools", "../../../../scripts"]; import rv, pal
from PIL import Image
def L(p):
    z=np.load(p); return rv.Look(z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64), pal.PREVIEW_HEX)
t=[]
for yaw in (0,-35):
    for p,n in (("tseg_saint.npz","tseg"),("tseg2/f_saint.npz","tseg2")):
        im,_=L(p).shot(np.array((-41.,-24.,26.)),9.0,yaw,0,900,mode="lit"); t.append(rv.label(im.convert("RGB"),f"{n} yaw {yaw}"))
rv.grid(t,2).save("../renders/tseg2_hem_spots.jpg",quality=90)
