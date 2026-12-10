"""A2b radial wall: per slice (0.1 mm voxels) and per 3 deg ray from the socket boundary outward, the solid run length
= the finger-ring thickness behind the socket (the strength measure of an open C-grip; lips do not count as thin)."""
import json, sys, numpy as np
sys.path.insert(0, "../../../scripts"); import fragile_gate as FG
fn = sys.argv[1] if len(sys.argv) > 1 else "figure_a2b.npz"
G = json.load(open("a2b_frame.json")); m, d, U, B = (np.array(G[k]) for k in ("m", "d", "U", "B"))
R = np.array([U, B, d]); VX = 0.1
z = np.load(fn); P = (z["v"].astype(float) - m) @ R.T; F = z["f"].astype(np.int64)
sr, sf = G["socket_r"], G["socket_flat_at"]
res = {}
angs = np.radians(np.arange(0, 360, 3)); steps = np.arange(0.05, 5.0, 0.05)
for name, (t0, t1) in (("lower fist", (-10.3, -0.3)), ("upper fist", (13.7, 28.3))):
    solid, org = FG.voxelize(P, F, VX, box=[-9, 9, -9, 9, t0 - 0.5, t1 + 0.5])
    nx, ny, nz = solid.shape; zs = org[2] + (np.arange(nz) + .5) * VX
    W = []; A = []
    for k in range(nz):
        if not (t0 + 0.5 <= zs[k] <= t1 - 0.5): continue
        S = solid[:, :, k]
        for a in angs:
            ca, sa = np.cos(a), np.sin(a)
            r0 = sr if ca * sr < sf else sf / max(ca, 1e-6)          # D boundary: the flat
            r0 = min(r0, sr)
            xs = (r0 + steps) * ca; ys = (r0 + steps) * sa
            ix = ((xs - org[0]) / VX).astype(int); iy = ((ys - org[1]) / VX).astype(int)
            ok = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny)
            v = np.zeros(len(steps), bool); v[ok] = S[ix[ok], iy[ok]]
            if not v[0]: continue
            run = np.argmin(v) if (~v).any() else len(v)
            W.append(run * 0.05); A.append(np.degrees(a))
    W = np.array(W); A = np.array(A)
    covered = len(W) / (len(angs) * sum(1 for q in zs if t0 + 0.5 <= q <= t1 - 0.5))
    thin = np.histogram(A[W < 1.0], bins=12, range=(0, 360))[0]
    print(f"{name}: socket rays covered by hand {covered*100:.0f} %; radial wall p1 {np.percentile(W,1):.2f} p5 {np.percentile(W,5):.2f} median {np.median(W):.2f} mm; rays < 1.0 mm {(W<1).mean()*100:.1f} %; thin rays by angle from the flat (30 deg bins from 0): {thin.tolist()}")
    res[name] = dict(covered_pct=covered * 100, p1=float(np.percentile(W, 1)), p5=float(np.percentile(W, 5)), median=float(np.median(W)), thin_pct=float((W < 1).mean() * 100), thin_by_angle=thin.tolist())
json.dump(res, open(fn.replace(".npz", "_rwall.json"), "w"), indent=1)
