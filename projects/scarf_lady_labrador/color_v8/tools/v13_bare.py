"""v13_bare.py IN FACES OUT: bare_edge `to` labels on z4 (the stopped session's v12 mesh), never on protect faces and never inside the two
eye boxes (the checker reads the lash fold / lid as brow and paints specks into the corners; camera man r1c lesson)."""
import sys, numpy as np
z = dict(np.load(sys.argv[1])); to = np.load(sys.argv[2])["to"]; L = z["l"].astype(np.int16); pr = z["protect"].astype(bool)
V = z["v"].astype(float); F = z["f"].astype(np.int64); C = V[F].mean(1)
EYES = [(-41.5, -31.5, -40, -30, 118.3, 123.3), (-30.5, -20.5, -38, -28, 120.3, 125.6)]   # her right, her left (x, y, z boxes)
eye = np.zeros(len(F), bool)
for x0, x1, y0, y1, z0, z1 in EYES: eye |= (C[:, 0] > x0) & (C[:, 0] < x1) & (C[:, 1] > y0) & (C[:, 1] < y1) & (C[:, 2] > z0) & (C[:, 2] < z1)
m = (to >= 0) & ~pr & (to != L) & ~eye
A = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
print("repaint", int(m.sum()), "faces", round(float(A[m].sum()), 2), "mm2; skipped in eye boxes", int(((to >= 0) & (to != L) & eye).sum()))
L[m] = to[m]; z["l"] = L; np.savez(sys.argv[3], **z)
