"""color_v8: before | after crops at fixed world points (half mm), flat.  usage: r_cmp.py a.npz b.npz OUT.jpg "x,y,z,half,yaw,el;..." """
import sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import numpy as np, rv
spots = [[float(t) for t in s.split(",")] for s in sys.argv[4].split(";")]
tiles = []
for path in sys.argv[1:3]:
    z = np.load(path); lk = rv.Look(z["v"].astype(np.float32), z["f"].astype(np.int64), z["l"].astype(np.int16))
    for (x, y, zz, h, yw, el) in spots:
        img, _ = lk.shot(np.array([x, y, zz]), h, yw, el, 420, mode="flat")
        tiles.append(rv.label(img, f"{Path(path).stem} ({x:.0f},{y:.0f},{zz:.0f}) y{yw:.0f}"))
rv.grid(tiles, len(spots)).convert("RGB").save(sys.argv[3], quality=88); print("ok")
