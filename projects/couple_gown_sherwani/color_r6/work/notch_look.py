import sys; sys.path.insert(0, '.')
import numpy as np, cv2, r6, hmap, snapview
from notch import line_y
d = r6.load("work/st_beard/groom.npz"); c = [float(v) for v in sys.argv[1:4]]; yaw = float(sys.argv[4]); half = float(sys.argv[5]); ppm = int(sys.argv[6])
V, F, L = d["v"], d["f"], d["l"]
sel = r6.ball(V, F, c, 1.6 * half)
pr = hmap.Proj(V, F, c, snapview.view_dir(yaw), [0, 0, 1], half, ppm, sel)
ok = pr.ids >= 0; lab = np.where(ok, L[np.maximum(pr.ids, 0)], -1)
y = line_y(lab, 1, 4)
im = np.zeros((pr.W, pr.W, 3), np.uint8); im[lab == 1] = (30, 30, 30); im[lab == 4] = (130, 70, 130)
for x in range(0, pr.W, ppm // 4): cv2.line(im, (x, 0), (x, 8), (255, 255, 255), 1); cv2.putText(im, f"{(x - pr.W / 2) / ppm:.2f}", (x, 20 + 12 * ((x // (ppm // 4)) % 2)), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (255, 255, 255), 1)
cv2.imwrite(sys.argv[7], im)
print([(round((x - pr.W / 2) / ppm, 2), None if np.isnan(y[x]) else round((y[x] - pr.W / 2) / ppm, 2)) for x in range(0, pr.W, ppm // 8)])
