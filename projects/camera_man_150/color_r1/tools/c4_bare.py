"""c4_bare.py IN FACES OUT: bare_edge `to` labels, never on protect faces and never in the eye boxes (|x| 1-11.5, z 117-122.3: the checker
reads the lash fold as a brow and painted black specks into the inner corners, r1c)."""
import sys, numpy as np
z = dict(np.load(sys.argv[1])); to = np.load(sys.argv[2])["to"]; L = z["l"].astype(np.int16); pr = z["protect"].astype(bool)
V = z["v"].astype(float); F = z["f"].astype(np.int64); C = V[F].mean(1)
eye = (np.abs(C[:, 0]) > 1.0) & (np.abs(C[:, 0]) < 11.5) & (C[:, 2] > 117.0) & (C[:, 2] < 122.3) & (C[:, 1] < -8)
m = (to >= 0) & ~pr & (to != L) & ~eye
print("repaint", int(m.sum()), "skipped in eye boxes", int(((to >= 0) & ~pr & (to != L) & eye).sum()))
L[m] = to[m]; z["l"] = L; np.savez(sys.argv[3], **z)
