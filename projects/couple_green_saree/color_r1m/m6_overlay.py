"""grey sculpt with the colour boundaries drawn in red (what the clay says vs where the paint ends).
usage: m6_overlay.py who TAG name "[(p, half, yaw, elev), ...]" """
import sys
import numpy as np
from PIL import Image
import m_common as mc
from m_common import rv
who, tag, name = sys.argv[1:4]; spots = eval(sys.argv[4]); W = 640
z, _ = (mc.load_li(who) if tag == "li" else mc.load_m(who, tag))
lk = rv.Look(z["V"], z["f"], z["l"], mc.HEX)
tiles = []
for p, h, y, e in spots:
    g, _ = lk.shot(p, h, y, e, W, mode="lit" if False else "grey", ss=2)
    ids, _ = lk.ids(p, h, y, e, W)
    ids = np.asarray(ids); ok = ids >= 0
    Lim = np.where(ok, z["l"][np.maximum(ids, 0)], -1)
    edge = np.zeros(Lim.shape, bool)
    edge[:-1] |= (Lim[:-1] != Lim[1:]) & ok[:-1] & ok[1:]; edge[:, :-1] |= (Lim[:, :-1] != Lim[:, 1:]) & ok[:, :-1] & ok[:, 1:]
    a = np.asarray(g.resize((ids.shape[1], ids.shape[0]))).copy(); a[edge] = (230, 0, 0)
    f, _ = lk.shot(p, h, y, e, W, mode="flat", ss=2)
    tiles += [rv.label(Image.fromarray(a), f"{tag} clay+edges y{y} e{e}"), rv.label(f.resize(a.shape[1::-1]), f"{tag} y{y}")]
rv.grid(tiles, 4).save(mc.REN / f"m6_{who}_{tag}_{name}.jpg", quality=88)
print("ok")
