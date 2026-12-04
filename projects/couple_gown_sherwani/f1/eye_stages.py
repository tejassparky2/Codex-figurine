"""F1: eyes of both people before (whole/final.npz) and after (whole/final_r2.npz) the cleanup, per fast-pass arm.
usage: eye_stages.py out.jpg ARM [ARM ...]   (ARM = f1/<tag>_<arm>, e.g. fast_b0)"""
import sys
from pathlib import Path
import cv2, numpy as np
J = Path(r"C:/Users/tejas/Documents/figurines/projects/couple_gown_sherwani")
sys.path.insert(0, str(J / "color" / "r5"))
import rt
arms = sys.argv[2:]
tiles = []
for a in arms:
    for st in ("final", "final_r2"):
        z = np.load(J / "f1" / a / "whole" / f"{st}.npz")
        V = np.asarray(z["v"], float); sc = rt.Scene(V=V, F=np.asarray(z["f"]), L=np.asarray(z["l"]))
        for name, x, zc in (("groom eyes", 30.0, 123.0), ("bride eyes", -6.7, 109.5)):
            col = (np.abs(V[:, 0] - x) < 3) & (np.abs(V[:, 2] - zc) < 3)
            y = float(np.median(V[col, 1]))
            img = sc.shot([x, y, zc], 9.0, 0, 0, 360, True)[0]
            tiles.append(rt.label(img, f"{a} {st} {name} ({len(z['f'])//1000}k)"))
cv2.imwrite(sys.argv[1], rt.grid(tiles, 4), [cv2.IMWRITE_JPEG_QUALITY, 90])
print("wrote", sys.argv[1])
