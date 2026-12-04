"""horizontal sections of a part near a point, segments coloured by label: sb_section.py part.npz out.png X Y Z dz,.. [half]"""
import sys; sys.path.insert(0, ".")
import numpy as np, cv2, r6
a = sys.argv; z = np.load(a[1]); V, F, L = z["v"], z["f"], z["l"]
c = np.array([float(x) for x in a[3:6]]); dzs = [float(x) for x in a[6].split(",")]; half = float(a[7]) if len(a) > 7 else 3.0
col = {0: (168, 186, 230), 1: (20, 20, 20), 2: (200, 200, 200), 3: (51, 204, 255), 4: (131, 76, 133)}
S = 400; ppm = S / (2 * half)
cen = V[F].mean(1); near = np.abs(cen - c).max(1) < half + 0.5
tiles = []
for dz in dzs:
    h = c[2] + dz
    img = np.full((S, S, 3), 245, np.uint8)
    f = np.flatnonzero(near & (V[F][:, :, 2].min(1) < h) & (V[F][:, :, 2].max(1) > h))
    T = V[F[f]]; s = T[:, :, 2] - h
    for k, fi in enumerate(f):
        pts = []
        for i in range(3):
            j = (i + 1) % 3
            if (s[k, i] < 0) != (s[k, j] < 0):
                t = s[k, i] / (s[k, i] - s[k, j]); pts.append(T[k, i] + t * (T[k, j] - T[k, i]))
        if len(pts) == 2:
            p = [(int((q[0] - c[0] + half) * ppm), int((q[1] - c[1] + half) * ppm)) for q in pts]
            cv2.line(img, p[0], p[1], col[int(L[fi])], 2)
    cv2.circle(img, (S // 2, S // 2), 3, (0, 0, 255), -1)
    cv2.putText(img, f"z {h:.2f}  (+y down = back; front up)", (5, 15), 0, 0.4, (0, 0, 200), 1)
    tiles.append(img)
cv2.imwrite(a[2], np.hstack(tiles))
