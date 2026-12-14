"""r4 back sheets: r4_back.jpg (back at yaw 180 / 150 / 210 + from above-behind, lit) and r4_back_vs_ref.jpg (our back
next to the owner's Narasimha coil reference). usage: r4_back.py PREFIX REF.jpg OUTDIR"""
import sys
import numpy as np
from PIL import Image
sys.path[:0] = ["tools", "../../../scripts"]
import rv, pal
pre, ref, od = sys.argv[1:4]
VV, FF, LL = [], [], []; n = 0
for part in ("saint", "serpent", "pot"):
    z = np.load(f"{pre}_{part}.npz"); VV.append(z["v"]); FF.append(z["f"] + n); LL.append(z["l"]); n += len(z["v"])
V = np.concatenate(VV).astype(float); F = np.concatenate(FF); L = np.concatenate(LL)
lk = rv.Look(V, F, L, pal.PREVIEW_HEX)
C = (V.min(0) + V.max(0)) / 2; half = 0.56 * (V[:, 2].max() - V[:, 2].min())
tiles = []
for yaw, el, t in ((180, 5, "back yaw 180"), (150, 5, "back yaw 150 (-30)"), (210, 5, "back yaw 210 (+30)"), (180, 45, "above-behind (elev 45)"),
                   (120, 5, "yaw 120 (side-back)"), (240, 5, "yaw 240 (side-back)")):
    tiles.append(rv.label(lk.shot(C, half, yaw, el, 700, mode="lit"), t))
Image.fromarray(rv.grid(tiles, 3)).save(f"{od}/r4_back.jpg", quality=90)
b = lk.shot(C, half, 180, 5, 900, mode="lit")
r = Image.open(ref).convert("RGB"); r = np.asarray(r.resize((int(r.width * 900 / r.height), 900)))
Image.fromarray(rv.grid([rv.label(b, "ours r4 back yaw 180"), rv.label(r, "reference: Narasimha coil back")], 2)).save(f"{od}/r4_back_vs_ref.jpg", quality=90)
