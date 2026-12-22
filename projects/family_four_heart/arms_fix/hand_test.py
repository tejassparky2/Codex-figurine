import sys, numpy as np, arm_pieces as A, rest_hand as H
from skimage.measure import marching_cubes
D = H.donor(); g = A.Grid((-34, 14, 6, 34, 52, 92)); dad = g.inside(*A.PARTS['dad'][:2]); P = eval('dict(' + sys.argv[1] + ')')
f1, c1 = H.field(D, g, dad, side=1, amin=-9, **P['boy']); f2, c2 = H.field(D, g, dad, side=-1, amin=-9, **P['mom'])
f = np.minimum(f1, f2); v, t, _, _ = marching_cubes(np.pad(f, 1, constant_values=5.), 0.); v = (v - 1) * A.G + [q[0] for q in g.ax]; t = t if np.einsum('ij,ij->i', v[t[:, 0]], np.cross(v[t[:, 1]], v[t[:, 2]])).sum() > 0 else t[:, ::-1]
np.savez('hand_test.npz', v=v.astype('f4'), f=t.astype('i4'), l=np.zeros(len(t), np.uint8)); print([(a, np.round(c1(a)[0], 1), round(c1(a)[1], 2), np.round(c2(a)[0], 1), round(c2(a)[1], 2)) for a in (-8, -5)])
