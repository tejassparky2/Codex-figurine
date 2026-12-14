"""PORT q-round B: seed points for q_hair.py, picked on the q_hairprobe yaw-70 side maps (QH_HALF 8, QH_U 8, QH_V 0.5,
P 40) by pixel (x, y of the 640 px tile) -> 3D face centroid.  usage: q_seeds.py IN.npz OUT.json"""
import sys, json, os
import numpy as np
import j_common as jc
from j_common import hmap
P, HALF, UC, VC, YAW = 40, 8.0, 8.0, 0.5, 70.0
PICK = {  # side: {"hair": [(x, y)], "skin": [(x, y)]}
    "l": {"hair": [(275, 410), (262, 465)], "skin": [(215, 470), (100, 420), (400, 560), (520, 380)]},
    "r": {"hair": [(405, 445), (398, 478)], "skin": [(465, 480), (560, 430), (200, 450), (400, 585)]},
}
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); per = z["person"]
o, R, U, N, _ = jc._frame("bride")
cen = V[F].mean(1); q = cen - o; u, v = q @ R, q @ U
out = {}
for s, sg in (("l", -1), ("r", 1)):
    th = np.radians(YAW); nd = np.cos(th) * N + sg * np.sin(th) * R; nd /= np.linalg.norm(nd)
    k = (per == 1) & (np.abs(u - sg * UC) < 0.8) & (np.abs(v - VC) < 0.8)
    at = cen[k][np.argmax(cen[k] @ nd)]
    sel = (per == 1) & (np.linalg.norm(cen - at, axis=1) < HALF * 2.2)
    pr = hmap.Proj(V, F, at, nd, U, HALF, P, sel)
    d = {"at": at.round(4).tolist(), "n": nd.round(6).tolist()}
    for kind, pts in PICK[s].items():
        d[kind] = []
        for x, y in pts:
            f = pr.ids[y, x]
            assert f >= 0, (s, kind, x, y)
            d[kind].append(cen[f].round(4).tolist())
            print(s, kind, (x, y), "u %.2f v %.2f label %d" % (u[f], v[f], z["l"][f]))
    out[s] = d
json.dump(out, open(sys.argv[2], "w"), indent=1)
