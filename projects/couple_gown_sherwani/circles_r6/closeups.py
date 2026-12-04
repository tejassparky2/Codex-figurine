"""Close-ups of every mapped owner circle on a parts dir (both parts merged), lit + unlit, yaw 0 and a side yaw.
usage: closeups.py parts_dir out.jpg"""
import json, sys
from pathlib import Path
import cv2, numpy as np
J = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(J / "color/r5")); import rt
pdir, outp = Path(sys.argv[1]), sys.argv[2]
Vs, Fs, Ls, off = [], [], [], 0
for w in ("bride", "groom"):
    z = np.load(pdir / f"{w}.npz"); Vs.append(z["v"]); Fs.append(z["f"] + off); Ls.append(z["l"]); off += len(z["v"])
sc = rt.Scene(V=np.concatenate(Vs), F=np.concatenate(Fs), L=np.concatenate(Ls))
C = json.load(open(J / "circles_r6/circles_mapped.json"))["circles"]
tiles = []
for c in C:
    p = [c["x"], -40.0, c["z"]]; half = max(2.6, c["r_mm"] * 1.5)
    row = []
    for yaw, lit in ((0, True), (0, False), (35 if c["x"] > (15 if c["part"] == "groom" else -6) else -35, True)):
        # aim at the surface: pick y from the first hit along +y through (x, z)
        img, cam = sc.shot([c["x"], 0.0, c["z"]], half, yaw, 0, 420, lit)
        row.append(rt.label(img, f"{c['id'][:34]} y{yaw}{'' if lit else ' flat'}"))
    tiles.append(np.hstack(row))
sheet = np.vstack(tiles)
cv2.imwrite(outp, sheet, [cv2.IMWRITE_JPEG_QUALITY, 88]); print("wrote", outp, sheet.shape)
