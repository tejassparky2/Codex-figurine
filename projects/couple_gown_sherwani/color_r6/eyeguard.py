"""Eye guard: flat renders of both of the bride's eyes before | after at yaw 0, +-35, +-60, +-90; prints the changed
pixels inside the eye (white + iris + lash: the pixels that are white or black in BEFORE within the eye mask) per
view and writes a sheet (changed pixels red).  usage: eyeguard.py before_dir after_dir out.jpg"""
import sys, time
import numpy as np, cv2
from look import Look, label
from sheet import both

EYES = {"R": (-12.6, -16.5, 93.3, 3.2), "L": (0.2, -11.0, 91.8, 3.2)}
YAWS = (0, 35, -35, 60, -60, 90, -90)

if __name__ == "__main__":
    t = time.time(); a = sys.argv
    lb = Look(*both(a[1])); la = Look(*both(a[2])); rows = []; worst = 0
    for nm, (x, y, z, h) in EYES.items():
        r0, r1 = [], []
        for yw in YAWS:
            ib = lb.shot((x, y, z), h, yw, 0, 200, "flat")[0]; ia = la.shot((x, y, z), h, yw, 0, 200, "flat")[0]
            diff = (np.abs(ib.astype(int) - ia).sum(2) > 30)
            eye = (ib.min(2) > 235) | (ib.max(2) < 30)            # white or black in before
            # only pixels near the opening count: white pixels and black within 0.6 mm of white
            wt = (ib.min(2) > 235).astype(np.uint8)
            near = cv2.dilate(wt, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(0.6 * 200 / (2 * h)) + 1,) * 2)) > 0
            n = int((diff & eye & near).sum()); worst = max(worst, n)
            print(f"eye {nm} yaw {yw:4d}: {n} px changed in the eye ({int(diff.sum())} in the view)")
            ia2 = ia.copy(); ia2[diff] = (0, 0, 255)
            r0.append(label(ib, f"{nm} before y{yw}")); r1.append(label(ia2, f"{nm} after y{yw} ({n})"))
        rows += [np.concatenate(r0, 1), np.concatenate(r1, 1)]
    cv2.imwrite(a[3], np.concatenate(rows, 0), [cv2.IMWRITE_JPEG_QUALITY, 85])
    print(f"worst view: {worst} px changed in the eye; {time.time() - t:.1f} s")
