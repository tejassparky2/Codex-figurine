"""lid_line.py MESH.npz BE_FACES.npz AT_x,y,z [RAD=2.6] : 3D polyline (8 points, on the surface) through the bare_edge finding faces near AT
(faces flagged 'to'=1 that are painted skin), ordered along their main axis; printed as clay_smooth --line arguments."""
import sys, numpy as np
z = np.load(sys.argv[1]); V = z["v"]; F = z["f"]; L = z["l"]; to = np.load(sys.argv[2])["to"]
at = np.array([float(x) for x in sys.argv[3].split(",")]); rad = float(sys.argv[4]) if len(sys.argv) > 4 else 2.6
C = V[F].mean(1); m = (to == 1) & (L == 0) & (np.linalg.norm(C - at, axis=1) < rad); P = C[m]
c = P.mean(0); u = np.linalg.svd(P - c)[2][0]; s = (P - c) @ u; q = np.quantile(s, [0.04, 0.96])
pts = []
for t in np.linspace(q[0], q[1], 8):
    w = np.abs(s - t) < 0.25; p = P[w].mean(0) if w.sum() else c + u * t
    pts.append(V[np.argmin(np.linalg.norm(V - p, axis=1))])
sys.stderr.write(f"{m.sum()} faces, span {q[1]-q[0]:.2f} mm\n"); print(" ".join(",".join(f"{x:.3f}" for x in p) for p in pts))
