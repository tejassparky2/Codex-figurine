"""watch close-up: depth map + shaded + labels, with circle overlay. usage: watch_view.py model.npz out.jpg tx ty tz yaw half [cx cy r1 r2 ...]"""
import sys, numpy as np, cv2, rt, math
a = sys.argv; z = np.load(a[1]); V = z["v"].astype(float); F = z["f"]; L = z["l"]
tgt = tuple(float(x) for x in a[3:6]); yaw = float(a[6]); half = float(a[7]); circ = [float(x) for x in a[8:]]
sc = rt.Scene(V=V, F=F, L=L); cam = rt.cam_at(tgt, half, yaw, 0, 400); ids = np.asarray(sc.R.ids(cam)).astype(np.int64); ids[ids >= len(F)] = -1
r = math.radians(yaw); d = np.array([math.sin(r), math.cos(r), 0]); c = V[F].mean(1)
dep = np.where(ids >= 0, (c[np.maximum(ids, 0)] - tgt) @ d, np.nan)
lo, hi = np.nanpercentile(dep, 2), np.nanpercentile(dep, 50)
g = np.nan_to_num(np.clip((dep - lo) / (hi - lo), 0, 1), nan=1); img = cv2.applyColorMap((255 * (1 - g)).astype(np.uint8), cv2.COLORMAP_JET)
sh = sc.shot(tgt, half, yaw, 0, 400)[0].copy()
for k in range(0, 400, 50):
    for im in (img, sh): cv2.line(im, (k, 0), (k, 399), (255, 255, 255), 1); cv2.line(im, (0, k), (399, k), (255, 255, 255), 1)
for i in range(2, len(circ), 1):
    for im in (img, sh): cv2.circle(im, (int(circ[0]), int(circ[1])), int(circ[i]), (255, 255, 255), 1)
cv2.imwrite(a[2], np.hstack([img, sh]))
