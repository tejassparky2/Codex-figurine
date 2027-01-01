"""one flat cut between two groups: the plane must lie BEHIND the seam where the back person's surface is the broad one (chest), IN FRONT of it where the front person's is (back)"""
import sys, numpy as np; sys.path.insert(0, 'projects/family_four_bust/parts'); import rays; from who import edges; from scipy.optimize import linprog
def seam(v, f, front, back):
    A, B, E = edges(f, len(v)); s = (front[A] & back[B]) | (front[B] & back[A]); A, B, E = A[s], B[s], E[s]; sw = back[A]; A, B = np.where(sw, B, A), np.where(sw, A, B)      # A = triangle of the front person
    N = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-20); return v[E].mean(1), np.linalg.norm(v[E[:, 0]] - v[E[:, 1]], axis=1), N, A, B
if __name__ == '__main__':
    z = np.load('projects/family_four_bust/color_r1/work/b1.npz'); v, f = z['v'].astype(float), z['f'].astype(np.int64); p = np.load('projects/family_four_bust/parts/p_b1.npy')
    for name, fr, bk in (('mother+boy | father', p >= 2, p < 2), ('small boy | mother', np.isin(p, [3, 6]), p < 3)):
        x, L, N, A, B = seam(v, f, fr, bk); print(name, 'seam', L.sum().round(), 'mm')
        for an in range(-40, 61, 10):
            r = np.radians(an); d = np.array([-np.sin(r), np.cos(r), 0]); R = rays.frame(d); q = x @ R.T; s = np.where(-(N[B] @ d) > N[A] @ d, 1, -1)          # +1: the plane behind the seam
            for tilt in (0, 1):
                # max m : s*(a u + b w + c - t) >= m  for 92 % of the seam -> soft: minimise sum L*slack - 30 m
                n = len(x); k = np.random.default_rng(0).choice(n, min(n, 1500), replace=False); u, w, t, ss, LL = q[k, 0], q[k, 1], q[k, 2], s[k], L[k]
                G = np.c_[-ss * u, -ss * w * tilt, -ss, np.ones(len(k)), -np.eye(len(k))]; res = linprog(np.r_[0, 0, 0, -.02 * len(k), np.ones(len(k))], A_ub=G, b_ub=-ss * t, bounds=[(-3, 3), (-1, 1), (None, None), (0, 3)] + [(0, None)] * len(k), method='highs')
                a, b, c, m = res.x[:4]; marg = s * (a * q[:, 0] + b * tilt * q[:, 1] + c - q[:, 2]); print(f'  {an:4d} deg {"tilted" if tilt else "upright"} plane: a {a:.2f} b {b * tilt:.2f} c {c:.1f}, margin {m:.1f} mm, wrong side {L[marg < 0].sum() / L.sum():.0%}, worst {marg.min():.1f} mm')
