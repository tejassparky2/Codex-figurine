"""close-ups from given yaw/elev around a whole-frame point. usage: angle_views.py model.npz out.jpg views.json
views: [[name, x, y, z, half, yaw, elev], ...] (rt.cam_at convention)"""
import json, sys, numpy as np, cv2, rt
z = np.load(sys.argv[1]); sc = rt.Scene(V=z["v"].astype(float), F=z["f"], L=z["l"]); tiles = []
for name, x, y, zz, half, yaw, el in json.load(open(sys.argv[3])):
    tiles.append(rt.label(sc.shot((x, y, zz), half, yaw, el, 400)[0], "%s y%d e%d" % (name, yaw, el)))
cv2.imwrite(sys.argv[2], rt.grid(tiles, 4), [cv2.IMWRITE_JPEG_QUALITY, 92])
