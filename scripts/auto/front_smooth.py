"""front_smooth.py IN.npz OUT.npz --box name:x,z,hx,hz[,yaw] ... : the small ragged triangles along every colour edge that is seen from the front of a face (lower lid, brow, lip, hairline) become one smooth line.
Owner 2027-01-01 (family of four bust, close-ups): "There seems many uncolored edges and colors leaks".  The edges were right to 0.15 mm, but big triangles drew them as teeth.
Per box: the triangles within --near mm of a colour edge are cut into --fine mm pieces (same conforming cut, no open edge), the colours are drawn from the front at 125 px a mm, every colour is blurred by --sigma mm
and the strongest one wins: lines stay where they are, teeth and specks under about 0.12 mm go.  Only what the front sees changes; the clay does not move."""
import argparse, sys, numpy as np; from pathlib import Path; from scipy import ndimage as ndi; from scipy.spatial import cKDTree
R_ = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R_), str(R_ / 'scripts'), str(R_ / 'scripts' / 'qa')]
from pipeline.conforming_cut import split
def zbuf(V, F, L, x0, z0, nx, nz, s):                       # label and depth of the front-most surface per pixel
    G, D = np.full((nz, nx), -1), np.full((nz, nx), 9e9); P = V[F]; u, w = (P[:, :, 0] - x0) / s, (P[:, :, 2] - z0) / s; a0, a1 = np.floor(u.min(1)).astype(int).clip(0), np.ceil(u.max(1)).astype(int).clip(max=nx - 1); b0, b1 = np.floor(w.min(1)).astype(int).clip(0), np.ceil(w.max(1)).astype(int).clip(max=nz - 1); den = (w[:, 1] - w[:, 2]) * (u[:, 0] - u[:, 2]) + (u[:, 2] - u[:, 1]) * (w[:, 0] - w[:, 2])
    for i in np.flatnonzero((a1 >= a0) & (b1 >= b0) & (np.abs(den) > 1e-9)):
        gx, gy = np.meshgrid(np.arange(a0[i], a1[i] + 1), np.arange(b0[i], b1[i] + 1)); l0 = ((w[i, 1] - w[i, 2]) * (gx - u[i, 2]) + (u[i, 2] - u[i, 1]) * (gy - w[i, 2])) / den[i]; l1 = ((w[i, 2] - w[i, 0]) * (gx - u[i, 2]) + (u[i, 0] - u[i, 2]) * (gy - w[i, 2])) / den[i]; q = (l0 > -.02) & (l1 > -.02) & (l0 + l1 < 1.02)
        if not q.any(): continue
        y = l0 * P[i, 0, 1] + l1 * P[i, 1, 1] + (1 - l0 - l1) * P[i, 2, 1]; o = q & (y < D[gy, gx]); D[gy[o], gx[o]] = y[o]; G[gy[o], gx[o]] = L[i]
    return G, D
def edge_pts(V, F, L):
    e = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); k = e[:, 0] * (len(V) + 1) + e[:, 1]; o = np.argsort(k, kind='stable'); f = np.tile(np.arange(len(F)), 3)[o]; q = np.flatnonzero(k[o][1:] == k[o][:-1]); d = L[f[q]] != L[f[q + 1]]; E = e[o][q][d]; A, B = V[E[:, 0]], V[E[:, 1]]; return np.vstack([A, B, (A + B) / 2, A * .75 + B * .25, A * .25 + B * .75])
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('inp'); ap.add_argument('out'); ap.add_argument('--box', action='append', required=True); ap.add_argument('--near', type=float, default=.11); ap.add_argument('--fine', type=float, default=.08); ap.add_argument('--sigma', type=float, default=.05); a = ap.parse_args(); z = dict(np.load(a.inp)); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int); s = .008
    for b in a.box:
        nm, r = b.split(':'); r = [float(q) for q in r.split(',')]; yaw = np.radians(r[4]) if len(r) > 4 else 0; c, sn = np.cos(yaw), np.sin(yaw); R = np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1]]); x0, x1, z0, z1 = r[0] - r[2], r[0] + r[2], r[1] - r[3], r[1] + r[3]                  # the box lies in the turned frame
        W = V @ R.T; G = W[F].mean(1); n = np.cross(W[F[:, 1]] - W[F[:, 0]], W[F[:, 2]] - W[F[:, 0]]); m = np.flatnonzero((G[:, 0] > x0 - 1) & (G[:, 0] < x1 + 1) & (G[:, 2] > z0 - 1) & (G[:, 2] < z1 + 1)); y0 = np.percentile(G[m][n[m, 1] < 0][:, 1], 1); m = m[(G[m, 1] < y0 + 16)]
        vi, g = np.unique(F[m], return_inverse=True); v, g, l = W[vi], g.reshape(-1, 3), L[m]; e = np.sort(np.r_[g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 0]]], 1); e, cn = np.unique(e, axis=0, return_counts=True); rim = np.zeros(len(v), bool); rim[e[cn == 1]] = True; n0 = len(v); tr = cKDTree(edge_pts(v, g, l))
        for ax, lo, hi in ((0, x0, x1), (2, z0, z1)):
            for t in np.arange(lo + a.fine / 2, hi, a.fine):   # only what lies near a colour edge is cut
                k = np.flatnonzero(np.abs(v[:, ax] - t) < 1.2); q = np.full(len(v), np.nan); inb = (v[k, 0] > x0) & (v[k, 0] < x1) & (v[k, 2] > z0) & (v[k, 2] < z1); k = k[inb]; d = tr.query(v[k], distance_upper_bound=a.near + .25, workers=-1)[0]; k = k[np.isfinite(d)]; q[k] = v[k, ax] - t; q[:n0][rim] = np.nan
                if len(k): v, g, (l,), *_ = split(v, g, q, [l])
        P = 40; nx, nz = int((x1 - x0) / s) + 2 * P, int((z1 - z0) / s) + 2 * P; gg, dd = zbuf(v, g, l, x0 - P * s, z0 - P * s, nx, nz, s); ks = [i for i in np.unique(gg) if i >= 0]; lay = np.stack([ndi.gaussian_filter((gg == i).astype(np.float32), a.sigma / s) for i in ks]); jump = ndi.maximum_filter(dd, 9) - ndi.minimum_filter(dd, 9); win = np.array(ks)[lay.argmax(0)]
        C = v[g].mean(1); nn = np.cross(v[g[:, 1]] - v[g[:, 0]], v[g[:, 2]] - v[g[:, 0]]); nl = np.linalg.norm(nn, axis=1) + 1e-15; u, w = ((C[:, 0] - x0) / s + P).round().astype(int), ((C[:, 2] - z0) / s + P).round().astype(int); ok = (C[:, 0] > x0) & (C[:, 0] < x1) & (C[:, 2] > z0) & (C[:, 2] < z1) & (nn[:, 1] / nl < -.1); k = np.flatnonzero(ok); k = k[(np.abs(C[k, 1] - dd[w[k], u[k]]) < .06)]; new = win[w[k], u[k]]; ch = new != l[k]; near_ = tr.query(C[k], distance_upper_bound=a.near, workers=-1)[0]; ch &= np.isfinite(near_); ar = nl[k[ch]].sum() / 2; l[k[ch]] = new[ch]
        assert np.allclose(v[:n0], W[vi]); ix = np.r_[vi, len(V) + np.arange(len(v) - n0)]; o = np.ones(len(F), bool); o[m] = False; V = np.r_[V, v[n0:] @ R]; F = np.r_[F[o], ix[g]]; L = np.r_[L[o], l]; print(f'{nm}: {len(m)} -> {len(g)} triangles, {ar:.3f} mm2 of teeth smoothed', flush=True)
    np.savez(a.out, v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(z['l'].dtype)); print('faces', len(z['f']), '->', len(F))
if __name__ == '__main__': main()
