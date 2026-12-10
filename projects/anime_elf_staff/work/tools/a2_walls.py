"""Fist walls round the D-socket: figure_a2.npz in the axis frame (x=U flat side, y=B, z=t), voxels 0.1 mm,
per slice 2D distance from the socket boundary to outside air.  Also the insertion sweep check for the staff."""
import json, sys, numpy as np
from scipy import ndimage
sys.path.insert(0, "../../../scripts"); import fragile_gate as FG
G = json.load(open("a2_frame.json")); m, d, U, B = (np.array(G[k]) for k in ("m", "d", "U", "B"))
R = np.array([U, B, d]); VX = 0.1
z = np.load("figure_a2.npz"); P = (z["v"].astype(float) - m) @ R.T; F = z["f"].astype(np.int64)
sr, sf = G["socket_r"], G["socket_flat_at"]
res = {}
for name, (t0, t1) in (("lower fist", (-10.3, -0.3)), ("upper fist", (13.7, 28.3))):
    solid, org = FG.voxelize(P, F, VX, box=[-8, 8, -8, 8, t0 - 0.5, t1 + 0.5])
    nx, ny, nz = solid.shape
    xs = org[0] + (np.arange(nx) + .5) * VX; ys = org[1] + (np.arange(ny) + .5) * VX; zs = org[2] + (np.arange(nz) + .5) * VX
    X, Y = np.meshgrid(xs, ys, indexing="ij"); rr = np.hypot(X, Y)
    sock = (rr < sr) & (X < sf)
    ring = (rr >= sr) & (rr < sr + 0.15) | ((X >= sf) & (X < sf + 0.15) & (rr < sr))   # socket boundary band
    walls = []; openang = []; ang = np.degrees(np.arctan2(Y, X))
    for k in range(nz):
        if not (t0 + 0.5 <= zs[k] <= t1 - 0.5): continue
        S = solid[:, :, k] | sock
        dist = ndimage.distance_transform_edt(S, sampling=VX)
        b = ring & solid[:, :, k]
        if b.sum() < 5: continue
        walls.append((zs[k], np.percentile(dist[b], 1), np.median(dist[b])))
        # open = boundary band cells that are air (socket visible from outside)
        bb = ring & ~sock
        openang.append((ring & ~solid[:, :, k] & ~sock).sum() / max(1, (ring & ~sock).sum()))
    W = np.array(walls)
    thin = (W[:, 1] < 1.2).mean() * 100
    print(f"{name} t {t0}..{t1}: slices {len(W)}; wall p1 min {W[:,1].min():.2f} mm, median of p1 {np.median(W[:,1]):.2f}, median wall {np.median(W[:,2]):.2f} mm; slices with p1 < 1.2 mm: {thin:.0f} %; socket perimeter open to air: median {np.median(openang)*100:.0f} %, max {np.max(openang)*100:.0f} %")
    res[name] = dict(wall_p1_min=float(W[:, 1].min()), wall_median=float(np.median(W[:, 2])), thin_slices_pct=float(thin), open_pct_median=float(np.median(openang) * 100), open_pct_max=float(np.max(openang) * 100))
    # where is it open/thin: angle histogram of thin boundary cells across all slices
json.dump(res, open("a2_walls.json", "w"), indent=1)
