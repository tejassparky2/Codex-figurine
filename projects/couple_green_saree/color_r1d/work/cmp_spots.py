"""cmp_spots.py out.png a.npz b.npz [c.npz] -- spots 'X,Y,Z,half,yaw,elev;...' (working frame), flat rows per model + grey"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from PIL import Image
import r1d, rv
out = sys.argv[1]; i = sys.argv.index("--"); models = sys.argv[2:i]; spots = [list(map(float, s.split(","))) for s in sys.argv[i + 1].split(";")]
who = "bride" if "bride" in models[0] else "groom"
rows = []
for k, m in enumerate(models):
    if os.environ.get("PART"):
        z = np.load(m); lk = rv.Look(z["v"].astype(float), z["f"], z["l"])
    else:
        z = r1d.load(m, who); lk = rv.Look(z["V"], z["f"], z["l"])
    tiles = []
    for s in spots:
        if k == 0:
            tiles.append(rv.label(lk.shot(s[:3], s[3], s[4], s[5], 300, mode="grey")[0], "grey"))
        tiles.append(rv.label(lk.shot(s[:3], s[3], s[4], s[5], 300, mode="flat")[0], os.path.basename(m)[:14] + f" y{s[4]:.0f}e{s[5]:.0f}"))
    rows.append(tiles); del lk
# column layout: per spot [grey, m0, m1, ...]
n = len(models); W = 300
img = Image.new("RGB", (W * (n + 1), W * len(spots)), "white")
for j in range(len(spots)):
    img.paste(rows[0][2 * j], (0, j * W)); img.paste(rows[0][2 * j + 1], (W, j * W))
    for k in range(1, n):
        img.paste(rows[k][j], (W * (k + 1), j * W))
img.save(out); print(out)
