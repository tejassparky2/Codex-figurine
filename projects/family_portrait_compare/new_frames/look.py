import sys
from pathlib import Path
import numpy as np
from PIL import Image
H = Path(__file__).resolve().parent; ROOT = H.parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(H))
from pipeline import model as M
import raycam
SRC = ROOT / "projects/family_portrait_compare/output_r2/versions/v11-neon-printed/Family-00025-U1-150mm-v11-neon.3mf"
m = M.load(SRC)
V, F, L = m.V.astype(np.float64), m.F.astype(np.int64), m.L.astype(np.int64)
print(m.source, len(F), m.hexes, V.min(0).round(1), V.max(0).round(1))
np.savez(H / "src.npz", v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.int16))
sc = raycam.scene_of(V, F)
thick = np.load(ROOT / "projects/family_portrait_compare/strength_v11/thickness.npy")
print("thickness len", len(thick))
c = V[F].mean(1)
for name, box in (("dad", (-58, -6, 34, 57)), ("mom", (-5, 34, 28, 47))):
    x0, x1, z0, z1 = box
    sel = (L == 1) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
    thin = sel & (thick < 1.8)
    print(name, "black faces", sel.sum(), "thin", thin.sum(), "y range thin", c[thin, 1].min().round(2), c[thin, 1].max().round(2))
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    ims = []
    for view in ((0, 1, 0), (1, 0, 0), (-1, 0, 0), (0, 0, -1)):
        yc = np.median(c[thin, 1])
        img, _, _ = raycam.render(V, F, L, m.hexes, view, (cx, yc, cz), 28, 18, 0.06, sc, highlight=thin)
        ims.append(img)
    Image.fromarray(np.concatenate([np.concatenate(ims[:2], 1), np.concatenate(ims[2:], 1)], 0)).save(H / f"look_{name}.png")
