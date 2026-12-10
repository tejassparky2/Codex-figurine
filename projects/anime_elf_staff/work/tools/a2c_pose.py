"""staff_a2c.npz -> staff_print_a2c.npz: ROUND rod lying down (axis along X, layers along the rod). The roll about the
axis is scanned in 15 deg steps; the roll with the least down-facing (> 45 deg overhang) area on visible surfaces wins
(ties: lower height). Lowest point at z = 0.   python a2c_pose.py [ROLL_DEG]"""
import json, sys, numpy as np
z = np.load("staff_a2c.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); K = z["kind"]; L = z["l"]
G = json.load(open("a2c_frame.json")); m, d, U, B = (np.array(G[k]) for k in ("m", "d", "U", "B"))
def pose(phi):
    D = np.cos(phi) * U + np.sin(phi) * B; Y = np.cross(-D, d)
    R = np.array([d, Y, -D]); P = (V - m) @ R.T; P[:, 2] -= P[:, 2].min(); P[:, 0] -= P[:, 0].min(); P[:, 1] -= P[:, 1].mean()
    return P, R
def stats(P):
    c = P[F].mean(1); n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); ar = np.linalg.norm(n, axis=1) / 2
    nz = n[:, 2] / np.maximum(2 * ar, 1e-12); dn = (nz < -0.707) & (c[:, 2] > 0.2)
    return ar[dn].sum(), np.ptp(P[:, 2]), c, nz, ar, dn
res = []
for deg in range(0, 360, 15):
    P, R = pose(np.radians(deg)); a, h, *_ = stats(P); res.append((a, h, deg))
print("roll scan (down-facing > 45 deg area mm2, height mm): " + " ".join("%d:%.0f/%.1f" % (g, a, h) for a, h, g in res))
amin = min(res)[0]   # lowest pose among rolls within 15 % of the least support area (short supports, stable)
best = float(sys.argv[1]) if len(sys.argv) > 1 else min((h, g) for a, h, g in res if a <= 1.15 * amin)[1]
P, R = pose(np.radians(best)); a, h, c, nz, ar, dn = stats(P)
axis_z = float(((np.zeros(3) - 0) @ R.T)[2]); P0 = (np.array([m]) - m) @ R.T
# rod axis height above the plate: a point on the axis (t = 0) in the pose
D = np.cos(np.radians(best)) * U + np.sin(np.radians(best)) * B; Q = (V - m) @ R.T; rod_axis_z = float(-Q[:, 2].min())
np.savez("staff_print_a2c.npz", v=P.astype(np.float32), f=F.astype(np.int32), l=L, rgb=z["rgb"], parent=z["parent"], kind=K)
rod = (K == 7)
print("roll %.0f deg: bbox %s mm; rod axis %.2f mm above the plate; supports (down-facing > 45 deg, z > 0.2): total %.1f mm2 = rod %.1f (red %.1f, gold tip %.1f), collar/notch %.1f, top (orb/crescent/ribbon) %.1f; plate contact (z < 0.2) %.1f mm2" % (
    best, np.round(P.max(0) - P.min(0), 1), rod_axis_z, ar[dn].sum(), ar[dn & rod].sum(), ar[dn & rod & (L == 5)].sum(), ar[dn & rod & (L == 3)].sum(), ar[dn & (K == 8)].sum(), ar[dn & ~rod & (K != 8)].sum(), ar[c[:, 2] < 0.2].sum()))
json.dump(dict(roll_deg=best, rod_axis_z=rod_axis_z, height=float(h), support_area=float(ar[dn].sum()), scan=[[g, float(a), float(hh)] for a, hh, g in res]), open("staff_print_a2c.json", "w"), indent=1)
