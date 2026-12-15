"""l9_views.py OUT.jpg TAG=BRIDE.npz[:grey] ... [--groom GROOM.npz]: lash views of the bride, one row per view, one column per
model: HERO view (the couple's yaw 0, both parts, at each eye), her front (72.2) and +-30 / +-60 at elevation 0 and +25.
':grey' renders that column as clay."""
import sys
from pathlib import Path
import numpy as np
J = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(J / "color_r1" / "tools"))
import rv  # noqa: E402
a = sys.argv[1:]; out = a[0]; gp = None
if "--groom" in a: gp = a[a.index("--groom") + 1]; a = a[:a.index("--groom")]
if "--rows" in a: a = a[:a.index("--rows")]
g = np.load(gp) if gp else None
def look(p):
    z = np.load(p); l_ = z["l"].astype(np.int64).copy()
    if "brush_gold" in z.files: l_[z["brush_gold"].astype(bool)] = 6
    V, F = z["v"].astype(np.float32), z["f"].astype(np.int64)
    if g is not None:
        V = np.vstack([g["v"].astype(np.float32), V]); F = np.vstack([g["f"].astype(np.int64), F + len(g["v"])]); l_ = np.r_[g["l"].astype(np.int64), l_]
    return rv.Look(V, F, l_)
cols = []
for s in a[1:]:
    tag, p = s.split("=", 1); mode = "lit"
    if p.endswith(":grey"): p, mode = p[:-5], "grey"
    cols.append((tag, look(p), mode))
EL, ER = np.array([9.0, -10.8, 91.2]), np.array([12.6, -22.0, 90.0]); MID = (EL + ER) / 2
views = [("HERO both eyes", MID, 7.5, 0, 0), ("HERO viewer-right eye", ER, 3.4, 0, 0), ("HERO far eye", EL, 3.4, 0, 0), ("hero el +25", MID, 7.5, 0, 25),
         ("her front", MID, 8.5, 72.2, 0), ("front viewer-left eye", EL, 3.6, 72.2, 0), ("front viewer-right eye", ER, 3.6, 72.2, 0),
         ("front -30", MID, 8.5, 42.2, 0), ("front +30", MID, 8.5, 102.2, 0), ("front -60", MID, 8.5, 12.2, 0), ("front +60", MID, 8.5, 132.2, 0),
         ("front el +25", MID, 8.5, 72.2, 25), ("front -30 el +25", MID, 8.5, 42.2, 25), ("front +30 el +25", MID, 8.5, 102.2, 25)]
sel = [int(x) for x in sys.argv[sys.argv.index("--rows") + 1].split(",")] if "--rows" in sys.argv else range(len(views))
t = []
for i in sel:
    nm, p, h, y, e = views[i]
    for tag, k, mode in cols:
        t.append(rv.label(k.shot(np.asarray(p, float), h, y, e, 420, mode=mode)[0].convert("RGB"), f"{tag} {nm}"))
rv.grid(t, len(cols)).save(out, quality=92); print("wrote", out)
