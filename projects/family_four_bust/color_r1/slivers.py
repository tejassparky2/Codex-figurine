"""slivers.py IN.npz OUT.npz : white of the eye that is narrower than one printed line (0.34 mm), squeezed between iris and lash, goes black; seen in the print paths as tiny white specks"""
import json, sys, numpy as np; from scipy import ndimage as ndi; from scipy.interpolate import NearestNDInterpolator
z = dict(np.load(sys.argv[1])); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int).copy(); W = json.load(open('projects/family_four_bust/color_r1/dot/iris.json')); C = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
for k, (x, zc, r) in W.items():
    zc += 1; h = 3.2; s = .01; m = np.flatnonzero((np.abs(C[:, 0] - x) < h) & (np.abs(C[:, 2] - zc) < h) & (n[:, 1] < 0)); f0 = C[m][np.hypot(C[m, 0] - x, C[m, 2] - zc) < .5][:, 1].min(); m = m[C[m, 1] < f0 + 2.2]; N = int(2 * h / s); G = np.full((N, N), -1); D = np.full((N, N), 9e9)
    for i in m:                                            # small z-buffer of the labels seen from the front
        p = V[F[i]]; u = (p[:, 0] - x + h) / s; w = (p[:, 2] - zc + h) / s; a0, a1, b0, b1 = int(max(u.min(), 0)), int(min(u.max() + 1, N - 1)), int(max(w.min(), 0)), int(min(w.max() + 1, N - 1))
        if a1 < a0 or b1 < b0: continue
        gx, gy = np.meshgrid(np.arange(a0, a1 + 1), np.arange(b0, b1 + 1)); d = (w[1] - w[2]) * (u[0] - u[2]) + (u[2] - u[1]) * (w[0] - w[2])
        if abs(d) < 1e-9: continue
        l0 = ((w[1] - w[2]) * (gx - u[2]) + (u[2] - u[1]) * (gy - w[2])) / d; l1 = ((w[2] - w[0]) * (gx - u[2]) + (u[0] - u[2]) * (gy - w[2])) / d; q = (l0 > -.01) & (l1 > -.01) & (l0 + l1 < 1.01); y = l0 * p[0, 1] + l1 * p[1, 1] + (1 - l0 - l1) * p[2, 1]; o = q & (y < D[gy, gx]); D[gy[o], gx[o]] = y[o]; G[gy[o], gx[o]] = L[i]
    g = np.hypot(*np.meshgrid(np.arange(N) * s - h, np.arange(N) * s - h)); white = (G == 2) & (g > r - .05); disk = np.hypot(*np.meshgrid(np.arange(-17, 18), np.arange(-17, 18))) <= 17; thin = white & ~ndi.binary_opening(white, disk); up = np.arange(N)[:, None] * s - h > .15; ring = ndi.distance_transform_edt(~(G == 1)) * s < .34; thin &= up & ring
    c = np.round((C[m][:, [0, 2]] - [x, zc] + h) / s).astype(int).clip(0, N - 1); hit = m[(L[m] == 2) & thin[c[:, 1], c[:, 0]] & (C[m, 1] < D[c[:, 1], c[:, 0]] + .1)]; L[hit] = 1; print(k, 'white taken to black %.3f mm2' % (np.linalg.norm(n[hit], axis=1).sum() / 2))
z['l'] = L.astype(z['l'].dtype); np.savez(sys.argv[2], **z)
