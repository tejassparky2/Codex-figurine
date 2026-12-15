"""eval_1215: where did a tool change the paint? 3 mm grid cells, top N by area.  usage: where.py BASE.npz OUT.npz [N]"""
import sys
import numpy as np
from scipy.spatial import cKDTree
zb = np.load(sys.argv[1]); zo = np.load(sys.argv[2]); N = int(sys.argv[3]) if len(sys.argv) > 3 else 12
Vb, Fb, Vo, Fo = zb["v"].astype(float), zb["f"], zo["v"].astype(float), zo["f"]
co = Vo[Fo].mean(1)
Lref = zb["l"] if len(Fb) == len(Fo) else zb["l"][cKDTree(Vb[Fb].mean(1)).query(co, workers=-1)[1]]
ch = np.flatnonzero(Lref != zo["l"]); c = co[ch]
a = 0.5 * np.linalg.norm(np.cross(Vo[Fo[ch, 1]] - Vo[Fo[ch, 0]], Vo[Fo[ch, 2]] - Vo[Fo[ch, 0]]), axis=1)
g = np.floor(c / 3).astype(int); keys, inv = np.unique(g, axis=0, return_inverse=True); inv = inv.ravel(); ar = np.bincount(inv, a)
print(sys.argv[2], "changed", round(a.sum(), 2), "mm2")
K = int(max(Lref.max(), zo["l"].max())) + 1
for t in np.argsort(-ar)[:N]:
    m = inv == t
    fr = np.bincount(Lref[ch][m], a[m], K).round(2); to = np.bincount(zo["l"][ch][m], a[m], K).round(2)
    print("  ", np.round(c[m].mean(0), 1), round(ar[t], 2), "from", fr.tolist(), "to", to.tolist())
