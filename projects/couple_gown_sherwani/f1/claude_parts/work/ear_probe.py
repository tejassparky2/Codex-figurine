import sys, numpy as np, cv2, r6, hmap, relief, crop, speed
from scipy import ndimage as ndi
d = r6.load(sys.argv[1]); at = np.array([-23.875, -8.225, 88.0])
V, F, fid, vid = speed.crop(d['v'], d['f'], at, 6.0); L = d['l'][fid]; cen = V[F].mean(1)
n = relief.frame_normal(V, F, r6.ball(V, F, at, 1.5, cen)); print('normal', n.round(3))
ppm = 80; half = 2.5
for name, nn in (('frame', n), ('front', np.array([0, -1.0, 0]))):
    pr = hmap.Proj(V, F, at, nn, [0, 0, 1], half, ppm, None)
    ok = pr.ids >= 0; lab = np.where(ok, L[np.maximum(pr.ids, 0)], -1)
    H = np.where(ok, pr.H, np.nanmin(pr.H[ok]) - 2).astype(np.float32)
    out = []
    for om in (0.4, 0.7):
        k = int(om * ppm); se = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1))
        rel = np.where(ok, H - cv2.morphologyEx(H, cv2.MORPH_OPEN, se), 0)
        v = hmap.vis(np.clip(rel, 0, 0.3), 0, 0.3); hmap.contour(v, lab == 3, (0, 200, 255)); out.append(v)
    crb = np.clip(np.nan_to_num(hmap.crease(pr.H, ppm, 0.03)), 0, 30)
    e = cv2.cvtColor(np.clip(crb * 20, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR); hmap.contour(e, lab == 3, (0, 200, 255)); out.append(e)
    pal = np.array([[168,186,230],[16,14,14],[255,255,255],[51,204,255],[131,76,133]],np.uint8)
    li = np.full(lab.shape + (3,), 240, np.uint8); li[ok] = pal[lab[ok]]
    fx, fy, _ = pr.pix(np.array([[-23.875, -8.225, 88.712]])); cv2.circle(li, (int(fx[0]), int(fy[0])), int(0.5 * ppm), (0, 0, 255), 1)
    out.append(li)
    cv2.imwrite(f'work/ear_{name}.jpg', np.concatenate(out, 1))
