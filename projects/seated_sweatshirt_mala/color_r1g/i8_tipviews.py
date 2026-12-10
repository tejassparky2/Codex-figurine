"""close-ups of both moustache tips, each seen from its own side (yaw +-55) and front. usage: i8_tipviews.py in.npz tag"""
import sys, json
from pathlib import Path
HG = Path(__file__).resolve().parent
sys.path.insert(0, str(HG.parent / "color_r1"))
import numpy as np, job  # noqa
sys.path.insert(0, str(job.H / "tools"))
import rv  # noqa
from PIL import Image  # noqa
z = np.load(sys.argv[1]); V = z["v"].astype(float); lk = rv.Look(V, z["f"].astype(np.int64), z["l"].astype(np.int16))
h = job.head(); o, eu, ev, en = h["origin"], h["right"], h["up"], h["normal"]
SC = job.s0()["scale"]; mi = json.load(open(job.JOBD / "intake/measure.json"))["heads"]["person1"]
ims = []
for key, yaws in (("left_uv", (0.0, -55.0, 55.0)), ("right_uv", (0.0, -55.0, 55.0))):
    cn = np.array(mi["mouth"][key]) * SC
    q = V - o; d = np.hypot(q @ eu - cn[0], q @ ev - cn[1]); p = V[np.argmin(d - 1e-3 * (q @ en))]
    for yy in yaws:
        ims.append(rv.label(lk.shot(p, 4.0, yy, 0, 600, mode="lit", ss=2)[0], f"{key} yaw {yy:+.0f}"))
H = max(i.size[1] for i in ims); W = sum(i.size[0] for i in ims[:3])
T = Image.new("RGB", (W, 2 * H), "white")
for k, im in enumerate(ims): T.paste(im, ((k % 3) * ims[0].size[0], (k // 3) * H))
T.save(HG / "renders" / f"{sys.argv[2]}_tips.png"); print("ok")
