"""r1e E0: frame mask on the r1d final groom (transfer of g2's frame object, then g8's fill/frame black kept only where
black now), + eye-window look with the frame hidden.  usage: e0_frame.py final_groom.npz out_frame.npy out.png"""
import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1e, rv, ffcam  # noqa
z = r1e.load(sys.argv[1], "groom"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
g2 = r1e.load(os.path.join(r1e.R1D, "work/groom_g2.npz"), "groom")
fr2 = np.load(os.path.join(r1e.R1D, "work/groom_g2_frame.npy"))
o, eu, ev, en, _ = r1e.frame("groom")
C = V[F].mean(1); q = C - o
win = (np.abs(q @ eu) < 13) & (np.abs(q @ ev) < 7) & (q @ en > -14)
fr = r1e.transfer(g2["V"], g2["f"].astype(np.int64), fr2, V, F, sel=win)
fr &= (L == 1) | z["cap"].astype(bool) | (z["src"] == -1)
fr |= (z["src"] == -1) & ~z["cap"].astype(bool) & win
np.save(sys.argv[2], fr)
A = r1e.areas(V, F)
print("frame faces", int(fr.sum()), "mm2", round(float(A[fr].sum()), 2))
keep = ~fr
lk = rv.Look(V, F[keep], L[keep]); lkall = rv.Look(V, F, L)
tiles = []
for half, ab in ((8.0, (0.0, 0.5)), (2.6, (-4.3, -0.3)), (2.6, (3.8, -0.3))):
    c = ffcam.cam(o, eu, ev, en, ab, half, 520, fov_deg=4.0)
    tiles += [rv.label(ffcam.shot(lk, c, mode="grey"), f"grey nofr h{half}"), rv.label(ffcam.shot(lk, c, mode="flat"), "flat nofr"),
              rv.label(ffcam.shot(lkall, c, mode="flat"), "flat with frame")]
rv.grid(tiles, 3).save(sys.argv[3])
