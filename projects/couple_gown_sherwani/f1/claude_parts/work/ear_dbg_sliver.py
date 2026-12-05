import numpy as np, json, r6, relief, hmap, sp_earring, cv2
from scipy import ndimage as ndi
cfg = {f['id']: f for f in json.load(open('small_parts.json'))['features']}; feat = cfg['bride_R_earring']
d0 = r6.load('../fast_b0/parts130/bride.npz'); d1 = r6.load('work/e1.npz')
c = np.array(feat['at']); V, F = d0['v'], d0['f']; cen = V[F].mean(1)
n = relief.frame_normal(V, F, r6.ball(V, F, c, 1.0, cen))
pr, B, near, sel, rep = sp_earring.trace(d0, c, n, feat)
print('normal', n.round(3), rep)
V1, F1, L1 = d1['v'], d1['f'], d1['l']; C1 = V1[F1].mean(1); N1, A1 = r6.normals(V1, F1)
m = (np.linalg.norm(C1 - [-21.51, -9.64, 86.11], axis=1) < 0.6) & (L1 == 0)
px, py, z = pr.pix(C1[m])
Bi = ndi.map_coordinates(B.astype(float), [py, px], order=0)
Dmin = ndi.minimum_filter(np.where(np.isnan(pr.D), 1e9, pr.D), 5)
Dm = ndi.map_coordinates(Dmin, [py, px], order=0)
print('in B frac', Bi.mean(), 'px range', px.min(), px.max(), py.min(), py.max(), 'z-Dm', np.percentile(z - Dm, [0, 50, 100]).round(3))
print('N.n', np.percentile(N1[m] @ n, [0, 50, 100]).round(2))
im = (B * 120).astype(np.uint8); im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
for x, y in zip(px, py): cv2.circle(im, (int(x), int(y)), 1, (0, 0, 255), -1)
cv2.imwrite('work/ear_sliver_B.jpg', im)
