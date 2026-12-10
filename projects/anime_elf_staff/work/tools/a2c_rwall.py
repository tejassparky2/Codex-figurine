"""A2c radial wall round the ROUND socket (r = socket_r): per 0.1 mm slice and per 3 deg ray from the socket boundary
outward, the solid run length = the finger-ring thickness behind the socket.  python a2c_rwall.py [figure_a2c.npz]"""
import json, sys, numpy as np
sys.path.insert(0, "../../../scripts"); import fragile_gate as FG
fn = sys.argv[1] if len(sys.argv) > 1 else "figure_a2c.npz"
G = json.load(open("a2c_frame.json")); m, d, U, B = (np.array(G[k]) for k in ("m", "d", "U", "B"))
R = np.array([U, B, d]); VX = 0.1
z = np.load(fn); P = (z["v"].astype(float) - m) @ R.T; F = z["f"].astype(np.int64)
sr = G["socket_r"]; res = {}
angs = np.radians(np.arange(0, 360, 3)); steps = np.arange(0.05, 5.0, 0.05)
for name, (t0, t1) in (("lower fist", tuple(G["lower_fist"])), ("upper fist", (G["upper_fist"][0], G["t_seat"]))):
    solid, org = FG.voxelize(P, F, VX, box=[-9, 9, -9, 9, t0 - 0.5, t1 + 0.5])
    nx, ny, nz = solid.shape; zs = org[2] + (np.arange(nz) + .5) * VX
    W = []; A = []; ns = 0
    for k in range(nz):
        if not (t0 + 0.5 <= zs[k] <= t1 - 0.5): continue
        ns += 1; S = solid[:, :, k]
        for a in angs:
            xs = (sr + steps) * np.cos(a); ys = (sr + steps) * np.sin(a)
            ix = ((xs - org[0]) / VX).astype(int); iy = ((ys - org[1]) / VX).astype(int)
            ok = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny)
            v = np.zeros(len(steps), bool); v[ok] = S[ix[ok], iy[ok]]
            if not v[0]: continue
            run = np.argmin(v) if (~v).any() else len(v)
            W.append(run * 0.05); A.append(np.degrees(a))
    W = np.array(W); A = np.array(A); covered = len(W) / (len(angs) * ns)
    thin = np.histogram(A[W < 1.0], bins=12, range=(0, 360))[0]
    print(f"{name} t {t0:.1f}..{t1:.1f}: socket rays covered by hand {covered*100:.0f} %; radial wall p1 {np.percentile(W,1):.2f} p5 {np.percentile(W,5):.2f} median {np.median(W):.2f} mm; rays < 1.0 mm {(W<1).mean()*100:.1f} %; thin rays by angle from the body side (30 deg bins from 0): {thin.tolist()}")
    res[name] = dict(covered_pct=covered * 100, p1=float(np.percentile(W, 1)), p5=float(np.percentile(W, 5)), median=float(np.median(W)), thin_pct=float((W < 1).mean() * 100), thin_by_angle=thin.tolist())
json.dump(res, open(fn.replace(".npz", "_rwall.json"), "w"), indent=1)
