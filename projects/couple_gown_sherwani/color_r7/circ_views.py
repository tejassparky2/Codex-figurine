"""Close-ups of every r6 circle (and extra named spots) on a pair of part npz: lit / flat / grey sculpt.
usage: circ_views.py parts_dir out_prefix [ids comma list] [--before parts_dir_before]"""
import sys, json
from pathlib import Path
import cv2, numpy as np
from look import Look, panel, label

J = Path(__file__).resolve().parents[1]
# id -> (part, point, half mm, yaws)
SPOTS = {
    "B1": ("bride", (-17.5, -14.5, 95.0), 4.0, (0, -35, -60)),
    "B2": ("bride", (-8.0, -17.5, 99.3), 4.0, (0, -35, 35)),
    "B2L": ("bride", (2.5, -17.0, 99.3), 4.0, (0, 35, -35)),
    "B3": ("bride", (4.5, -12.0, 99.5), 4.5, (0, 35, 60)),
    "B4": ("bride", (6.8, -9.0, 92.0), 4.0, (0, 35, 60)),
    "B5": ("bride", (-13.0, -5.0, 76.6), 4.0, (0, -35, 35)),
    "B6": ("bride", (-5.0, 1.0, 75.8), 4.5, (0, 35, -35)),
    "G1": ("groom", (15.0, 1.0, 100.5), 4.5, (0, -35, -60)),
    "G2": ("groom", (37.0, -12.5, 110.0), 4.0, (0, 35, 60)),
    "G3": ("groom", (38.5, -13.0, 97.0), 4.5, (0, 35, 60)),
    "G4": ("groom", (34.5, -7.0, 87.0), 4.5, (0, 35, 60)),
    "G5": ("groom", (17.0, -6.4, 63.8), 4.0, (0, -35, 35)),
    "G6": ("groom", (23.4, -9.3, 58.0), 5.5, (0, -35, 35)),
    "G7": ("groom", (37.0, -20.0, 50.0), 5.0, (0, -35, 35)),
    "G8": ("groom", (21.0, -1.0, 5.0), 5.0, (0, -35, 35)),
}

if __name__ == "__main__":
    a = sys.argv; pdir = Path(a[1]); out = a[2]
    ids = a[3].split(",") if len(a) > 3 and a[3] and not a[3].startswith("--") else list(SPOTS)
    before = Path(a[a.index("--before") + 1]) if "--before" in a else None
    looks = {}
    for part in ("bride", "groom"):
        if not any(SPOTS[i][0] == part for i in ids): continue
        z = np.load(pdir / f"{part}.npz"); looks[part] = Look(z["v"], z["f"], z["l"])
        if before is not None:
            zb = np.load(before / f"{part}.npz"); looks[part + "_b"] = Look(zb["v"], zb["f"], zb["l"])
    for i in ids:
        part, p, half, yaws = SPOTS[i]
        rows = []
        if before is not None:
            rows += [("before lit", looks[part + "_b"], "lit"), ("before flat", looks[part + "_b"], "flat")]
        rows += [("lit", looks[part], "lit"), ("flat", looks[part], "flat"), ("grey", looks[part], "grey")]
        img = panel(rows, p, half, yaws, 0, 380, title=i)
        cv2.imwrite(f"{out}_{i}.jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 85])
