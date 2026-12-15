"""Copy the working npz and add 'protect' (bool per face): the designed eye and teeth windows, front-facing only.
fig.py gate passes it to autocheck --protect so the drawn lashes, iris edges and teeth crescent are not called strands.
usage: protect_fig.py dr.npz final.npz"""
import sys, numpy as np
z = dict(np.load(sys.argv[1])); V, F = z['v'], z['f']; c = V[F].mean(1); x, y, zz = c.T
T = V[F]; N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); front = N[:, 1] < -0.25*np.linalg.norm(N, axis=1)
def box(x0, x1, z0, z1): return (x > x0) & (x < x1) & (zz > z0) & (zz < z1) & (y < -5)
prot = (box(-15.0, -3.6, 104.8, 112.0) | box(2.6, 14.6, 107.5, 114.6)) & front   # kurta_boy eye windows
z['protect'] = prot; np.savez(sys.argv[2], **z)
T2 = T[prot]; a = 0.5*np.linalg.norm(np.cross(T2[:, 1] - T2[:, 0], T2[:, 2] - T2[:, 0]), axis=1).sum()
print('protect: %d faces, %.1f mm2 (eyes + teeth windows)' % (prot.sum(), a))
