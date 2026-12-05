"""SIDEBURNS sheet: both of the groom's sideburns at 8 yaws (groom alone, flat filament colours + grey sculpt) next to
the art; the right one also with the on-surface widening trial (g 0.15 mm) and the front view's depth jumps.
usage: sb_sheet.py out.jpg groom.npz trial_groom.npz art.png"""
import sys; sys.path.insert(0, ".")
import cv2, numpy as np
from look import Look, label
import r6, hmap, snapview

YAWS = (0, 35, -35, 60, -60, 90, -90, 180)
a = sys.argv; out, gp, tp, artp = a[1:5]
W = 230
z = np.load(gp); zt = np.load(tp)
lk = Look(z["v"], z["f"], z["l"]); lt = Look(zt["v"], zt["f"], zt["l"])
art = cv2.imread(artp)


def art_tile(box, t):
    x0, y0, x1, y1 = box
    c = art[y0:y1, x0:x1]; s = W / max(c.shape[:2])
    c = cv2.resize(c, (int(c.shape[1] * s), int(c.shape[0] * s)), interpolation=cv2.INTER_LANCZOS4)
    tile = np.full((W, W, 3), 255, np.uint8); tile[:c.shape[0], :c.shape[1]] = c
    return label(tile, t)


def jumps_tile(d, p, half):
    """front (yaw 0) flat view with the depth jumps > 0.5 mm between pixels in red: paint across a red line is on a surface
    that is not joined to the band in that row."""
    V, F, L = d["v"], d["f"], d["l"]; ppm = W / (2 * half)
    pr = hmap.Proj(V, F, p, snapview.view_dir(0), [0, 0, 1], half, ppm, r6.ball(V, F, p, 5 * half))
    lab = np.where(pr.ids >= 0, L[np.maximum(pr.ids, 0)], -1)
    pal = {-1: (245, 245, 245), 0: (168, 186, 230), 1: (20, 20, 20), 2: (235, 235, 235), 3: (51, 204, 255), 4: (131, 76, 133)}
    img = np.zeros(lab.shape + (3,), np.uint8)
    for k, c in pal.items():
        img[lab == k] = c
    D = np.where(np.isfinite(pr.D), pr.D, 1e3)
    jx = np.abs(np.diff(D, axis=1)) > 0.5
    jy = np.abs(np.diff(D, axis=0)) > 0.5
    m = np.zeros(lab.shape, bool); m[:, 1:] |= jx; m[1:, :] |= jy
    img[m] = (0, 0, 255)
    return label(cv2.resize(img, (W, W), interpolation=cv2.INTER_NEAREST), "front: depth jumps > 0.5 mm")


rows = []
spots = [("RIGHT (his right)", (15.0, -2.4, 100.0), 3.0, (352, 190, 422, 320)),
         ("LEFT (his left)", (40.3, -6.5, 99.5), 3.5, (470, 190, 545, 340))]
for name, p, half, box in spots:
    blank = np.full((W, W, 3), 255, np.uint8)
    rows.append(np.concatenate([art_tile(box, f"art {name.split()[0]}")] +
                               [label(lk.shot(p, half, y, 0, W, "grey")[0], f"grey y{y}") for y in YAWS], 1))
    rows.append(np.concatenate([jumps_tile(z, p, half)] +
                               [label(lk.shot(p, half, y, 0, W, "flat")[0], f"out y{y}") for y in YAWS], 1))
    if name.startswith("RIGHT"):
        rows.append(np.concatenate([label(blank.copy(), "trial g 0.15 mm")] +
                                   [label(lt.shot(p, half, y, 0, W, "flat")[0], f"trial y{y}") for y in YAWS], 1))
    rows.append(np.full((6, rows[-1].shape[1], 3), 255, np.uint8))
img = np.concatenate(rows, 0)
cv2.putText(img, "Look yaw +35 = camera on his RIGHT side; groom alone", (6, img.shape[0] - 8), 0, 0.5, (0, 0, 200), 1)
cv2.imwrite(out, img, [cv2.IMWRITE_JPEG_QUALITY, 85])
print(out, img.shape)
