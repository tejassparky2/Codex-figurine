"""orthographic label maps of the READY mesh (front x-z seen from -y, side y-z seen from +x, top x-y), 4 px/mm, 10 mm grid."""
import sys, numpy as np
from PIL import Image, ImageDraw
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"]; L = z["l"]
C = V[F].mean(1); P = 4
col = np.array([[230, 186, 168], [20, 20, 20], [255, 255, 255], [239, 193, 58], [255, 204, 51], [0, 181, 27]], np.uint8)
def view(u, v, d, name):
    lo_u, lo_v = u.min(), v.min(); W = int((u.max() - lo_u) * P) + 2; H = int((v.max() - lo_v) * P) + 2
    iu = ((u - lo_u) * P).astype(int); iv = (H - 1 - (v - lo_v) * P).astype(int)
    o = np.argsort(-d); img = np.full((H, W, 3), 128, np.uint8); img[iv[o], iu[o]] = col[L[o]]   # nearest (smallest d) last
    im = Image.fromarray(img); dr = ImageDraw.Draw(im)
    for g in range(int(np.ceil(lo_u / 10)) * 10, int(u.max()) + 1, 10):
        x = int((g - lo_u) * P); dr.line([(x, 0), (x, H)], fill=(255, 0, 0) if g % 50 == 0 else (90, 160, 255)); dr.text((x + 2, 2), str(g), fill=(255, 0, 0))
    for g in range(int(np.ceil(lo_v / 10)) * 10, int(v.max()) + 1, 10):
        y = int(H - 1 - (g - lo_v) * P); dr.line([(0, y), (W, y)], fill=(255, 0, 0) if g % 50 == 0 else (90, 160, 255)); dr.text((2, y + 2), str(g), fill=(255, 0, 0))
    im.save(name)
x, y, zz = C.T
view(x, zz, y, "view_front.png")          # seen from -y: smallest y nearest
view(-y, zz, -x, "view_side.png")         # seen from +x (u = -y: front on the right... )
