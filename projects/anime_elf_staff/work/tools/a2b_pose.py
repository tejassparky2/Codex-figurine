"""staff_a2b.npz -> staff_print_a2b.npz: print pose = D-flat facing the plate (U -> -Z), axis along X, lowest point z=0.
Also reports the flat's height above the plate (support gap) and the support contact area on the flat."""
import json, numpy as np
z = np.load("staff_a2b.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64)
G = json.load(open("a2b_frame.json")); m, d, U, B = (np.array(G[k]) for k in ("m", "d", "U", "B"))
R = np.array([d, B, -U])                     # rows: new x = d, new y = B, new z = -U
P = (V - m) @ R.T; P[:, 2] -= P[:, 2].min(); P[:, 0] -= P[:, 0].min(); P[:, 1] -= P[:, 1].mean()
np.savez("staff_print_a2b.npz", v=P.astype(np.float32), f=F.astype(np.int32), l=z["l"], rgb=z["rgb"], parent=z["parent"], kind=z["kind"])
c = P[F].mean(1); e1 = P[F[:, 1]] - P[F[:, 0]]; e2 = P[F[:, 2]] - P[F[:, 0]]; n = np.cross(e1, e2); ar = np.linalg.norm(n, axis=1) / 2
nz = n[:, 2] / np.maximum(np.linalg.norm(n, axis=1), 1e-12)
flat = (z["kind"] == 7) & (nz < -0.99)
print("print pose bbox %s mm" % np.round(P.max(0) - P.min(0), 1))
print("D-flat: height above plate %.2f mm, area %.1f mm2, length %.1f mm" % (c[flat, 2].mean(), ar[flat].sum(), np.ptp(c[flat, 0])))
down = nz < -0.5
print("all down-facing area (overhang > 60 deg from vertical): %.1f mm2; resting on plate (z<0.2): %.1f mm2" % (ar[down].sum(), ar[down & (c[:, 2] < 0.2)].sum()))
for k, nm in ((0, "Tripo top (collar/orb/crescent)"), (4, "ribbon"), (2, "orb neck"), (3, "crescent tube"), (7, "D-rod")):
    s = down & (z["kind"] == k); print("  down-facing %-32s %.1f mm2, z %.1f..%.1f" % (nm, ar[s].sum(), c[s, 2].min() if s.any() else 0, c[s, 2].max() if s.any() else 0))
json.dump(dict(flat_height=float(c[flat, 2].mean()), flat_area=float(ar[flat].sum()), flat_len=float(np.ptp(c[flat, 0]))), open("staff_print_a2b.json", "w"))
# A2b: support area that lands on the hidden flat vs on visible surfaces (down-facing = overhang > 45 deg, nz < -0.707)
dn = nz < -0.707; onflat = dn & flat; vis = dn & ~flat & (c[:, 2] > 0.2)
print("A2b supports: down-facing (> 45 deg overhang) on the hidden D-flat %.1f mm2; on visible surfaces %.1f mm2 (rod round side %.1f, gold tip %.1f, Tripo top %.1f)" % (
    ar[onflat].sum(), ar[vis].sum(), ar[vis & (z["kind"] == 7) & (z["l"] == 5)].sum(), ar[vis & (z["l"] == 3) & (z["kind"] == 7)].sum(), ar[vis & (z["kind"] == 0)].sum()))
print("lowest point: kind %d label %d; plate contact (z<0.2) %.1f mm2" % (z["kind"][np.argmin(c[:, 2])], z["l"][np.argmin(c[:, 2])], ar[c[:, 2] < 0.2].sum()))
