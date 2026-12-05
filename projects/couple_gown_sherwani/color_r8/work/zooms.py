"""face zooms from the one-piece hero (same crop boxes as the owner's r7 screenshots, x2) + r7 | r8 side by side.
usage: zooms.py HERO_R8.png OUT_DIR [HERO_R7.png]"""
import sys, cv2, numpy as np
a = sys.argv
BOX = {"groom": (830, 1310, 20, 560), "bride": (470, 880, 160, 700)}
h8 = cv2.imread(a[1]); h7 = cv2.imread(a[3]) if len(a) > 3 else None
for nm, (x0, x1, y0, y1) in BOX.items():
    z8 = cv2.resize(h8[y0:y1, x0:x1], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(f"{a[2]}/face_{nm}_zoom.png", z8)
    if h7 is not None:
        z7 = cv2.resize(h7[y0:y1, x0:x1], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        sb = np.concatenate([z7, np.full((z7.shape[0], 12, 3), 255, np.uint8), z8], 1)
        cv2.putText(sb, "r7", (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 200), 3)
        cv2.putText(sb, "r8", (z7.shape[1] + 22, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 200), 3)
        cv2.imwrite(f"{a[2]}/face_{nm}_r7_vs_r8.jpg", sb, [cv2.IMWRITE_JPEG_QUALITY, 90])
print("ok")
