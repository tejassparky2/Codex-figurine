"""Close-ups of autocheck findings on a PART npz (world part coords), camera along the surface normal at the spot.
usage: spots_view.py part.npz check.json out.png [MIN=0.5]"""
import json, math, sys, numpy as np, cv2
from scipy.spatial import cKDTree
import rt
from pipeline.camera import Camera
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64)
sc = rt.Scene(V=V, F=F, L=z["l"]); MIN = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
f = json.load(open(sys.argv[2]))["rounds"][0]
sp = [x for x in f if x["kind"] in ("island", "strand", "contact") and x["area_mm2"] >= MIN and not (x["from"] == 3 and x["to"] == 4)]
c = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); T = cKDTree(c); tiles = []
for x in sp:
    at = np.array(x["at"]); idx = T.query_ball_point(at, 1.0); nn = n[idx].sum(0); nn /= np.linalg.norm(nn)
    d = -nn; up = np.array([0, 0, 1.0]) - d[2] * d; up /= np.linalg.norm(up); r = np.cross(d, up)
    half = 2.5; dist = 300.0
    cam = Camera((at - d * dist).tolist(), d.tolist(), r.tolist(), up.tolist(), 2 * math.atan(half / dist), 360, 360, near=dist - 40, far=dist + 40)
    img = cv2.cvtColor(sc.R.colour(cam, lit=True), cv2.COLOR_RGB2BGR); cv2.circle(img, (180, 180), int(0.6 / (2 * half) * 360), (0, 0, 255), 1)
    tiles.append(rt.label(img, "%s %d->%d %.2f" % (x["kind"], x["from"], x["to"], x["area_mm2"])))
cv2.imwrite(sys.argv[3], rt.grid(tiles, 4) if tiles else np.zeros((10, 10, 3), np.uint8))
print(len(sp), "spots")
