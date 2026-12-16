"""look.py OUT saint.npz cobra.npz : circled spots, paint | grey sculpt | paint edges on the sculpt"""
import sys, numpy as np
sys.path[:0] = [".", "tools", "../../../../scripts"]; import rv, pal
from PIL import Image
out, sp, cp = sys.argv[1:4]
R = lambda p: (lambda z: (z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)))(np.load(p))
A, B, P = R(sp), R(cp), R("gluesim/g_pot.npz"); o1 = len(A[0]); o2 = o1 + len(B[0])
V = np.vstack([A[0], B[0], P[0]]); F = np.vstack([A[1], B[1] + o1, P[1] + o2]); L = np.r_[A[2], B[2], P[2]]
rv.GREY = 7; lk = rv.Look(V, F, L, pal.PREVIEW_HEX)
S = {"forehead": ((0, -25, 121), 10, 0), "neck": ((0, -20, 101), 8, 0), "chest": ((-6, -25, 90), 12, 0), "his_right_arm": ((-27, -18, 88), 12, 0), "cloth_left": ((27, -15, 78), 15, 0), "cloth_top": ((10, -22, 84), 15, 0),
     "hem_right": ((-29, -30, 30), 22, 0), "snake_top": ((0, 8, 133), 14, 0), "snake_R1": ((17, 8, 115), 18, 0), "snake_R2": ((28, 8, 108), 18, 0), "snake_R3": ((38, 8, 98), 18, 0), "snake_L1": ((-17, 8, 115), 18, 0), "snake_L2": ((-28, 8, 108), 18, 0), "snake_L3": ((-38, 8, 98), 18, 0), "hood_edge_L": ((-42, 15, 110), 18, 100), "hood_back": ((0, 25, 135), 30, 180)}
only = sys.argv[4].split(",") if len(sys.argv) > 4 else list(S); t = []
for n in only:
    p, h, y = S[n]; p = np.array(p, float); a = lk.shot(p, h, y, 0, 620, mode="lit")[0]; g = lk.shot(p, h, y, 0, 620, mode="grey")[0]
    i = np.asarray(lk.ids(p, h, y, 0, 1240, 1240)[0]); c = np.where(i >= 0, L[np.clip(i, 0, None)], -1); e = np.zeros(c.shape, bool); e[:-1] |= c[:-1] != c[1:]; e[:, :-1] |= c[:, :-1] != c[:, 1:]
    q = np.asarray(g.resize((1240, 1240))).copy(); q[e] = (230, 0, 120); t += [rv.label(a, n), rv.label(g, "sculpt"), rv.label(Image.fromarray(q).resize((620, 620)), "paint edge on sculpt")]
rv.grid(t, 6).save(out, quality=92)
