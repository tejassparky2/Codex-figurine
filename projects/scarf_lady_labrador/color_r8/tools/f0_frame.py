"""f0_frame.py IN.npz OUT.json : her FACE frame measured on the mesh (RULES 4.10 "measure the face's mirror plane on the mesh").
r7 used the rt6 view (yaw 15.8 / elev -12.5, horizontal 'right'), which may be far off her face: her left eye sat 6.3 mm deeper than her
right along that frame's normal, so her left almond was foreshortened (0.25 mm at the inner end) and the two openings measured differently.
Mirror plane = the plane that best maps her face skin onto itself (reflect + nearest neighbour, trimmed mean, Nelder-Mead on the plane
normal's two angles + offset), started from the eye-to-eye line.  right = the plane normal (towards HER LEFT = viewer's right);
normal = the mean outward skin normal round the eyes and nose bridge, made perpendicular to right; up = normal x right (z > 0)."""
import sys, json
import numpy as np
from scipy.spatial import cKDTree
from scipy.optimize import minimize
z = np.load(sys.argv[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
EL, ER = np.array([-36.84, -38.78, 120.86]), np.array([-27.55, -35.46, 124.11])          # her right / her left eye white
mid = 0.5 * (EL + ER); C = V[F].mean(1)
n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = 0.5 * np.linalg.norm(n, axis=1); n /= np.maximum(2 * A, 1e-12)[:, None]
x0 = (ER - EL) / np.linalg.norm(ER - EL)
fw0 = np.array([0.336, -0.942, 0.0]); fw0 -= (fw0 @ x0) * x0; fw0 /= np.linalg.norm(fw0)
near = (np.linalg.norm(C - mid, axis=1) < 11) & (L == 0) & ((C - mid) @ fw0 > -2.5)
P = C[near]; rng = np.random.default_rng(0); P = P[rng.choice(len(P), min(60000, len(P)), replace=False)]
T = cKDTree(P)


def unit(th, ph):
    return np.array([np.cos(ph) * np.cos(th), np.cos(ph) * np.sin(th), np.sin(ph)])


th0 = np.arctan2(x0[1], x0[0]); ph0 = np.arcsin(x0[2])


def cost(q):
    th, ph, d = q; nn = unit(th, ph); s = (P - mid) @ nn - d
    Q = P - 2 * s[:, None] * nn
    dd = T.query(Q)[0]; return float(np.mean(np.minimum(dd, 0.6)))


best = None
for dth in (-0.15, 0, 0.15):
    for dph in (-0.1, 0, 0.1):
        r = minimize(cost, [th0 + dth, ph0 + dph, 0.0], method="Nelder-Mead", options=dict(xatol=1e-4, fatol=1e-6, maxiter=400))
        if best is None or r.fun < best.fun: best = r
th, ph, d = best.x; R = unit(th, ph); o = mid + d * R
m2 = (np.linalg.norm(C - o, axis=1) < 6.5) & (L == 0) & (n @ fw0 > 0.2)
N = (n[m2] * A[m2, None]).sum(0); N -= (N @ R) * R; N /= np.linalg.norm(N)
U = np.cross(N, R); U *= np.sign(U[2])
eyes = {}
for k, e in (("l", EL), ("r", ER)):
    mm = (np.linalg.norm(C - e, axis=1) < 3) & np.isin(L, [1, 2]); eyes[k] = (C[mm] * A[mm, None]).sum(0) / A[mm].sum()
ml = eyes["l"] - 2 * ((eyes["l"] - o) @ R) * R
r7R = np.array([0.9622179935292854, -0.27228024704057435, 0.0])
info = dict(origin=o.tolist(), right=R.tolist(), up=U.tolist(), normal=N.tolist(), interocular_mm=float(np.linalg.norm(EL - ER)),
            eye_l_3d=EL.tolist(), eye_r_3d=ER.tolist(), mirror_cost_mm=round(best.fun, 4),
            start_cost_mm=round(cost([th0, ph0, 0.0]), 4),
            r7_frame_cost_mm=round(cost([np.arctan2(r7R[1], r7R[0]), 0.0, 0.0]), 4),
            eye_l_mirrored_to_r_mm=round(float(np.linalg.norm(ml - eyes["r"])), 3),
            eyes_in_frame={k: [round(float((e - o) @ R), 3), round(float((e - o) @ U), 3), round(float((e - o) @ N), 3)] for k, e in eyes.items()},
            angle_to_r7_normal_deg=round(float(np.degrees(np.arccos(np.clip(N @ np.array([-0.26582611800334177, -0.9394095850615952, -0.21643961393810288]), -1, 1)))), 2))
json.dump({"her": info}, open(sys.argv[2], "w"), indent=1); print(json.dumps(info, indent=1))
