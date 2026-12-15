import sys, numpy as np
sys.path.insert(0, "tools"); import rv, pal
t = []
for nm in ("r5ec_saint", "r5ec2_saint"):
    z = np.load(nm + ".npz"); k = rv.Look(z["v"], z["f"], z["l"].astype(np.int16), pal.PREVIEW_HEX)
    for c, y in (([0, -10.5, 121], 0), ([0, -10.5, 121], 35), ([-4.2, -10.9, 116.8], 0), ([4.2, -10.9, 116.8], -35)):
        t.append(rv.label(k.shot(np.array(c, float), 3.5, y, 0, 420, mode="lit")[0], f"{nm} {c} y{y}"))
rv.grid(t, 4).save("look/face_ec.jpg", quality=88)
