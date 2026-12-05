"""Experiment: crease min-cut of label LAB vs the rest inside a ball, then before/after close-ups.
usage: try_snap.py part LAB X Y Z RBALL out_prefix [R eps h0 iters] [--others a,b]  (others = labels that take part)"""
import sys, time, numpy as np, cv2
import r6, edges
from look import Look, panel

a = sys.argv
part, lab = a[1], int(a[2]); c = np.array([float(x) for x in a[3:6]]); rb = float(a[6]); out = a[7]
R = float(a[8]) if len(a) > 8 else 3.0; eps = float(a[9]) if len(a) > 9 else 0.25
h0 = float(a[10]) if len(a) > 10 else 0.012; iters = int(a[11]) if len(a) > 11 else 2
others = [int(x) for x in a[a.index("--others") + 1].split(",")] if "--others" in a else [r6.SKIN]
d = r6.load(r6.IN / f"{part}.npz"); V, F, L = d["v"], d["f"], d["l"]
cen = V[F].mean(1)
region = r6.ball(V, F, c, rb, cen) & np.isin(L, [lab] + others)
fixed = region & (r6.design_fixed(V, F, d["protect"], 0.6, cen) | d["cap"])
A = region & (L == lab) & ~fixed
t = time.time()
d2, A2, reg2, fix2, _ = edges.run_snap(d, A, region, fixed, lab, iters=iters, R=R, eps=eps, h0=h0)
print("snap %.1fs faces %d -> %d, edges" % (time.time() - t, len(F), len(d2["f"])), r6.edge_stats(d2["f"]))
lb = Look(V, F, L); la = Look(d2["v"], d2["f"], d2["l"])
img = panel([("before", lb, "flat"), ("after", la, "flat"), ("after lit", la, "lit"), ("grey", la, "grey")], c, rb * 0.6, (0, -35, 35), 0, 360)
cv2.imwrite(out + ".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 85])
np.savez_compressed(out + ".npz", l=d2["l"])
