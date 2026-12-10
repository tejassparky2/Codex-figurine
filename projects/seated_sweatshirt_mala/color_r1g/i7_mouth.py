"""quick mouth crop at the owner view (yaw 0/+20/-20) for one npz -> renders/<tag>_mouth.png. usage: i7_mouth.py in.npz tag"""
import sys
from pathlib import Path
HG = Path(__file__).resolve().parent
sys.path.insert(0, str(HG.parent / "color_r1"))
import numpy as np, job  # noqa
sys.path.insert(0, str(job.H / "tools"))
import rv  # noqa
from PIL import Image  # noqa
z = np.load(sys.argv[1]); lk = rv.Look(z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int16))
h = job.head(); o, U = h["origin"], h["up"]
ims = [lk.shot(o - U * 16.0, 12.0, yy, 0, 900, mode="lit", ss=2)[0] for yy in (0.0, 30.0, -30.0)]
H = max(i.size[1] for i in ims); T = Image.new("RGB", (sum(i.size[0] for i in ims), H), "white"); x = 0
for i in ims: T.paste(i, (x, 0)); x += i.size[0]
T.save(HG / "renders" / f"{sys.argv[2]}_mouth.png"); print("ok")
