"""tseg: r9b | hybrid side by side at yaw 0/+35/-35 with changed pixels in magenta (label image diff) -> renders/tseg_vs_r9b.jpg"""
import sys, numpy as np
sys.path[:0] = [".", "tools", "../../../../scripts"]; import rv, pal
from PIL import Image
rv.GREY = 7
def asm(ps):
    V, F, L, off = [], [], [], 0
    for p in ps: z = np.load(p); V.append(z["v"]); F.append(z["f"].astype(np.int64) + off); L.append(z["l"].astype(np.int64)); off += len(z["v"])
    return np.vstack(V), np.vstack(F), np.concatenate(L)
A = asm([f"r9bg_{k}.npz" for k in ("saint", "part1", "pot")]); B = asm([f"tseg/tseghp_{k}.npz" for k in ("saint", "cobra", "pot")]); la, lb = rv.Look(*A, pal.PREVIEW_HEX), rv.Look(*B, pal.PREVIEW_HEX); c = np.array([0, 0, 75.0]); rows = []
for yaw in (0, 35, -35):
    a = la.shot(c, 78, yaw, 0, 620, mode="lit", Hh=880)[0]; b = lb.shot(c, 78, yaw, 0, 620, mode="lit", Hh=880)[0]
    ia = np.asarray(la.ids(c, 78, yaw, 0, 620, 880)[0]); ib = np.asarray(lb.ids(c, 78, yaw, 0, 620, 880)[0])
    d = np.where(ia >= 0, A[2][np.clip(ia, 0, None)], -1) != np.where(ib >= 0, B[2][np.clip(ib, 0, None)], -1)
    m = np.asarray(b.convert("L").convert("RGB")).copy() // 2 + 110; m[d] = (255, 0, 200)
    rows += [rv.label(a, f"r9b yaw{yaw:+d}"), rv.label(b, f"tseg hybrid yaw{yaw:+d}"), rv.label(Image.fromarray(m.astype(np.uint8)), f"changed pixels {int(d.sum())} of {int((ib >= 0).sum())}")]
rv.grid(rows, 3).save("../renders/tseg_vs_r9b.jpg", quality=92)
