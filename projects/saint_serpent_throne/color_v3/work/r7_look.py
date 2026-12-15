"""r7: the saint part alone (front, 3/4, side, top) with the faces that still block a plan in magenta (brown left on the
saint) and cyan (stray coil black outside the loops). usage: r7_look.py SAINT.npz OUT.jpg"""
import sys
import numpy as np
sys.path[:0] = ["tools", "../../../../scripts"]; import rv, pal
z = np.load(sys.argv[1]); V = z["v"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); cap = z["cap"].astype(bool)
c = V[F].mean(1); blk = (L == pal.BLACK) & ~cap; loops = blk & (c[:, 2] > 44) & (c[:, 2] < 68); stray = blk & (c[:, 2] < 108) & ~loops
L[(L == pal.BROWN) & ~cap] = 9; L[stray] = 10; L[cap] = 7
lk = rv.Look(V, F, L, pal.PREVIEW_HEX); cc = (V.min(0) + V.max(0)) / 2
t = [rv.label(lk.shot(cc, 72, y, e, 420, mode="lit", Hh=520)[0], f"saint y{y} e{e}") for y, e in ((0, 0), (35, 0), (-35, 0), (90, 0), (180, 0), (0, 60), (0, -30), (-90, 0))]
rv.grid(t, 4).save(sys.argv[2], quality=85); print("wrote", sys.argv[2])
