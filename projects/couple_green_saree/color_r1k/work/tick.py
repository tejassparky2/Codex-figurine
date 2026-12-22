import sys; sys.path.insert(0, '..'); sys.path.insert(0, '.')
import json, numpy as np
import k_common as kc
from k_common import hc, ffcam, rv, r1e
from PIL import Image
who = sys.argv[1]; a0, b0, half = map(float, sys.argv[2:5])
z1 = hc.load(who, kc.WORK / f"{who}_k.npz"); kind = np.load(kc.WORK / f"{who}_k_kind.npy")
lk = hc.look(z1); o, eu, ev, en, _ = hc.frame(who)
c = ffcam.cam(o, eu, ev, en, (a0, b0), half, 600, fov_deg=4.0)
t1 = ffcam.shot(lk, c)
ids = ffcam.ids(lk, c)
lk.set_labels(np.where(kind > 0, 6 + kind % 5, z1["l"]))
t2 = ffcam.shot(lk, c)
r1e.row([t1, t2]).save(kc.WORK / f"tick_{who}.png")
fid = ids[ids >= 0]
u, cnt = np.unique(fid, return_counts=True)
print("faces seen", len(u), "kinds", np.unique(kind[u], return_counts=True), "labels", np.unique(z1["l"][u], return_counts=True))
