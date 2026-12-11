"""Wand lying flat for the Bambu A1 (owner 2026-12-11 "what the best and little suport and prints right do that let me
print that in bambu lab a1"): FRONT face up, BACK down (supports only touch the back), rod axis horizontal along X
(layers run along the rod = strongest), B beside A.  usage: a21_flat_pose.py Wand.npz nA out.npz"""
import sys, numpy as np
src, nA, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
AX = np.array([-0.09700185, -0.13020093, 0.98673115]); AX /= np.linalg.norm(AX)
C0 = np.array([-12.70355488, -20.50539084, 90.17552636])
z = dict(np.load(src)); V = z["v"].astype(float); A, B = V[:nA], V[nA:]
t = (A - C0) @ AX; d = A - C0 - np.outer(t, AX); moon = A[(t > 38) & (np.linalg.norm(d, axis=1) > 3)]
n = np.linalg.svd(moon - moon.mean(0))[2][2]; n -= (n @ AX) * AX; n /= np.linalg.norm(n)
if n[1] > 0: n = -n                      # up = toward the viewer (front is -y)
x = AX; y = np.cross(n, x)
R = np.stack([x, y, n])                  # rows = new x, y, z
A2, B2 = A @ R.T, B @ R.T
A2 -= [A2[:, 0].min(), A2[:, 1].min(), A2[:, 2].min()]
B2 -= [B2[:, 0].min(), B2[:, 1].min(), B2[:, 2].min()]
B2 += [0, A2[:, 1].max() + 6.0, 0]
z["v"] = np.vstack([A2, B2]); np.savez(out, **z)
print(f"moon normal {n.round(3)} (front tilt {np.degrees(np.arccos(-n[1])):.1f} deg); A {np.ptp(A2, 0).round(1)}, B {np.ptp(B2, 0).round(1)}, plate {np.ptp(z['v'], 0).round(1)} mm")
