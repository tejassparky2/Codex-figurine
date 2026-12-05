"""r8 before / after sheets, one per owner circle: rows grey (r8 sculpt) | r7 lit | r8 lit, yaws 20 (hero), 0, +-35,
+-60, +-90; both parts rendered together (what the owner sees).  Also a flat-colour row pair for the hero yaw.
usage: renders_r8.py R7_DIR R8_DIR OUT_DIR [W]        (run from color_r8)"""
import sys, os, time
import cv2, numpy as np
from look import Look, label
from sheet import both

SPOTS = {
    "G1_brow_tail": ((14.97, -10.63, 104.88), 2.4),
    "G2_lash_inner": ((21.2, -13.0, 103.4), 2.4),
    "G3_eye_inner_corner": ((28.4, -15.4, 103.2), 2.0),
    "G4_ear_front": ((40.19, -10.28, 101.6), 2.4),
    "G5_sideburn": ((15.68, -5.14, 96.0), 3.5),
    "G6_moustache": ((27.0, -18.0, 94.5), 4.5),
    "B1_eye_R_inner": ((-8.6, -15.6, 91.9), 2.0),
    "B2_eye_L_outer": ((2.4, -8.6, 89.4), 2.0),
    "B5_mouth_corner": ((-10.0, -15.6, 85.4), 1.6),
    "B4_neckline_L": ((-3.9, -3.3, 72.6), 4.0),
    "B3_neckline_R": ((-15.6, -10.0, 74.0), 2.6),
}
YAWS = (20, 0, -35, 35, -60, 60, -90, 90)

if __name__ == "__main__":
    a = sys.argv; W = int(a[4]) if len(a) > 4 else 220
    os.makedirs(a[3], exist_ok=True)
    t = time.time()
    lb = Look(*both(a[1])); la = Look(*both(a[2]))
    print("loaded", round(time.time() - t, 1), "s")
    for nm, (p, half) in SPOTS.items():
        rows = []
        for tag, lk, mode in (("grey", la, "grey"), ("r7", lb, "lit"), ("r8", la, "lit")):
            rows.append(np.concatenate([label(lk.shot(p, half, y, 0, W, mode)[0].copy(), f"{nm[:2]} {tag} y{y}")
                                        for y in YAWS], 1))
        fl = [label(lk.shot(p, half, 20, 0, W, "flat")[0].copy(), f"{tag} flat y20") for tag, lk in (("r7", lb), ("r8", la))]
        pad = np.full((W, rows[0].shape[1] - 2 * W, 3), 255, np.uint8)
        rows.append(np.concatenate(fl + [pad], 1))
        cv2.imwrite(f"{a[3]}/r8_{nm}.jpg", np.concatenate(rows, 0), [cv2.IMWRITE_JPEG_QUALITY, 85])
        print(nm, round(time.time() - t, 1), "s")
