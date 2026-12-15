"""k9_find.py GROOM.npz BRIDE.npz: groom pieces seen through / beside the bride's gold band in the assembled couple
(small visible groom components whose screen border is mostly bride gold), from yaw 30 and 60."""
import sys
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
J = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(J / "color_r1" / "tools"))
import rv  # noqa: E402
g, z = np.load(sys.argv[1]), np.load(sys.argv[2]); lb = z["l"].astype(np.int64).copy(); lb[z["brush_gold"].astype(bool)] = 6
lg = g["l"].astype(np.int64).copy()
if "brush_gold" in g.files: lg[g["brush_gold"].astype(bool)] = 6
V = np.vstack([g["v"], z["v"]]).astype(np.float32); F = np.vstack([g["f"].astype(np.int64), z["f"].astype(np.int64) + len(g["v"])]); L = np.concatenate([lg, lb]); ng = len(g["f"])
C = V[F].mean(1); k = rv.Look(V, F, L); W = 2400; half = 26; mmpx = 2 * half / W
for yaw in (30, 60):
    ids, cam = k.ids(np.array([4, -18, 54.0]), half, yaw, 0, W); ok = ids >= 0; lab = np.where(ok, L[np.maximum(ids, 0)], -1); isg = ok & (ids < ng)
    for want, nm in ((3, "brown"), (0, "skin")):
        cc, n = ndi.label(isg & (lab == want))
        for i in range(1, n + 1):
            m = cc == i; a = m.sum() * mmpx * mmpx
            if a > 6 or a < 0.03: continue
            ring = ndi.binary_dilation(m, iterations=3) & ~m; gold = ((lab[ring] == 6) & ~isg[ring]).mean(); br = (~isg[ring] & ok[ring]).mean()
            if gold > 0.3 or (want == 0 and br > 0.2):
                p = C[np.unique(ids[m])].mean(0); print(f"yaw {yaw} groom {nm} piece {a:.2f} mm2 on screen, border gold {gold:.2f} bride {br:.2f}, at {p.round(1)}, faces {len(np.unique(ids[m]))}")
